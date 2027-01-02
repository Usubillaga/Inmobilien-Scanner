"""Single offers from yaencontre, Idealista and pisos.com pages, as text in Tavily's index.

Like german.py: result lists are split into their offers.
"""
import hashlib
import re

from . import islands, links
from .german import _row
from .parse import PROVINCE, number, plain

PORTALS = ("yaencontre.com", "idealista.com", "pisos.com")
_NUM = r"\d[\d.]*(?:,\d+)?"
# How each portal writes the city itself, as opposed to the province of the same name.
SLUG = {"Alicante": {"alicante-alacant"}, "San Sebastián": {"donostia-san-sebastian", "san-sebastian-donostia", "donostia", "san-sebastian"},
        "Vitoria": {"vitoria-gasteiz", "vitoria"}}
# The city as it is searched for; "San Sebastián capital" would also bring towns of the same name.
# Districts on an official list of disadvantaged areas, or with the lowest income in their city. Portals join neighbouring
# districts, so a name may cover better streets too. Words as parse.plain() writes them. Reviewed 2027-01-02.
LOW_INCOME = {
    # The city's plan for disadvantaged areas (ERACIS) and the 15 poorest areas of Spain (INE, Indicadores Urbanos 2026).
    # Left out: "Avenida de la Paz", which portals join with El Plantinar and El Juncal.
    "ES/Sevilla": ["poligono sur", "la oliva", "letanias", "pajaritos", "amate", "la candelaria", "madre de dios", "tres barrios", "torreblanca",
                   "palmete", "padre pio", "la plata", "rochelambert", "cerezo", "barzola", "poligono norte", "vacie", "bachillera"],
    # The city's plan for disadvantaged areas (ERACIS+, 2024-2028). No list for Zaragoza, where the poorest district is only about a fifth below
    # the average, nor for Santander, where only press reports with income data up to 2018 turned up.
    "ES/Málaga": ["palma palmilla", "la palma", "la palmilla", "campanillas", "asperones", "castanetas", "dos hermanas", "nuevo san andres",
                  "el torcal", "la corta", "cruz verde", "lagunillas", "trinidad", "perchel"],
    # Top of the vulnerability ranking by the city and the UC3M (2017-2018), with all of Puente de Vallecas; Pradolongo also by INE income.
    "ES/Madrid": ["puente de vallecas", "san diego", "entrevias", "portazgo", "numancia", "palomeras bajas", "palomeras sureste",
                  "san cristobal", "san andres", "pradolongo", "zofio"],
    # Over half of the residents in vulnerable areas (city report, 2022). Left out: the villages, where distance to services counts as well,
    # and Benicalap, Malva-rosa and El Cabanyal, which are at the limit or only affected in part.
    "ES/Valencia": ["natzaret", "nazaret", "tres forques", "fontsanta", "fuensanta", "ciutat fallera", "el calvari", "la torre", "sant marcel li",
                    "san marcelino", "na rovella", "fonteta de sant lluis", "orriols", "torrefiel", "creu coberta", "benimamet"],
    # The city's plan for its northern districts.
    "ES/Alicante": ["juan xxiii", "virgen del remedio", "virgen del carmen", "colonia requena", "cuatrocientas viviendas", "sidi ifni", "nou alacant"],
    # Where the city runs social projects. Portals only name the larger district for Espiritu Santo (Espinardo), Los Rosales (El Palmar) and the Cabezos.
    # La Fama is not on that list: added by choice, as prices are low and an income ranking without a clear source puts it near the bottom.
    "ES/Murcia": ["espiritu santo", "espinardo", "los rosales", "el palmar", "cabezo de torres", "la paz", "el carmen", "la fama"],
    # Average personal income under 18,000 euros, city 26,598 (Eustat 2023; Otxarkoaga 2021).
    "ES/Bilbao": ["iturrigorri", "penascal", "otxarkoaga", "uretamendi", "altamira", "arabella", "san francisco", "san frantzisko"],
}
LOW_INCOME_TEXT = ("The district is, at least partly, on an official list of disadvantaged areas or among those with the lowest income in its city. "
                   "Visit it by day and by night; letting and reselling can be harder.")
