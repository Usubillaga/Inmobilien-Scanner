"""Temporary: layout of Argentine result lists in Markdown. Prints counts and structure, no ad text."""
import json, os, re, requests
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from inmoscan import links
JOBS = [("zonaprop.com.ar", "departamentos en venta en Córdoba Capital"), ("argenprop.com", "departamentos en venta en Córdoba Capital"), ("remax.com.ar mudafy.com.ar", "departamentos en venta en Córdoba Capital")]
KEEP = set("usd ars tot amb dorm baño baños coch cub cubiertos cubie totales m ambientes ambiente dormitorios dormitorio expensas departamento casa en venta cochera superficie años antigüedad al consultar precio".split())
Path("cache").mkdir(exist_ok=True)
def pages(portal, query):
    f = Path(f"cache/ar-{portal.split('.')[0]}.json")
    if not f.exists():
        r = requests.post("https://api.tavily.com/search", timeout=60, headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
            json={"query": query, "search_depth": "basic", "max_results": 20, "country": "argentina", "include_domains": portal.split(), "include_raw_content": "markdown"})
        r.raise_for_status(); f.write_text(json.dumps(r.json())); print("fetched", f.name)
    return json.loads(f.read_text())["results"]
def mask(t):
    t = re.sub(r"[^\W\d_]+", lambda m: m[0].lower() if m[0].lower() in KEEP else "w", t)
    return re.sub(r"(?:w[ ,.]+){2,}w?", "w+ ", re.sub(r"\d+", "9", t)).replace("\n", "/")
def shape(u):
    return re.sub(r"\d{5,}", "N", re.sub(r"[a-z]+", lambda m: m[0] if m[0] in ("propiedades", "venta", "departamento", "departamentos", "casa", "en", "html", "clasificado", "listings", "emprendimiento", "ambientes") else "w", urlsplit(u).path))[:60]
if __name__ == "__main__":
    for portal, query in JOBS:
        paths, sk, c = Counter(), Counter(), Counter()
        for p in pages(portal, query):
            raw = p.get("raw_content") or ""
            for u in re.findall(r"\]\(<?([^)\s>]+)", raw):
                u = urljoin(p["url"], u)
                if any(d in u for d in portal.split()) and not re.search(r"\.(?:jpe?g|png|svg|webp)", u): paths[shape(u)] += 1
            links.AD = re.compile(r".")
            text, ads = links.split(raw, p["url"])
            ms = list(re.finditer(r"(?:USD|U\$S|US\$)\s*\d{1,3}(?:\.\d{3})+|\d{1,3}(?:\.\d{3})+ USD", text))
            print("##", p["url"][8:120], len(raw), "usd", len(ms), "m2", len(re.findall("m²", text)), "links", len(ads), flush=True)
            for m in ms[1:4]: sk[mask(text[max(0, m.start() - 70):m.end() + 130])] += 1
        print("## PATHS", paths.most_common(12)); [print("## SK", n, s) for s, n in sk.most_common(14)]
