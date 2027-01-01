"""Single offers from Fincaraíz, Ciencuadras and Properati pages, as text in Tavily's index.

Like spanish.py: result lists are split, and an offer read from a list links to
that list plus "#offer-...".
"""
import hashlib
import re
import time

from . import links
from .german import _row
from .parse import plain

PORTALS = ("fincaraiz.com.co", "ciencuadras.com", "properati.com.co")
_KIND = r"(?:Apartamento|Apartaestudio|Casa(?:[ -]?(?:campestre|lote))?)"
_COP = r"\$ ?(?P<price>\d{1,3}(?:[.,]\d{3}){2,}|\d{8,12})\b"
_GAP = r"[\s\\·•|,*]*"
_NAME = rf"(?P<name>{_KIND}) en venta en (?P<place>[^\n$]{{2,90}})"
# "$ 685.000.000" "+ $ 280.000 admin" "Casa en Bogotá, Bogotá, d.c." "3 Habs. 3 Baños150 m²" "Casa en venta en suba, bogotá"
_FINCA = re.compile(
    rf"{_COP}{_GAP}(?:\+ ?\$ ?[\d.,]+ *admin\w*\.?{_GAP})?(?:{_KIND} en (?P<where>[^\n$]{{3,110}})\n{_GAP})?(?:(?P<rooms>\d+) Habs?\.?{_GAP})?"
    rf"(?:\d+ Baños?\.?{_GAP})?(?P<area>\d[\d.,]*) ?m[²2](?:[\s#]*{_NAME})?", re.I)
_FINCA_NAME = re.compile(rf"^[#\s]*{_NAME}$", re.M | re.I)
# An offer's own page gives the size first.
_FINCA_OWN = re.compile(rf"{_NAME}\s*\n\s*(?:(?P<rooms>\d+) Habs?\.\s*)?(?:\d+ Baños?\s*)?(?P<area>\d[\d.,]*) m[²2]\s*{_COP}\s*Precio de ?Venta", re.I)
_FINCA_TEXT = re.compile(rf"es una? {_KIND} con ?(?:(?P<rooms>\d+) habitaci\w+)?[^$\n]{{0,40}}?(?P<area>\d[\d.,]*) m[²2][^$\n]{{0,250}}precio de Venta es de {_COP}", re.I)
# "Valor de compra: $2,210,000,000" "Apartamento en venta" "medellín, el poblado, el diamante no. 2" "314.0 m2 Habit. 5"
_CIEN = re.compile(
    rf"Valor de compra:[\s\\]*{_COP}[\s#]*(?P<name>{_KIND}) en venta[\s#]+(?P<place>[^$]{{3,110}}?)\s+(?P<area>\d+(?:\.\d+)?) m2\s+Habit\. (?P<rooms>\d+)", re.I)
_PROPERATI = re.compile(
    rf"(?:^(?P<title>[^\n$]{{3,160}})\n\s*)?{_COP}\s*\n\s*(?P<place>[^\n$]{{3,110}})\n\s*(?:(?P<rooms>\d+) habitaci\w+\s*)?(?:\d+ baños?\s*)?(?P<area>\d[\d.,]*) m[²2]", re.I | re.M)
_PROPERATI_OWN = re.compile(
    rf"(?P<name>{_KIND}) en venta en [^\n$]{{2,90}}\n\s*(?P<place>[^\n$]{{3,110}})\n\s*(?:(?P<rooms>\d+) habitaci\w+\s*)?(?:\d+ baños?\s*)?(?P<area>\d[\d.,]*) m[²2](?P<text>[^$]{{0,1500}}){_COP}", re.I)
_PUBLISHED = re.compile(r"(?:Publicado )?\d{1,2} (ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)\w*\.? (20\d\d)", re.I)
_MONTHS = "ene feb mar abr may jun jul ago sep oct nov dic".split()
_BLOCK = re.compile(r"edificio (?:completo|entero|en venta)|(?:vendo|venta de|se vende) (?:edificio|lote|bodega|local|finca)", re.I)
# Official or longer names of a city, after the name itself.
_LONG = {"Bogotá": {"bogota dc", "bogota d c", "santafe de bogota"}, "Cartagena": {"cartagena de indias"}, "Cúcuta": {"san jose de cucuta"},
         "Pasto": {"san juan de pasto"}, "San Andrés": {"san andres islas", "san andres isla", "archipielago de san andres"}}
