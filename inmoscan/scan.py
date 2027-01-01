"""Run the sources over the chosen countries and store what they find."""
import argparse
import os
import threading

import requests

from . import parse
from .data import CITIES
from .db import DB
from .sources import SourceError, active, clean_url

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
    if not url or not title or parse.is_rental(text) or parse.is_gone(text):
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

    def run(self, countries, max_eur, cities=None):
        st = self.status
        ready, _ = active()
        fx = rates(self.db)
        if len(fx) == 1:
            st["errors"].append("Exchange rates unavailable: only euro prices can be compared")
        jobs = [(s, c, city, kind) for c in countries for city in CITIES[c] if not cities or city in cities
                for kind in ("apartment", "house") for s in ready if c in s.countries]
        jobs = jobs[:int(os.environ.get("MAX_QUERIES", 150))]
        st["total"] = len(jobs)
        failed, filled = {}, set()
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
            st["done"] += 1
        # Whether the results are fit to replace those of an earlier scan.
        st["complete"] = len(fx) > 1 and max(failed.values(), default=0) < 3 and filled >= set(countries)


def main():
    a = argparse.ArgumentParser(description="Scan now, without the web page (for cron).")
    a.add_argument("--countries", default=",".join(CITIES))
    a.add_argument("--cities", help="only these cities, e.g. Erfurt,Gera")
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
    s = Scanner(DB(o.db))
    s.run(countries, o.max_eur, cities)
    print(f"{s.status['found']} results from {s.status['total']} searches")
    for e in s.status["errors"]:
        print("!", e)
    if not s.status["complete"]:
        raise SystemExit("Scan incomplete")


if __name__ == "__main__":
    main()
