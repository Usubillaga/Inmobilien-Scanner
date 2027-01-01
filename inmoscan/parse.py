"""Turn free text (titles, snippets) into price, area, rooms and risk flags."""
import re

SYMBOL = {"€": "EUR", "eur": "EUR", "euro": "EUR", "euros": "EUR",
          "us$": "USD", "u$s": "USD", "usd": "USD", "u$d": "USD", "b/.": "USD",
          "ars": "ARS", "cop": "COP", "uyu": "UYU", "$u": "UYU",
          "gs": "PYG", "gs.": "PYG", "₲": "PYG", "pyg": "PYG"}
# A bare "$" means the local peso where there is one, and US dollars elsewhere.
BARE_DOLLAR = {"AR": "ARS", "UY": "UYU", "CO": "COP"}

_CUR = r"(?:us\$|u\$s|u\$d|\$u\b|b/\.|€|₲|\$|\b(?:euros?|eur|usd|ars|cop|uyu|pyg|gs)\b\.?)"
_NUM = r"\d{1,3}(?:[.,' \u00a0\u202f]\d{3})+(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d+)?"
_MUL = r"(?:\s*(?P<{0}>mio\.?|millones|mill[oó]n|millions?|mil\b|k\b))?"
_PRICE = re.compile(
    rf"(?P<c1>{_CUR})\s*(?P<n1>{_NUM}){_MUL.format('m1')}(?:\s*(?P<c3>usd|cop|ars|uyu)\b)?"
    rf"|(?P<n2>{_NUM}){_MUL.format('m2')}\s*(?:de\s+)?(?P<c2>{_CUR})", re.I)
# What follows a figure that is not a purchase price: per m2, per month, charges.
_NOT_TOTAL = re.compile(
    r"^\s*(?:/|por|pro|per|al|je|im)?\s*(?:m²|m2|qm|mts?2?\b|mes\b|monat|month|mo\b|noche|night|nacht|d[ií]a\b)", re.I)
_BEFORE_BAD = re.compile(
    r"(?:expensas|hausgeld|comunidad|administraci[oó]n|alquiler|miete|kaltmiete|rent|se[ñn]a|ibi|provision)\W{0,12}$", re.I)

_AREA = re.compile(r"(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d{1,2})?)\s*(?:m²|m2\b|qm\b|mts?2\b|mt2\b|metros\s+cuadrados|sqm\b)", re.I)
_PLOT = re.compile(r"(?:grundst[üu]ck\w*|terreno|lote|parcela|plot|land)\W{0,4}(?:de|von|of|ca\.?|:)?\W{0,3}$", re.I)
_ROOMS = re.compile(r"(\d{1,2})(?:[.,]5)?[\s-]*(?:zimmer|zi\b|hab\b|habitaci|dormitorio|dorm\b|rec[aá]mara|alcoba|ambientes?|bedrooms?)", re.I)
_RENT = re.compile(r"\b(?:alquiler|en alquiler|se alquila|arriendo|se arrienda|zu vermieten|mietwohnung(?:en)?|kaltmiete|for rent|to rent|/mes|/month|pro monat)\b", re.I)
_SALE = re.compile(r"\b(?:venta|vende|vendo|kaufen|kauf|kaufpreis|zu verkaufen|for sale|eigentumswohnung)\b", re.I)
_OVERVIEW = re.compile(
    r"^\s*(?:los |las |die |the )?\d[\d.,]*\+?\s+(?:\w+\s+){0,2}?(?:pisos|casas|departamentos|apartamentos|apartments|houses|homes|viviendas|inmuebles|propiedades|immobilien|wohnungen|h[äa]user|properties|eigentumswohnungen|anuncios)\b"
    r"|^\s*(?:pisos|casas|departamentos|apartamentos|apartments|houses|homes|viviendas|inmuebles|propiedades|immobilien|wohnungen|h[äa]user|properties|eigentumswohnungen)\b"
    r"|\b(?:wohnungen|h[äa]user|immobilien) (?:kaufen|zum kauf)|\b(?:houses|homes|apartments|properties) for sale\b", re.I)