# For the search: several capitals share their name with other towns or quarters.
DEPARTMENT = {
    "Medellín": "Antioquia", "Cali": "Valle del Cauca", "Barranquilla": "Atlántico", "Cartagena": "Bolívar", "Santa Marta": "Magdalena",
    "San Andrés": "Archipiélago de San Andrés, Providencia y Santa Catalina", "Pereira": "Risaralda", "Bucaramanga": "Santander",
    "Cúcuta": "Norte de Santander", "Ibagué": "Tolima", "Armenia": "Quindío", "Manizales": "Caldas", "Villavicencio": "Meta", "Pasto": "Nariño",
    "Montería": "Córdoba", "Neiva": "Huila", "Popayán": "Cauca", "Valledupar": "Cesar", "Sincelejo": "Sucre", "Riohacha": "La Guajira",
    "Tunja": "Boyacá", "Yopal": "Casanare", "Florencia": "Caquetá", "Quibdó": "Chocó", "Arauca": "Arauca", "Mocoa": "Putumayo",
    "Leticia": "Amazonas", "San José del Guaviare": "Guaviare", "Inírida": "Guainía", "Mitú": "Vaupés", "Puerto Carreño": "Vichada",
}


# "Estrato: 6", "estrato cuatro" and the portals' "Estrato" "•" "6", but not "estratos 3 y 4" or "estrato 3 habitaciones".
# Districts that are mostly estrato 4, 5 or 6, by general knowledge and not from an official list: the estrato is
# set block by block. They count only where no ad states the estrato. Names as score.same() writes them.
AREAS = {city: set(plain(names).split(", ")) for city, names in {
    "Cali": "ciudad jardin, pance, santa monica, santa monica residencial, normandia, juanambu, la arboleda, arboledas, santa rita, santa teresita, el peñon, cristales, tejares cristales, "
            "multicentro, granada, versalles, san vicente, el ingenio, el lido, nueva tequendama, la flora, urbanizacion la flora, prados del norte, chipichape, los cambulos, san fernando, "
            "san fernando viejo, san fernando nuevo, tejares de san fernando, valle del lili, lili, caney, el caney, ciudad capri, el limonar, el refugio, bochalema, primero de mayo, las quintas de don simon",
    "Bogotá": "cedritos, chico, chico norte, chico norte et ii, chico norte et iii, chico norte ii, chico norte iii, chico reservado, chico navarra, los rosales, rosales, el nogal, antiguo country, el lago, chapinero alto, "
              "santa barbara, santa barbara central, santa barbara occidental, santa barbara oriental, santa ana, santa ana oriental, santa ana occidental, santa paula, santa bibiana, san patricio, "
              "la calleja, el contador, contador, bella suiza, altos de bella suiza, bosque medina, country club, la carolina, los cedros, batan, el batan, pasadena, puente largo, "
              "colina campestre, gilmar, niza, niza norte, la alhambra, modelia, ciudad salitre, ciudad salitre occidental, ciudad salitre oriental, teusaquillo, la soledad, quinta paredes, "
              "el refugio, la cabrera, virrey, emaus",
    "Medellín": "el poblado, poblado, el tesoro, castropol, las palmas, via las palmas, provenza, patio bonito, los naranjos, los balsos, san lucas, la aguacatala, astorga, manila, el campestre, altos del poblado, cola del zorro, "
                "milla de oro, santa maria de los angeles, laureles, laureles nogal, conquistadores, los conquistadores, la castellana, estadio, suramericana, carlos e restrepo, el velodromo, los colores, "
                "loma de los bernal, la mota, belen rosales, lorena, bolivariana, simon bolivar, santa teresita, calasanz, calasanz parte alta",
    "Barranquilla": "villa santos, riomar, altos de riomar, buenavista, villa carolina, altos del prado, alto prado, el prado, paraiso, el golf, miramar, ciudad jardin, villa campestre, villa country, el poblado, "
                    "granadillo, altos del limon, la campiña, el tabor, los nogales, andalucia, nuevo horizonte, betania, las mercedes, el porvenir",
    "Cartagena": "bocagrande, castillogrande, el laguito, laguito, manga, el cabrero, crespo, marbella, pie de la popa, serena del mar, el centro, centro historico, san diego, barcelona de indias, cielo mar",
    "Santa Marta": "rodadero, el rodadero, rodadero reservado, pozos colorados, bello horizonte, bavaria, el prado, urbanizacion salguero, ub salguero, playa salguero, el jardin, jardin",
    "Pereira": "pinares, pinares de san martin, cerritos, alamos, los alamos, circunvalar, circunvalar alamos, la villa, maraya, el jardin, jardin i etapa, jardin ii etapa, sector belmonte, belmonte, los rosales",
    "Bucaramanga": "cabecera del llano, lagos del cacique, sotomayor, nuevo sotomayor, el prado, terrazas, conucos, altos de pan de azucar, pan de azucar, antiguo campestre, la floresta, el jardin, mejoras publicas, bolarqui, san alonso",
    "Manizales": "palermo, la estrella, los rosales, laureles, belen, palogrande, milan, la camelia, la leonora, el cable, alto palermo, san marcel",
    "Armenia": "norte de armenia, los profesionales, la castellana, laureles, alcazar, el nogal, la mariela, coinca",
    "Ibagué": "piedra pintada, rincon de piedra pintada, hacienda piedra pintada, terrazas de piedra pintada, piedrapintada, el vergel, vergel, hacienda santa cruz, cadiz, interlaken, torre ladera",
    "Cúcuta": "caobos, los caobos, la riviera, quinta oriental, br quinta oriental, quinta bosch, br la quinta, ceiba ii, la ceiba, br la ceiba, prados del este, colsag, los pinos, sayago",
}.items()}
_DIGIT = ["uno", "dos", "tres", "cuatro", "cinco", "seis"]
_ESTRATO = re.compile(
    rf"\bestrato(?: socioecon[oó]mico)?(?:[\s:•·*#\\=-]|es\b)*(?P<n>[1-6]|{'|'.join(_DIGIT)})\b(?![.,]?\d|\s*(?:y|a|o|-)\s*[1-6]\b|\s*(?:hab|alcob|ba[ñn]o|m[²2t]))", re.I)
