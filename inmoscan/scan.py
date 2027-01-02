"""Run the sources over the chosen countries and store what they find."""
import argparse
import os
import threading
import time
from pathlib import Path

import requests

from . import parse
from .data import CITIES, START, weeks
from .db import DB
from .publish import read
from .sources import SourceError, active, tavily_usage, clean_url, usable

FX_URL = "https://open.er-api.com/v6/latest/EUR"


def rates(db):
    """Units per euro. Falls back to the last saved rates, then to EUR only."""
    saved, age = db.get("fx")
    if saved and age < 86400:
        return saved
    try:
        r = requests.get(FX_URL, timeout=15)
        r.raise_for_status()
        fresh = {k: r.json()["rates"][k] for k in ("EUR", "USD", "ARS", "PYG", "UYU", "COP")}
        db.set("fx", fresh)
        return fresh
    except (requests.RequestException, KeyError, ValueError):
        return saved or {"EUR": 1.0}


def normalise(raw, country, city, kind, source, fx):
    url = clean_url(raw.get("url"))
    title = (raw.get("title") or "").strip()[:300]
    snippet = (raw.get("snippet") or "")[:1500]
    text = f"{title}. {snippet}"
    if not url or not usable(url) or not title or parse.is_rental(text) or parse.is_gone(text):
        return None
    overview = not raw.get("single") and parse.is_overview(title, snippet, country, url)
    if raw.get("entry"):
        url += f"#offer-{raw['entry']}"
    amount, currency = raw.get("price"), raw.get("currency")
    if not (amount and currency):
        amount, currency = (None if overview else parse.price(text, country)) or (None, None)
    eur = amount / fx[currency] if amount and fx.get(currency) else None
    if eur and not 2_000 <= eur <= 20_000_000:  # misread figure, not a property price
        amount = currency = eur = None
    return {"url": url, "title": title, "snippet": snippet[:500], "country": country, "city": city,
            "type": kind, "price": amount, "currency": currency, "price_eur": eur,
            "area": raw.get("area") or (None if overview else parse.area(text)),
            "rooms": int(raw.get("rooms") or 0) or parse.rooms(text), "risks": parse.risks(text),
            "overview": int(overview), "in_city": int(raw["in_city"] if "in_city" in raw else parse.in_city(title, url, city)), "source": source}


def due(scanned, credits, now):
    """The places whose results are oldest for their interval, as far as the credits go.

    scanned maps "ES/Mallorca" to the time of its last scan.
    """
    ready, _ = active()
    waiting = []
    for country, cities in CITIES.items():
        for city in cities:
            if f"{country}/{city}" in START and now < START[f"{country}/{city}"].timestamp():
                continue
            # Two days early is fine: the weekly start time varies.
            late = (now - scanned.get(f"{country}/{city}", 0)) / 86400 - 7 * weeks(country, city)
            if late >= -2:
                waiting.append((late > 7 * weeks(country, city), country in ("DE", "ES") and weeks(country, city) <= 2, country, city))
    # Long overdue places first, then the large ones in Germany and Spain; otherwise in the order of CITIES.
    waiting.sort(key=lambda w: (not w[0], not w[1]))
    chosen = []
    for *_, country, city in waiting:
        cost = 2 * sum(getattr(s, "credits", 0) for s in ready if country in s.countries)
        if cost <= credits:
            credits -= cost
            chosen.append((country, city))
    return chosen


