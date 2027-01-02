"""Turn free text (titles, snippets) into price, area, rooms and risk flags."""
import re
import unicodedata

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

_REPORT = re.compile(
    r"precios? (?:de la |de |medio de la )?vivienda|evoluci[oó]n del precio|mietspiegel|immobilienpreise|quadratmeterpreis"
    r"|\blistado de\b|^\s*(?:comprar|ver)\b.*\b(?:pisos|casas|apartamentos|departamentos|inmuebles|viviendas|propiedades)\b"
    r"|\b(?:pisos|casas|apartamentos|departamentos|inmuebles|viviendas|propiedades|terrenos) (?:y \w+ )?(?:en venta|a la venta|en \w+ en venta)\b"
    r"|\bventa de (?:pisos|casas|apartamentos|departamentos|inmuebles|viviendas|propiedades)\b"
    r"|^\s*(?:inicio|home|startseite)\b|\binmobiliaria\b.*\binmuebles\b|precios desde", re.I)
_COUNT = re.compile(
    r"(?<![\d.,])\d+(?:[.,]\d{3})*\+?\s+(?:inmuebles|propiedades|viviendas|resultados|anuncios|avisos|pisos|casas|apartamentos|departamentos"
    r"|immobilien|wohnungen|h[äa]user|angebote|treffer|objekte|ergebnisse|properties|results|listings)\b", re.I)

# "Haus kaufen in Magdeburg" heads a result list; one home's title says more.
_GERMAN_LIST = re.compile(
    r"\b(?:\w*wohnung|\w*haus|immobilie)(?:en)?\s+(?:zu\s+)?kaufen\b|\bzu kaufen in\b|, \w*wohnung kaufen\b", re.I)
_LIST_URL = re.compile(
    r"/suchen?[/?]|/searches/|/s-(?:wohnung|haus|immobilien)|/groups/|[?&]q=|/pag-\d|instagram\.com|facebook\.com|youtube\.com|listado\.mercadolibre\."
    r"|/kaufen/(?:wohnung|haus)/[^/]*$|immosuchmaschine\.de/[gk]/", re.I)
_GONE = re.compile(
    r"propiedad que estabas buscando no est|(?:aviso|anuncio|publicaci[oó]n|inmueble) (?:ya )?no est[aá] disponible|anuncio finalizado"
    r"|(?:anzeige|objekt|expos[eé]) (?:ist )?nicht mehr verf[üu]gbar", re.I)
# Encuentra24 titles: "VENDO CASA | 2 recámaras por 25000.00 en La Chorrera"
_TITLE_USD = re.compile(r"\bpor (\d{4,})\.00 en\b")

RISKS = [
    ("bare_ownership", r"nuda propiedad|nie(?:ß|ss)brauch|usufructo|wohnrecht|leibrente|renta vitalicia",
     "Someone else keeps the right to live there or use it (usufruct / lifetime right)."),
    ("occupied", r"okupad[oa]|ocupad[oa]s? (?:ilegal|sin t[ií]tulo|por terceros)|(?:piso|vivienda|casa|inmueble) ocupad[oa]|sin posesi[oó]n|no se puede visitar|no visitable|sin acceso al interior|okupaci[oó]n|encuentra ocupad[oa]|ocupad[oa] por",
     "Occupied or not visitable: eviction can take years and is at your cost."),
    ("tenanted", r"(?<!nicht )\bvermietete?[nrs]?\b|con inquilinos?|\ben rentabilidad\b|alquilad[oa]\b|arrendad[oa]\b|tenanted",
     "Sold with a tenant: you may not be able to move in."),
    ("leasehold", r"erbbaurecht|erbpacht|leasehold|derecho de superficie",
     "You buy the building but not the land, and pay ground rent."),
    ("possession_only", r"derechos? posesori[oa]s?|derecho de posesi[oó]n|right of possession|\brop\b|falsa tradici[oó]n|cesi[oó]n de derechos|sin escrituras?|boleto de compraventa|derechos? herenciales|derechos? hereditarios",
     "Possession or assigned rights only, not registered ownership."),
    ("auction", r"zwangsversteigerung|versteigerung|teilungsversteigerung|subasta|remate judicial|cesi[oó]n de (?:remate|cr[eé]dito)|deuda hipotecaria|(?:adquisici[oó]n|compra) de (?:un )?cr[eé]dito|non[- ]performing|\bNPL\b|(?:compra|venta) de deuda|foreclosure",
     "Auction or repossession: usually no warranty, often no viewing, deposit needed."),
    ("share", r"miteigentumsanteil am haus|proindiviso|cuota indivisa|parte indivisa|fractional|time ?share|multipropiedad|\d+/\d+ partes|partes del pleno dominio",
     "A share of the property, not all of it."),
    ("renovation", r"(?:sanierungs|renovierungs|modernisierungs)-?(?:bed[üu]rftig|bedarf)|sanierungsobjekt|(?<![a-zäöü])unsaniert|\bzu sanieren|handwerkerhaus|f[üu]r handwerker|abriss|a reformar|para reformar|(?:necesita|requiere|precisa)n? (?:una )?(?:reforma|remodelaci[oó]n)|a refaccionar|para refaccionar|para demoler|para remodelar|en ruinas?|fixer",
     "Needs major work: get a builder's quote before comparing the price."),
    ("off_plan", r"en pozo|sobre planos?|en planos|preventa|off[- ]plan|en construcci[oó]n|obra nueva|neubauprojekt|projekteinheit|erstbezug|niedrigenergiehaus|ausbauhaus|fertighaus|bausatzhaus|traumhaus",
     "New or not built yet: developer and delay risk. Catalogue houses often exclude the plot."),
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
    return next(_each_price(text, country), None)


def _prices(text, country):
    return set(_each_price(text, country))


def _each_price(text, country):
    if country == "PA" and (m := _TITLE_USD.search(text)):
        yield float(m[1]), "USD"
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
            yield value, code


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


def is_gone(text):
    """Portals answer a withdrawn listing with a substitute page."""
    return bool(_GONE.search(text))


def is_overview(title, text="", country="ES", url=""):
    """Category pages, price reports and news, which are not one property."""
    if _LIST_URL.search(url) or (_GERMAN_LIST.search(title) and not _AREA.search(title)):
        return True
    if _OVERVIEW.search(title) or _REPORT.search(title) or _COUNT.search(text[:300]):
        return True
    return len(_prices(text[:600], country)) >= 3


# Cities that share their name with a province or department: "Chinchón, Madrid"
# is a village, and comparing it with the capital would make it look like a bargain.
PROVINCE = {"Valencia", "Alicante", "Murcia", "Almería", "Madrid", "Sevilla", "Zaragoza", "Málaga", "Buenos Aires", "Córdoba",
            "Mendoza", "Maldonado", "Salto", "Colonia del Sacramento"}
ALIAS = {"Ciudad de Panamá": "panama", "Halle (Saale)": "halle", "Colonia del Sacramento": "colonia"}


def plain(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))


def in_city(title, url, city):
    """Whether the listing clearly is in the city itself, so it can be compared."""
    name = re.escape(ALIAS.get(city, plain(city)))
    title = plain(title)
    if city not in PROVINCE:
        return bool(re.search(rf"\b{name}\b", title + " " + re.sub(r"[-_/]", " ", plain(url))))
    if re.search(rf"\b{name}\W+(?:capital|ciudad|centro)\b", title):
        return True
    return bool(re.search(rf"\b(?:en|in)\s+{name}\b", title)) and not re.search(rf"[,(]\s*{name}\b", title)
