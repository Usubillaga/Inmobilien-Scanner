"""Temporary: counts of offers and direct links."""
import re
from collections import Counter
from inmoscan import links, spanish
from probe import JOBS, pages
for s, portal, city, mod, form in JOBS:
    if form != "markdown": continue
    c, g = Counter(), Counter()
    for p in pages(s, portal, city, form):
        text, ads = links.split(p.get("raw_content") or "", p["url"]); q = p | {"raw_content": text, "ads": ads}
        for x in mod.offers(q, city, "apartment"):
            c["offers"] += 1; c["direct"] += x["entry"] is None; c["in city"] += x["in_city"]; c["direct in city"] += x["entry"] is None and x["in_city"]
        if "yaen" in portal and ads:
            for u, name, t in links.cards(q):
                m = spanish._YAENCONTRE_CARD.search(t); i = t.find("€")
                g[bool(m), bool(re.match(spanish._KINDS, name)), "" if m else re.sub(r"[^\W_]+", "w", t[max(0, i - 12):i + 45])] += 1
    print("##", portal, dict(c), g.most_common(7), flush=True)
