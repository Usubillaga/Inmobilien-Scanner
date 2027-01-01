"""Temporary: which pages lose their links. Prints counts and page addresses only."""
import re
from collections import Counter
from inmoscan import links, spanish, colombian
from probe import JOBS, pages
for s, portal, city, mod, form in JOBS:
    if form != "markdown" or portal.split(".")[0] not in ("yaencontre", "immowelt"): continue
    for p in pages(s, portal, city, form):
        raw = p.get("raw_content") or ""
        text, ads = links.split(raw, p["url"]); q = p | {"raw_content": text, "ads": ads}
        hosts = Counter(re.sub(r"[0-9a-f-]{8,}|\d+", "9", u)[:34] for u in re.findall(r"\]\(<?([^)\s>]+)", raw) if not re.search(r"\.(?:jpe?g|png|svg|webp)|mms\.", u))
        ms = list(spanish._YAENCONTRE.finditer(text)) if "yaen" in portal else []
        print("##", p["url"][8:110], "ads", len(ads), "offers", len(list(mod._offers(q, city))), "regex", len(ms), "linked", sum(bool(links.of(q, *m.span(), before=6)) for m in ms),
              "before", sorted(min([m.start() - b for a, b, u in ads if b <= m.start()] or [-1]) for m in ms)[len(ms) // 2:][:1],
              "other at", text.find("Te mostramos otros inmuebles"), len(text), hosts.most_common(3), flush=True)
