"""Temporary: checks offers read from Markdown against the text format. Prints counts only."""
import re
from collections import Counter
from inmoscan import links
from inmoscan.parse import plain
from probe import JOBS, pages
truth = {}
for s, portal, city, mod, form in sorted(JOBS, key=lambda j: j[4] != "text"):
    c, rows, gaps = Counter(), {}, Counter()
    for p in pages(s, portal, city, form):
        raw = p.get("raw_content") or ""
        if form == "markdown":
            text, ads = links.split(raw, p["url"]); p = p | {"raw_content": text, "ads": ads}
        for x in mod.offers(p, city, "apartment"):
            direct = bool(links.AD.search(x["url"]))
            c["offers"] += 1; c["direct"] += direct; c["in city"] += x["in_city"]; c["direct in city"] += direct and x["in_city"]; c["rooms"] += bool(x["rooms"])
            c["only city"] += x["title"].endswith(f" en {city}"); c["long text"] += len(x["snippet"]) > 60; c["estrato"] += x["snippet"].startswith("Estrato")
            words = set(re.findall(r"[a-z]{4,}", plain(x["title"]))) - {"venta", plain(city), "apartamento", "piso"}
            if direct and words: c["has words"] += 1; c["address fits"] += bool(words & set(re.findall(r"[a-z]{4,}", plain(x["url"]))))
            code = re.search(r"\((\d{5})\)", x["title"]); k = x["price"], round(x["area"])
            if k in rows and rows[k][0] != x["url"] and direct: c["same size and price, other address"] += 1
            rows[k] = x["url"], code and code[1]
        c["estrato words"] += len(re.findall("estrato", raw, re.I)); c["estrato read"] += len(mod._ESTRATO.findall(raw)) if "fincaraiz" in portal else 0
        if portal.startswith("klein") and p.get("ads"):
            for u, name, t in links.cards(p):
                m = mod._KLEIN_CARD.search(t); c["cards"] += 1
                why = "ok" if m else "no m2" if "m²" not in t else "no price" if "€" not in t else "price first" if t.index("€") < t.index("m²") else "gap " + re.sub(r"[^\W_]+", "w", t[t.index("m²") + 2:t.index("€")])[:30]
                gaps[why, bool(name) and not mod._NOT_A_HOME.search(name), m is not None and mod.number(m["area"]) <= 400] += 1
        if portal.startswith("yaen") and form == "text" and False:
            t = p["raw_content"]
            for m in re.finditer(r"(\d+) habs?\b", t):
                pre = t[max(0, m.start() - 90):m.start()]; e = pre.rfind("€")
                gaps["eur near" if e >= 0 else "eur far", bool(p.get("ads")), re.sub(r"[^\W_]+", "w", pre[e + 1:])[:24] if e >= 0 else ""] += 1
                post = t[m.end():m.end() + 60]; a = re.search("m²", post); gaps["to m2", re.sub(r"[^\W_]+", "w", post[:a.start()])[:24] if a else None] += 1
    if "fincaraiz" in portal: c["with features"] = sum(len(x["snippet"]) > 60 for p in [] for x in [])
    if form == "text": truth[portal] = rows
    elif portal in truth:
        both = rows.keys() & truth[portal].keys(); c["also in text"] = len(both); c["distinct"] = len(rows); c["text distinct"] = len(truth[portal])
        two = [k for k in both if rows[k][1] and truth[portal][k][1]]; c["both postcodes"] = len(two); c["same postcode"] = sum(rows[k][1] == truth[portal][k][1] for k in two)
    print("##", portal, form, dict(c), gaps.most_common(8) if gaps else "", flush=True)