_ESTRATO_URL = re.compile(r"/estrato[:-]([1-6])(?![\d,-])", re.I)
# The next offer of a list begins: its price on a line of its own, or its name.
_NEXT = re.compile(rf"^\s*(?:\$ ?[\d.]{{9,}}\s*$|[#\s]*{_KIND} en venta en )", re.M | re.I)


def estrato(text):
    """The official rating of the area, 1 to 6, if the text states exactly one."""
    found = {m["n"].lower() for m in _ESTRATO.finditer(text or "")}
    found = {int(n) if n.isdigit() else _DIGIT.index(n) + 1 for n in found}
    return found.pop() if len(found) == 1 else None


def _words(name):
    return " ".join(re.findall(r"[a-z0-9ñ]+", plain(name)))


def is_city(name, city):
    return _words(name) in {_words(city), *_LONG.get(city, ())}


def offers(page, city, kind="apartment"):
    for x in _offers(page, city):
        house = x["title"].lower().startswith("casa")
        if (house == (kind == "house") and 20e6 <= x["price"] <= 50e9 and 15 <= x["area"] <= 500
                and (x["rooms"] or 0) <= 12 and not _BLOCK.search(x["snippet"])):
            yield x


def _offers(page, city):
    url, raw = page.get("url") or "", page.get("raw_content") or ""
    if "fincaraiz.com.co/" in url:
        if re.search(r"-en-venta-.*/\d+$", url):
            m = _FINCA_OWN.search(raw)
            named = m or _FINCA_NAME.search(raw)
            m = m or _FINCA_TEXT.search(raw)
            if m and named:
                about = raw.find("Descripción")
                yield _offer(url, m, named["name"], named["place"], raw[about if about > 0 else m.end():][:1500], city, True, raw[:4000])
            return
        yield from _finca_list(page, url, raw, city)
    elif "ciencuadras.com/" in url:
        found = list(_CIEN.finditer(raw))
        for m in found:
            # The city comes first here: "medellín, el poblado, el diamante no. 2".
            yield _offer(url, m, m["name"], ",".join(reversed(m["place"].split(","))), "", city, address=links.of(page, *m.span()))
    elif "properati.com.co/" in url:
        if "/detalle/" in url:
            m = _PROPERATI_OWN.search(raw)
            if m and not _old(m["text"]):
                yield _offer(url, m, m["name"], m["place"].rsplit(",", 1)[0], raw[:1500], city, True, m[0])
            return
        found = list(_PROPERATI.finditer(raw))
        for m, after in zip(found, found[1:] + [None]):
            text = raw[m.end():after.start() if after else m.end() + 300]
            # Many ads have a title of their own; then the address tells what the page lists.
            name = re.match(_KIND, m["title"] or "", re.I) or re.search(r"(?<=/)(?:apartamento|casa)(?=/)", url)
            if name and not _old(text):
                # "Lili, Cali, Valle del Cauca": the department is last.
                yield _offer(url, m, name[0], m["place"].rsplit(",", 1)[0], f"{m['title'] or ''} {text[:300]}", city, address=links.of(page, *m.span()))