RISKS = [
    ("bare_ownership", r"nuda propiedad|nie(?:ß|ss)brauch|usufructo|wohnrecht|leibrente|renta vitalicia",
     "Someone else keeps the right to live there or use it (usufruct / lifetime right)."),
    ("occupied", r"okupad[oa]|ocupad[oa]s? (?:ilegal|sin t[ií]tulo|por terceros)|(?:piso|vivienda|casa|inmueble) ocupad[oa]|sin posesi[oó]n|no se puede visitar",
     "Occupied or not visitable: eviction can take years and is at your cost."),
    ("tenanted", r"\bvermietet\b|con inquilinos?|alquilad[oa]\b|arrendad[oa]\b|tenanted|kapitalanlage",
     "Sold with a tenant or as an investment: you may not be able to move in."),
    ("leasehold", r"erbbaurecht|erbpacht|leasehold|derecho de superficie",
     "You buy the building but not the land, and pay ground rent."),
    ("possession_only", r"derechos? posesori[oa]s?|derecho de posesi[oó]n|right of possession|\brop\b|falsa tradici[oó]n|cesi[oó]n de derechos|sin escrituras?|boleto de compraventa|derechos? herenciales|derechos? hereditarios",
     "Possession or assigned rights only, not registered ownership."),
    ("auction", r"zwangsversteigerung|versteigerung|teilungsversteigerung|subasta|remate judicial|cesi[oó]n de remate|foreclosure",
     "Auction or repossession: usually no warranty, often no viewing, deposit needed."),
    ("share", r"miteigentumsanteil am haus|proindiviso|cuota indivisa|parte indivisa|fractional|time ?share|multipropiedad",
     "A share of the property, not all of it."),
    ("renovation", r"sanierungsbed[üu]rftig|renovierungsbed[üu]rftig|abriss|a reformar|para reformar|a refaccionar|para refaccionar|para demoler|para remodelar|en ruinas?|fixer",
     "Needs major work: get a builder's quote before comparing the price."),
    ("off_plan", r"en pozo|sobre planos?|en planos|preventa|off[- ]plan|en construcci[oó]n|neubauprojekt",
     "Not built yet: developer insolvency and delay risk."),
    ("pressure", r"western union|moneygram|bitcoin only|due[ñn]o en el exterior|owner (?:is )?abroad|reserv[ae] sin (?:ver|visitar)|vorkasse",
     "Wording typical of advance-payment fraud. Do not send money."),
]
_RISKS = [(k, re.compile(p, re.I), why) for k, p, why in RISKS]
RISK_TEXT = {k: why for k, _, why in RISKS}


def number(raw):
    """'250.000' -> 250000, '1,250,000.50' -> 1250000.5, '1,2' -> 1.2"""
    s = re.sub(r"[ '\u00a0\u202f]", "", raw)
    seps = [c for c in s if c in ".,"]
    if not seps:
        return float(s)
    last = max(s.rfind("."), s.rfind(","))
    tail = len(s) - last - 1
    if len(set(seps)) == 2:  # both used: the last one is the decimal mark
        return float(re.sub(r"[.,]", "", s[:last]) + "." + s[last + 1:])
    if len(seps) > 1 or tail == 3:
        return float(re.sub(r"[.,]", "", s))
    return float(s.replace(",", "."))


def price(text, country):
    """First plausible total price as (amount, currency), or None."""
    for m in _PRICE.finditer(text):
        if _NOT_TOTAL.match(text[m.end():]) or _BEFORE_BAD.search(text[:m.start()]):
            continue
        value = number(m["n1"] or m["n2"])
        mul = (m["m1"] or m["m2"] or "").lower()
        if mul.startswith(("mio", "mill")):
            value *= 1e6
        elif mul in ("mil", "k"):
            value *= 1e3
        cur = (m["c3"] or m["c1"] or m["c2"]).lower()
        code = BARE_DOLLAR.get(country, "USD") if cur == "$" else SYMBOL.get(cur) or SYMBOL.get(cur.rstrip("."))
        if code and value >= 1000:
            return value, code
    return None


def area(text):
    for m in _AREA.finditer(text):
        before = text[:m.start()].rstrip()
        if before.endswith("/") or _PLOT.search(text[:m.start()]):
            continue
        value = number(m[1])
        if 12 <= value <= 2000:
            return value
    return None


def rooms(text):
    m = _ROOMS.search(text)
    return int(m[1]) if m else None


def risks(text):
    return [k for k, rx, _ in _RISKS if rx.search(text)]


def is_rental(text):
    return bool(_RENT.search(text)) and not _SALE.search(text)


def is_overview(title):
    """Category pages ('1,234 flats in Madrid'), which are not one property."""
    return bool(_OVERVIEW.search(title))
