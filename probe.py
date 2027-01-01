"""Temporary: does the Markdown format keep the links to single offers? Prints counts only."""
import os, re, requests
from collections import Counter
from inmoscan import colombian, german, spanish, links
from inmoscan.sources import GERMAN, SPANISH, COLOMBIAN
from inmoscan.parse import plain
JOBS = [(GERMAN, "immowelt.de", "Leipzig", german), (GERMAN, "kleinanzeigen.de", "Leipzig", german), (SPANISH, "yaencontre.com", "Valencia", spanish),
        (SPANISH, "pisos.com", "Murcia", spanish), (COLOMBIAN, "fincaraiz.com.co", "Medellín", colombian)]
for s, portal, city, mod in JOBS:
    r = requests.post("https://api.tavily.com/search", timeout=60, headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
        json={"query": s.query["apartment"].format(s.full(city)), "search_depth": "basic", "max_results": 20, "country": s.index,
              "include_domains": [portal], "include_raw_content": "markdown"})
    c = Counter(status=r.status_code)
    gaps = {"before": [], "after": []}
    for p in r.json().get("results", []):
        raw = p.get("raw_content") or ""
        c["pages"] += 1; c["with text"] += bool(raw)
        c["any link"] += len(re.findall(r"\]\(", raw)); c["html href"] += len(re.findall(r"href=", raw))
        text, ads = links.split(raw, p["url"])
        c["ad links"] += len(ads); c["distinct ads"] += len({u for *_, u in ads}); c["pages with ads"] += bool(ads)
        c["offers as is"] += len(list(mod.offers(p, city, "apartment")))
        got = list(mod.offers(p | {"raw_content": text}, city, "apartment"))
        c["offers"] += len(got); c["offers on pages with ads"] += len(got) if ads else 0
        for x in got:
            amount = f"{x['price']:,.0f}".replace(",", ".")
            at = [m.start() for m in re.finditer(rf"(?<![\d.]){re.escape(amount)}(?!\d)", text)]
            c["price found once"] += len(at) == 1
            if len(at) != 1 or not ads: continue
            words = {w for w in re.findall(r"\w{4,}", plain(x["title"] + " " + x["snippet"][:150])) if w not in ("venta", plain(city), "wohnung", "piso", "apartamento")}
            def fits(u): return bool(words & set(re.findall(r"[^\W_]{4,}", plain(u.split("//", 1)[1].split("/", 1)[1]))))
            inside = [u for a, b, u in ads if a <= at[0] < b]
            before = [(at[0] - b, u) for a, b, u in ads if b <= at[0]]
            after = [(a - at[0], u) for a, b, u in ads if a > at[0]]
            if inside: c["inside link"] += 1; c["inside fits"] += fits(inside[0])
            if before: d, u = min(before); gaps["before"].append(d); c["before fits"] += fits(u)
            if after: d, u = min(after); gaps["after"].append(d); c["after fits"] += fits(u)
    print("##", portal, dict(c), {k: sorted(v)[len(v) // 2] if v else None for k, v in gaps.items()}, flush=True)
