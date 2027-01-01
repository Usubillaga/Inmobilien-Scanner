"""Rows for the public page: facts and a description in our own words, never the ad's text."""
import re

from .spanish import PORTALS

KEEP = ("url", "city", "country", "type", "price", "currency", "price_eur", "area", "rooms", "eur_m2",
        "total_eur", "rating", "discount", "comparables", "zone", "risks")
_NOT = re.compile(r"\b(?:kein\w*|ohne|nicht|sin|no|not|without)\W+(?:\w+\W+)?$", re.I)
FEATURES = [(name, re.compile(rx, re.I)) for name, rx in (
    ("vacant", r"leerstehend|bezugsfrei|frei ab sofort|desocupad|entrega inmediata|a estrenar"),
    ("renovated", r"(?<!un)(?<!teil)saniert(?!ungs)|(?<!un)renoviert|modernisiert|reformad|remodelad|reciclad|refaccionad"),
    ("listed building", r"denkmal"),
    ("balcony", r"balkon|loggia|balc[oó]n"),
    ("terrace", r"terrasse|terraza"),
    ("garden", r"\bgarten|gartenanteil|jard[ií]n"),
    ("garage or parking", r"garage|stellplatz|garaje|cochera|parqueadero|estacionamiento|plaza de parking"),
    ("lift", r"aufzug|fahrstuhl|ascensor|elevador"),
    ("cellar or storage room", r"keller(?!geschoss)|trastero|baulera|dep[oó]sito privado"),
    ("fitted kitchen", r"einbauk[üu]che|\bEBK\b|cocina (?:integral|equipada|amoblada)"),
    ("furnished", r"m[öo]bliert|amueblad|amoblad"),
    ("pool", r"piscina|swimmingpool|\bpool\b"),
    ("sea or river view", r"meerblick|vistas? (?:panor[áa]micas? )?al (?:mar|r[íi]o)"),
    ("ground floor", r"\berdgeschoss|planta baja|primer piso"),
    ("top floor", r"dachgeschoss|[áa]tico|penthouse"),
    ("no agent commission", r"provisionsfrei|sin comisi[óo]n"),
)]
_STREET = re.compile(r"^(?:calle|c/|avenida|avda|av\.|plaza|paseo|carretera|camino|carril|vereda|ronda de|travesía)|\d", re.I)
_YEAR = re.compile(r"(?:baujahr|erbaut|errichtet|a[ñn]o de construcci[óo]n|construid[oa] en)\D{0,25}?\b(1[89]\d\d|20[0-3]\d)\b"
                   r"|\b(1[89]\d\d|20[0-3]\d)\b(?: in \w+ \w+)? (?:erbaut|errichtet)", re.I)


def describe(x):
    """What the ad mentions, as keys that the page translates."""
    text = f"{x['title']} {x['snippet'] or ''}"
    found = [name for name, rx in FEATURES
             if any(not _NOT.search(text[max(0, m.start() - 25):m.start()]) for m in rx.finditer(text))]
    m = _YEAR.search(text)
    return {"features": found, "year": m and int(m[1] or m[2])}


def place(x):
    """District, town and postcode, where the portal states them in a fixed order."""
    if x["country"] == "ES" and any(p in x["url"] for p in PORTALS) and " en " in x["title"]:
        parts = [p.strip() for p in x["title"].split(" en ", 1)[1].split(",")][-2:]
        return ", ".join(p for p in parts if len(p) < 50 and not _STREET.search(p)), None
    code = re.search(r"\((\d{5})\)", x["title"]) if x["country"] == "DE" else None
    names = []
    if code and "immowelt.de/" in x["url"]:
        for p in x["title"][:code.start()].split(",")[1:][-2:]:
            p = re.sub(r"^[A-Z] ", "", p.split("·")[-1].strip())
            if p and not re.search(r"\d|stra(?:ß|ss)e|str\.|weg$|platz$|allee$", p) and len(p) < 40 and p not in names:
                names.append(p)
    return ", ".join(names), code and code[1]


def public(x):
    names, code = place(x)
    out = {k: x[k] for k in KEEP}
    for k in ("price_eur", "eur_m2"):
        out[k] = out[k] and round(out[k])
    out["total_eur"] = out["total_eur"] and [round(v) for v in out["total_eur"]]
    out["discount"] = None if out["discount"] is None else round(out["discount"], 3)
    return out | {"features": x["features"], "year": x["year"], "place": names, "code": code}