_HEAD = re.compile(rf"\A[#*\s]*{_KIND} en venta en [^\n]*\n", re.I)
_FINCA_AD = re.compile(r"/([\w-]+?)-en-venta(?:-en-([\w-]+))?/\d+$")


def _from_address(address, text, city):
    """("apartamento", "Belén rincón, Medellín") from ".../apartamento-en-venta-en-belen-rincon-medellin/123"."""
    m = _FINCA_AD.search(address)
    if not m or not re.match(_KIND, m[1], re.I):
        return None
    words = (m[2] or "").split("-")
    for n in range(len(words)):
        if is_city(" ".join(words[n:]), city):
            quarter = " ".join(words[:n])
            # The address has no accents; the text may show the name with them.
            at = re.search(rf"\b{quarter}\b", plain(text)) if quarter and len(plain(text)) == len(text) else None
            return m[1], ", ".join(p for p in (text[at.start():at.end()].capitalize() if at else quarter, city) if p)
    return m[1], " ".join(words)


def _finca_list(page, url, raw, city):
    found = list(_FINCA.finditer(raw))
    path = re.search(r"/venta/(apartamento|casa)s/", url)
    for m, after in zip(found, found[1:] + [None]):
        # "San nicolas, Cali, Valle del cauca", "Medellín, Antioquia": the department is last.
        where = [p.strip() for p in (m["where"] or "").split(",")]
        address = links.of(page, *m.span())
        known = address and _from_address(address, raw[m.start():m.start() + 900], city)
        at = next((i for i, p in enumerate(where) if is_city(p, city)), None)
        if known:
            name, place = known
        elif m["place"]:
            name, place = m["name"], m["place"]
        elif at is not None:
            name, place = re.search(_KIND, m[0], re.I)[0], ", ".join(where[:at + 1])
        elif path and not m["where"] and any(is_city(p, city) for p in url.split("/")):
            name, place = path[1], city
        else:
            continue
        if at and is_city(place, city):
            place = f"{where[0]}, {city}"
        text = raw[m.end():after.start() if after else m.end() + 600]
        text = _HEAD.sub("", text, count=1)  # the offer's own name, before the description
        yield _offer(url, m, name, place, _NEXT.split(text, maxsplit=1)[0][:600], city, address=address)


def _old(text):
    """Published more than about a year ago."""
    m = _PUBLISHED.search(text)
    now = time.gmtime()
    return bool(m) and (now.tm_year - int(m[2])) * 12 + now.tm_mon - 1 - _MONTHS.index(m[1].lower()) > 13


def _offer(url, m, name, place, text, city, own=False, details="", address=None):
    parts = [p.strip(" .#*") for p in place.split(",") if p.strip(" .#*")]
    inside = bool(parts) and is_city(parts[-1], city)
    if inside:
        # The smallest named area is first; the city is written our way.
        where = ", ".join([*(p[:1].upper() + p[1:] for p in parts[:-1][:1] if not is_city(p, city)), city])
    else:
        where = ", ".join(parts)
    amount = int(re.sub(r"\D", "", m["price"]))
    size = float(re.sub(r"[.](?=\d{3}\b)", "", m["area"].rstrip(".,")).replace(",", "."))
    listed = _ESTRATO_URL.search(url)
    level = estrato(details) or estrato(text) or (listed and int(listed[1]))
    if level:  # first, so that it survives when the text is shortened
        text = f"Estrato {level}. {text}"
    key = None if own or address else hashlib.sha1(f"{amount}|{size}|{city}".encode()).hexdigest()[:10]
    kind = "Casa" if name.lower().startswith("casa") else "Apartamento"
    return _row(address or url, f"{kind} en {where}", text, amount, size, m["rooms"] and int(m["rooms"]), inside, key) | {"currency": "COP"}
