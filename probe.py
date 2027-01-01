"""Temporary: measures the layout of result lists in Markdown. Prints counts only."""
import json, os, re, requests
from collections import Counter
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit
from inmoscan import colombian, german, spanish, links
from inmoscan.sources import GERMAN, SPANISH, COLOMBIAN
from inmoscan.parse import plain
JOBS = [(GERMAN, "immowelt.de", "Leipzig", german, "markdown"), (GERMAN, "kleinanzeigen.de", "Leipzig", german, "markdown"), (GERMAN, "kleinanzeigen.de", "Leipzig", german, "text"),
        (SPANISH, "yaencontre.com", "Valencia", spanish, "markdown"), (SPANISH, "yaencontre.com", "Valencia", spanish, "text"),
        (SPANISH, "pisos.com", "Murcia", spanish, "markdown"), (COLOMBIAN, "fincaraiz.com.co", "Medellín", colombian, "markdown"), (COLOMBIAN, "ciencuadras.com properati.com.co", "Medellín", colombian, "markdown")]
Path("cache").mkdir(exist_ok=True)
def pages(s, portal, city, form):
    f = Path(f"cache/{portal.split('.')[0]}-{form}.json")
    if not f.exists():
        r = requests.post("https://api.tavily.com/search", timeout=60, headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
            json={"query": s.query["apartment"].format(s.full(city)), "search_depth": "basic", "max_results": 20, "country": s.index,
                  "include_domains": portal.split(), "include_raw_content": form})
        r.raise_for_status(); f.write_text(json.dumps(r.json())); print("fetched", f.name)
    return json.loads(f.read_text())["results"]
if __name__ == "__main__":
    for s, portal, city, mod, form in JOBS:
        c, d, seg = Counter(), {}, Counter()
        def gap(k, v): d.setdefault(k, []).append(v)
        for p in pages(s, portal, city, form):
            raw = p.get("raw_content") or ""
            text, ads = links.split(raw, p["url"])
            for u in re.findall(r"\]\(([^)\s]+)", raw):
                seg["/".join(re.sub(r"\d+", "9", x)[:14] for x in urlsplit(u).path.split("/")[1:2])] += 1
            c["pages"] += 1; c["pages with ads"] += bool(ads); c["own pages"] += bool(links.AD.search(p["url"]))
            c["newlines"] += raw.count("\n"); c["chars"] += len(raw)
            c["m2"] += len(re.findall(r"\d ?m[²2]", raw)); c["eur"] += len(re.findall(r"\d ?€", raw)); c["cop"] += len(re.findall(r"\$ ?\d", raw))
            got = list(mod.offers(p | {"raw_content": text}, city, "apartment"))
            c["offers"] += len(got); c["offers no ads"] += 0 if ads else len(got)
            c["titles only city"] += sum(x["title"].endswith(f" en {city}") for x in got)
            first = {}
            for a, b, u in ads: first.setdefault(u, []).append((a, b))
            at = sorted((v[0][0], u) for u, v in first.items())
            for (a, u), nxt in zip(at, at[1:] + [(len(text), None)]):
                block, pre = text[a:nxt[0]], text[max(0, a - 120):a]
                c["ads"] += 1; c["links per ad"] += len(first[u]); gap("link text", first[u][-1][1] - first[u][-1][0])
                gap("block", len(block)); gap("lines", block.count("\n"))
                for k, rx in (("price", r"\d[\d.]{4,} ?€|\$ ?\d[\d.]{6,}"), ("m2", r"\d ?m[²2]"), ("rooms", r"\d+ ?(?:Zi\b|Zimmer|hab|Hab)"), ("zip", r"\b\d{5}\b")):
                    m = re.search(rx, block); n = len(re.findall(rx, block))
                    c[k + " in block"] += bool(m); c[k + " twice"] += n > 1; c[k + " before"] += bool(re.search(rx, pre))
                    if m: gap(k + " at", m.start())
                    c[k + " in link"] += any(re.search(rx, text[x:y]) for x, y in first[u])
        print("##", portal, form, {k: v for k, v in c.items() if v}, "| medians", {k: int(median(v)) for k, v in d.items()}, "| paths", seg.most_common(9), flush=True)