FULL = {"Santander": "Santander, Cantabria", "Bilbao": "Bilbao, Bizkaia", "San Sebastián": "Donostia-San Sebastián, Gipuzkoa", "Vitoria": "Vitoria-Gasteiz, Álava"}
TOWN = {"Valencia": {"valencia"}, "Alicante": {"alicante", "alicante / alacant", "alicante/alacant"}}
# Basque cities, in either language or both. The provinces have other names.
_BASQUE = {"San Sebastián": r"(?:donostia|san sebastian)(?:\W+(?:donostia|san sebastian))?", "Vitoria": r"(?:vitoria|gasteiz)(?:\W+gasteiz)?", "Bilbao": r"bilbao|bilbo"}
# Idealista writes small towns as "Mula, Río Mula, Murcia": town, district of the province, province.
_COMARCA = re.compile(
    r"^(?:rio mula|vega (?:media|alta|del)|noroeste|altiplano|(?:alto|bajo) guadalentin|campo de cartagena|mar menor|oriental"
    r"|levante|poniente|los velez|(?:alto|valle del|medio) almanzora|almanzora|(?:sierra|los) |filabres|nacimiento|alpujarra"
    r"|(?:alto|bajo|medio) andarax|area metropolitana|metropolitana|cuenca|corredor|zona (?:norte|sur|este|oeste|noroeste|sureste|suroeste)"
    r"|l'|la (?:marina|ribera|costera|safor|plana|canal|vega)|el (?:camp|comtat)|parque natural|area de |vinalopo |marina |vega baja|alto vinalopo|medio vinalopo|bajo vinalopo)")
_KINDS = (r"(?:Piso|Ático|Dúplex|Estudio|Apartamento|Loft|Planta baja|Bajo|Entresuelo|Casa|Chalet|Villa|Bungalow|Finca|Masía|Torre|Adosado"
          r"|Pareado|Cortijo|Edificio|Local|Garaje|Obra nueva)")
_HOUSE = re.compile(r"^(?:casa|chalet|villa|adosad|pareado|finca|masia|torre|bungalow|cortijo)", re.I)
_NOT_A_HOME = re.compile(r"^(?:edificio|local|garaje|parking|plaza|trastero|terreno|solar|parcela|nave|oficina|habitaci|obra nueva)", re.I)
_BLOCK = re.compile(r"edificio (?:completo|entero|en venta)|presentan? (?:en exclusiva )?(?:este )?edificio|se vende edificio|venta de edificio|m[oó]bil[- ]?home|mobile[- ]home|casa m[oó]vil|caravana|\ben (?:un )?camping\b", re.I)
# "Piso en Ronda Sur, Murcia 374.900 €" / "374.900 €" / "3 habs." "2 baños" "145 m²" ...; the first line may be missing.
_YAENCONTRE = re.compile(
    rf"^(?:(?P<name>{_KINDS}[^\n€]{{0,40}}? en [^\n€]{{2,90}}?)\s+)?(?P<price>{_NUM}) ?€[^\n]*\n\s*(?:{_NUM} ?€[^\n]*\n\s*)?"
    rf"(?P<rooms>\d+) habs?\.\s*(?:\d+ ba[ñn](?:o|y)s?\s*)?(?P<area>{_NUM}) m²", re.M)
# The same after the linked name of an offer, on pages that keep their links.
_YAENCONTRE_CARD = re.compile(
    rf"(?P<price>\d{{1,3}}(?:\.\d{{3}})+)\s*€(?!/)[^€]{{0,60}}?(?:{_NUM}\s*€[^€]{{0,40}}?)?(?P<rooms>\d+) habs?\b[^€]{{0,60}}?(?P<area>{_NUM}) m²")