class Scanner:
    def __init__(self, db):
        self.db = db
        self._lock = threading.Lock()
        self.status = {"running": False, "done": 0, "total": 0, "found": 0, "errors": []}

    def start(self, countries, max_eur):
        if not self._lock.acquire(blocking=False):
            return False
        self.status = {"running": True, "done": 0, "total": 0, "found": 0, "errors": []}
        threading.Thread(target=self._guarded, args=(countries, max_eur), daemon=True).start()
        return True

    def _guarded(self, countries, max_eur):
        try:
            self.run(countries, max_eur)
        except Exception as e:  # keep the page informed instead of dying silently
            self.status["errors"].append(f"Scan stopped: {type(e).__name__}")
            raise
        finally:
            self.status["running"] = False
            self._lock.release()

    def run(self, countries, max_eur, cities=None, places=None):
        st = self.status
        ready, _ = active()
        fx = rates(self.db)
        if len(fx) == 1:
            st["errors"].append("Exchange rates unavailable: only euro prices can be compared")
        if places is None:
            places = [(c, city) for c in countries for city in CITIES[c] if not cities or city in cities]
        jobs = [(s, c, city, kind) for c, city in places
                for kind in ("apartment", "house") for s in ready if c in s.countries]
        jobs = jobs[:int(os.environ.get("MAX_QUERIES", 300))]
        st["total"] = len(jobs)
        failed, filled, broken = {}, set(), set()
        for s, country, city, kind in jobs:
            if failed.get(s.name, 0) < 3:  # a source that keeps failing is dropped
                try:
                    rows = [normalise(r, country, city, kind, s.name, fx)
                            for r in s.search(country, city, kind, max_eur)]
                    rows = [r for r in rows if r]
                    self.db.save(rows)
                    st["found"] += len(rows)
                    filled.update(r["country"] for r in rows)
                except (SourceError, requests.RequestException, ValueError, KeyError) as e:
                    failed[s.name] = failed.get(s.name, 0) + 1
                    msg = str(e) if isinstance(e, SourceError) else f"{s.name}: {type(e).__name__}"
                    if msg not in st["errors"]:
                        st["errors"].append(msg)
                    broken.add((country, city))
            else:
                broken.add((country, city))
            st["done"] += 1
        # Whether the results are fit to replace those of an earlier scan.
        st["complete"] = len(fx) > 1 and max(failed.values(), default=0) < 3 and all(
            c in filled for c in countries if sum(c == country for country, _ in places) >= (1 if cities else 3))
        now = time.time()
        self.db.set("scanned", (self.db.get("scanned")[0] or {})
                    | {f"{c}/{city}": now for c, city in {(c, city) for _, c, city, _ in jobs} - broken})


def main():
    a = argparse.ArgumentParser(description="Scan now, without the web page (for cron).")
    a.add_argument("--countries", default=",".join(CITIES))
    a.add_argument("--cities", help="only these cities, e.g. Erfurt,Gera; with --due even if they are not due")
    a.add_argument("--due", metavar="PAGE", type=Path, help="only places whose results in this published page are due for renewal")
    a.add_argument("--credits", type=int, default=200, help="with --due: spend at most this many Tavily credits")
    a.add_argument("--max-eur", type=float, default=150_000)
    a.add_argument("--db", default=os.environ.get("INMOSCAN_DB", "inmoscan.db"))
    o = a.parse_args()
    countries = [c for c in o.countries.upper().split(",") if c in CITIES]
    if not countries:
        a.error("no known country; use " + ",".join(CITIES))
    cities = [c.strip() for c in o.cities.split(",")] if o.cities else None
    known = {c for country in countries for c in CITIES[country]}
    if cities and not known.issuperset(cities):
        a.error("unknown city; use " + ", ".join(sorted(known)))
    if not active()[0]:
        a.error("no source configured; see README (TAVILY_API_KEY is free to start)")
    places = None
    if o.due:
        if not cities and (usage := tavily_usage()):  # what does not fit waits for the next month
            o.credits = max(0, min(o.credits, usage[1] - usage[0]))
        places = ([(c, city) for c in countries for city in CITIES[c] if city in cities] if cities else
                  [p for p in due(read(o.due)["scanned"], o.credits, time.time()) if p[0] in countries])
        if not places:
            return print("Nothing is due")
        countries = list(dict.fromkeys(c for c, _ in places))
        print("Scanning", ", ".join(city for _, city in places))
    s = Scanner(DB(o.db))
    s.run(countries, o.max_eur, cities, places)
    for c, city in places or []:
        rows = [x for x in s.db.listings() if (x["country"], x["city"]) == (c, city)]
        print(f"{c} {city}: {len(rows)} results, {sum(x['in_city'] for x in rows)} in place")
    print(f"{s.status['found']} results from {s.status['total']} searches")
    for source in active()[0]:  # shows when a portal changes its layout
        for (site, what), n in sorted(getattr(source, "pages", {}).items()):
            print(f"{site}: {n} pages {what}")
        if countries == ["CO"]:
            print("\n".join(getattr(source, "empty", [])[:40]))
    if usage := tavily_usage():
        print("Tavily credits used this month: {} of {}".format(*usage))
    for e in s.status["errors"]:
        print("!", e)
    if not s.status["complete"]:
        raise SystemExit("Scan incomplete")


if __name__ == "__main__":
    main()
