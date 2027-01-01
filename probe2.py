"""Temporary: counts of Argentine offers."""
import re
from collections import Counter
from statistics import median
from inmoscan import argentine, links
from inmoscan.parse import plain
from probe import JOBS, pages
for portal, query in JOBS:
    c, per, why, sizes, qs = Counter(), [], Counter(), [], Counter()
    for p in pages(portal, query):
        if "remax" in p["url"]: continue
        text, ads = links.split(p.get("raw_content") or "", p["url"]); q = p | {"raw_content": text, "ads": ads}
        rx = next(r for k, r in (("zonaprop", argentine._ZONAPROP), ("argenprop", argentine._ARGENPROP), ("mudafy", argentine._MUDAFY)) if k in p["url"])
        c["regex"] += len(rx.findall(text)); c["ad links"] += len({u for *_, u in ads}); c["usd"] += len(re.findall(argentine._USD, text))
        for k in ("apartment", "house"):
            for x in argentine.offers(q, "Córdoba", k):
                c[k] += 1; c["direct"] += x["entry"] is None; c["in city"] += x["in_city"]; c["rooms"] += bool(x["rooms"]); c["quarter"] += x["title"].count(",") > 0
                per.append(x["price"] / x["area"]); sizes.append(x["area"]); qs[x["title"].split(" en ", 1)[1][:40]] += 1
                w = set(re.findall(r"[a-z]{4,}", plain(x["title"]))) - {"departamento", "cordoba", "casa"}
                if w and x["entry"] is None: c["checkable"] += 1; c["address fits"] += bool(w & set(re.findall(r"[a-z]{4,}", plain(x["url"]))))
                nums = [int(n) for n in re.findall(r"(\d{2,3})(?:,\d+)? ?(?:m2|m²|mts)", x["snippet"])]
                if nums: c["size in text"] += 1; c["size agrees"] += any(abs(n - x["area"]) <= 3 for n in nums)
    print("##", portal, dict(c), "usd/m2", round(median(per)) if per else None, "size", median(sizes) if sizes else None, qs.most_common(8), flush=True)