# The name comes before the size in lists and after it on an offer's own page.
_PISOS_LIST = re.compile(
    rf"^(?P<price>{_NUM}) €[^\n]*\n\s*(?P<name>{_KINDS}[^\n€]*)\n\s*(?P<place>[^\n€]+)\n\s*(?:(?P<rooms>\d+) habs?\.\s*)?(?:\d+ baños?\s*)?(?P<area>{_NUM}) m²", re.M)
_PISOS_OWN = re.compile(
    rf"^(?P<price>{_NUM}) €[^\n]*\n\s*(?:(?P<rooms>\d+) habs?\.\s*)?(?:\d+ baños?\s*)?(?P<area>{_NUM}) m²\s+{_NUM} €/m²\s*\n\s*(?P<name>{_KINDS}[^\n€]*)\n\s*(?P<place>[^\n€]+)\n", re.M)


def _is_town(name, city):
    if city in _BASQUE:
        return bool(re.fullmatch(rf"(?:{_BASQUE[city]})(?: capital)?", plain(name).strip()))
    return plain(name).strip() in TOWN.get(city, {plain(city)})


def offers(page, city, kind="apartment"):
    for x in _offers(page, city):
        house = bool(_HOUSE.search(x["title"]))
        if (house == (kind == "house") and x["price"] >= 10_000 and x["area"] and 15 <= x["area"] <= 400 and (x["rooms"] or 0) <= 12
                and not _NOT_A_HOME.search(x["title"]) and not _BLOCK.search(x["snippet"])):
            yield x


def _offers(page, city):
    url, title, raw = page.get("url") or "", page.get("title") or "", page.get("raw_content") or ""
    if "idealista.com/inmueble/" in url:
        amount = re.search(rf"Precio del inmueble: ({_NUM}) €", raw)
        per_m2 = re.search(rf"Precio por m²: ({_NUM}) €/m²", raw)
        if amount and per_m2 and " en venta en " in title:
            name = re.split(r" [—|] ", title)[0]
            parts = [p.strip() for p in name.split(" en venta en ", 1)[1].split(",")]
            inside = _is_town(parts[-1], city) and not (len(parts) > 1 and _COMARCA.search(plain(parts[-2])))
            # Valencia and Alicante: the bilingual name is the city, the Spanish one alone the province.
            if city in TOWN:
                inside = inside and parts[-1] in ("València", "Alicante / Alacant", "Alicante/Alacant")
            if city in islands.ALL:
                town, inside = islands.find(parts, city)
                name = _on_island(name.replace(" en venta en ", " en ", 1), parts[0] if len(parts) > 1 else None, town, city) if inside else name
            size = round(number(amount[1]) / number(per_m2[1]))
            text = raw[per_m2.end():].strip()
            rooms = re.search(r"\b(\d+) (?:habitaciones|dormitorios)", text)
            yield _row(url, name.replace(" en venta en ", " en ", 1), text[:1500], number(amount[1]), size,
                       rooms and number(rooms[1]), inside)
    elif "yaencontre.com/" in url:
        own = "/inmueble-" in url
        here = re.search(r"/(?:venta|venda)/(pisos|casas|cases)/([^/?]+)", url)
        in_list = bool(here) and here[2] in SLUG.get(city, {plain(city)})
        place = city
        if here and city in islands.ALL:
            place = islands.town(here[2], city) or city
            in_list = place != city or islands.island(here[2]) == city
        # A page about one district says so in its address only.
        part = re.search(r"/(?:barrio|distrito)-([^/?]+)", url)
        quarter = part and re.sub(r"\b(?!(?:de|del|la|las|el|los|y|i)\b)\w", lambda m: m[0].upper(), part[1].replace("-", " "))
        # Below this line follow offers from elsewhere.
        shown = raw.split("Te mostramos otros inmuebles")[0]
        if page.get("ads") and not own:
            found = [(m, _END.split(text[m.end():], maxsplit=1)[0], address, name) for address, name, text in links.cards(page | {"raw_content": shown})
                     if (m := _YAENCONTRE_CARD.search(text))]
        else:
            found = [(m, text, None, m["name"]) for m, text in _split(_YAENCONTRE, shown, own)]
        for m, text, address, name in found:
            if address and not re.match(_KINDS, name):
                name = None
            if own:
                name = re.sub(r" en venta en ", " en ", re.split(r" · | - yaencontre", title)[0], count=1)
            if name:
                last = name.rsplit(",", 1)[-1].rsplit(" en ", 1)[-1]
                inside = _is_town(last, city)
                if city in islands.ALL:
                    parts = name.split(" en ", 1)[-1].split(",")
                    town, inside = islands.find([p.strip() for p in [*parts[:-1], last]], city)
                    name = _on_island(name, parts[0].strip() if len(parts) > 1 else None, town, city) if inside else name
            elif in_list:
                name, inside = f"{'Piso' if here[1] == 'pisos' else 'Casa'} en {f'{quarter}, ' if quarter else ''}{place}", True
            else:
                continue
            yield _offer(url, m, name, text, inside, city, own, address)
            if own:  # what follows on the page are other offers
                break
    elif "pisos.com/" in url:
        own = next(_split(_PISOS_OWN, raw, own=True), None) if "/comprar/" in url else None
        for m, text in [own] if own else _split(_PISOS_LIST, raw):
            name = re.sub(r" en venta(?= en )", "", m["name"].strip())
            town = {"alicante - alacant", "alicante alacant"} if city == "Alicante" else {f"{plain(city)} capital"}
            if city not in PROVINCE:  # "General Dávila (Santander)": no province has that name
                town = town | {plain(city)}
            where = plain(m["place"]).strip()
            inside = where in town or any(where.endswith(f"{t})") for t in town)
            if city in _BASQUE:  # "Abando (Distrito Abando. Bilbao)"
                inside = _is_town(re.split(r"\(|\. ", where)[-1].rstrip(")"), city)
            place = m["place"].strip()
            if city in islands.ALL:
                outer = re.search(r"\(([^()]*)\)$", place)
                town = islands.town(re.sub(r" Capital$", "", outer[1].split(". ")[-1] if outer else place), city)
                inside = bool(town)
                if town:
                    place = f"{place.split('(')[0].strip()}, {town}" if outer else town
            elif inside:
                place = f"{place.split('(')[0].strip()}, {city}" if "(" in place else city
            yield _offer(url, m, f"{name.split(' en ')[0]} en {place}", text, inside, city, bool(own), links.of(page, *m.span()))


def _on_island(name, quarter, town, island):
    """Every title ends with the municipality, or with the island if that is all we know."""
    quarter = quarter if quarter and not islands.town(quarter, island) else None
    return f"{name.split(' en ')[0]} en {f'{quarter}, ' if quarter else ''}{town or island}"


# Buttons, or the price of an offer whose size is missing: the description is over.
_END = re.compile(rf"^\s*(?:logo|Llamar.*|Publicidad|Contactar|Estos anuncios también.*|{_NUM} ?€)\s*$", re.M)


def _split(pattern, raw, own=False):
    found = list(pattern.finditer(raw))
    for m, after in zip(found, found[1:] + [None]):
        text = raw[m.end():after.start() if after else m.end() + (1500 if own else 600)]
        text = re.sub(rf"^\s*{_NUM} €/m²", "", text)
        # On an offer's own page the buttons come before the description.
        yield m, text if own else _END.split(text, maxsplit=1)[0]


def _offer(url, m, name, text, inside, city, own, address=None):
    amount, size = number(m["price"]), number(m["area"])
    key = None if own or address else hashlib.sha1(f"{amount}|{size}|{city}".encode()).hexdigest()[:10]
    return _row(url if own else address or url, name, text, amount, size, m["rooms"] and number(m["rooms"]), inside, key)
