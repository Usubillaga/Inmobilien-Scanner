"""Single offers from Fincaraíz, Ciencuadras and Properati pages, as text in Tavily's index.

Like spanish.py: result lists are split, and an offer read from a list links to
that list plus "#offer-...".
"""
import hashlib
import re
import time

from .german import _row
from .parse import plain

PORTALS = ("fincaraiz.com.co", "ciencuadras.com", "properati.com.co")
_KIND = r"(?:Apartamento|Apartaestudio|Casa(?:[ -]?(?:campestre|lote))?)"
_COP = r"\$ ?(?P<price>\d{1,3}(?:[.,]\d{3}){2,}|\d{8,12})\b"
_GAP = r"[\s\\·•|,*]*"
_NAME = rf"(?P<name>{_KIND}) en venta en (?P<place>[^\n$]{{2,90}})"
# "$ 160.000.000" / "+ $ 300.000 admin" / "2 Habs. 1 Baño50 m²"
_FINCA = re.compile(
    rf"{_COP}{_GAP}(?:Precio de ?Venta{_GAP})?(?:\+ ?\$ ?[\d.,]+ *(?:de )?admin\w*\.?{_GAP})?(?:(?P<rooms>\d+) Hab\w*\.?{_GAP})?(?:\d+ Baños?\.?{_GAP})?(?P<area>\d[\d.,]*) ?m[²2]", re.I)
_FINCA_NAME = re.compile(rf"^[#\s]*{_NAME}$", re.M | re.I)
# An offer's own page gives the size first.
_FINCA_OWN = re.compile(rf"{_NAME}\s*\n\s*(?:(?P<rooms>\d+) Habs?\.\s*)?(?:\d+ Baños?\s*)?(?P<area>\d[\d.,]*) m[²2]\s*{_COP}\s*Precio de ?Venta", re.I)
_FINCA_TEXT = re.compile(rf"es una? {_KIND} con ?(?:(?P<rooms>\d+) habitaci\w+)?[^$\n]{{0,40}}?(?P<area>\d[\d.,]*) m[²2][^$\n]{{0,250}}precio de Venta es de {_COP}", re.I)
# "Valor de compra: $2,210,000,000" "Apartamento en venta" "medellín, el poblado, el diamante no. 2" "314.0 m2 Habit. 5"
_CIEN = re.compile(
    rf"Valor de compra:[\s\\]*{_COP}[\s#]*(?P<name>{_KIND}) en venta[\s#]+(?P<place>[^$]{{3,110}}?)\s+(?P<area>\d+(?:\.\d+)?) m2\s+Habit\. (?P<rooms>\d+)", re.I)
_PROPERATI = re.compile(
    rf"(?P<name>{_KIND}) en venta en [^\n$]{{2,90}}\n\s*{_COP}\s*\n\s*(?P<place>[^\n$]{{3,110}})\n\s*(?:(?P<rooms>\d+) habitaci\w+\s*)?(?:\d+ baños?\s*)?(?P<area>\d[\d.,]*) m[²2]", re.I)
_PROPERATI_OWN = re.compile(
    rf"(?P<name>{_KIND}) en venta en [^\n$]{{2,90}}\n\s*(?P<place>[^\n$]{{3,110}})\n\s*(?:(?P<rooms>\d+) habitaci\w+\s*)?(?:\d+ baños?\s*)?(?P<area>\d[\d.,]*) m[²2](?P<text>[^$]{{0,1500}}){_COP}", re.I)
_PUBLISHED = re.compile(r"(?:Publicado )?\d{1,2} (ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)\w*\.? (20\d\d)", re.I)
_MONTHS = "ene feb mar abr may jun jul ago sep oct nov dic".split()
_BLOCK = re.compile(r"edificio (?:completo|entero|en venta)|(?:vendo|venta de|se vende) (?:edificio|lote|bodega|local|finca)", re.I)
# Official or longer names of a city, after the name itself.
_LONG = {"Bogotá": {"bogota dc", "bogota d c", "santafe de bogota"}, "Cartagena": {"cartagena de indias"}, "Cúcuta": {"san jose de cucuta"},
         "Pasto": {"san juan de pasto"}, "San Andrés": {"san andres islas", "san andres isla"}}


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
                yield _offer(url, m, named["name"], named["place"], raw[about if about > 0 else m.end():][:1500], city, True)
            return
        yield from _finca_list(url, raw, city)
    elif "ciencuadras.com/" in url:
        found = list(_CIEN.finditer(raw))
        for m in found:
            # The city comes first here: "medellín, el poblado, el diamante no. 2".
            yield _offer(url, m, m["name"], ",".join(reversed(m["place"].split(","))), "", city)
    elif "properati.com.co/" in url:
        if "/detalle/" in url:
            m = _PROPERATI_OWN.search(raw)
            if m and not _old(m["text"]):
                yield _offer(url, m, m["name"], m["place"].rsplit(",", 1)[0], raw[:1500], city, True)
            return
        found = list(_PROPERATI.finditer(raw))
        for m, after in zip(found, found[1:] + [None]):
            text = raw[m.end():after.start() if after else m.end() + 300]
            if not _old(text):
                # "Lili, Cali, Valle del Cauca": the department is last.
                yield _offer(url, m, m["name"], m["place"].rsplit(",", 1)[0], text[:300], city)


def _finca_list(url, raw, city):
    found, names = list(_FINCA.finditer(raw)), list(_FINCA_NAME.finditer(raw))
    if not found:
        return
    # ".../venta/casas/laureles/occidente/medellin" or ".../venta/casas/medellin/antioquia/2-habitaciones"
    path = re.search(r"/venta/(apartamento|casa)s/([^?#]+)", url)
    places = [_words(p) for p in path[2].split("/")] if path else []
    at = next((i for i, p in enumerate(places) if is_city(p, city)), None)
    listed = at is not None and (path[0], path[1], f"{places[0].capitalize()}, {city}" if at >= 1 else None)
    # Some lists name an offer before its price, others after it; the first offer shows which.
    first = bool(names) and names[0].start() < found[0].start()
    for m, before, after in zip(found, [None] + found, found[1:] + [None]):
        start, end = (before.end() if before else 0, m.start()) if first else (m.end(), after.start() if after else m.end() + 1500)
        own = [n for n in names if start <= n.start() < end]
        if len({plain(n["place"]) for n in own}) == 1:
            yield _offer(url, m, own[0]["name"], own[0]["place"], raw[own[-1].end():end][:600], city)
        elif listed:  # the name would be a guess, but every offer of this page is in the city
            yield _offer(url, m, listed[1], listed[2] or city, "", city)


def _old(text):
    """Published more than about a year ago."""
    m = _PUBLISHED.search(text)
    now = time.gmtime()
    return bool(m) and (now.tm_year - int(m[2])) * 12 + now.tm_mon - 1 - _MONTHS.index(m[1].lower()) > 13


def _offer(url, m, name, place, text, city, own=False):
    parts = [p.strip(" .#*") for p in place.split(",") if p.strip(" .#*")]
    inside = bool(parts) and is_city(parts[-1], city)
    if inside:
        # The smallest named area is first; the city is written our way.
        where = ", ".join([*(p[:1].upper() + p[1:] for p in parts[:-1][:1] if not is_city(p, city)), city])
    else:
        where = ", ".join(parts)
    amount = int(re.sub(r"\D", "", m["price"]))
    size = float(re.sub(r"[.](?=\d{3}\b)", "", m["area"].rstrip(".,")).replace(",", "."))
    key = None if own else hashlib.sha1(f"{amount}|{size}|{city}".encode()).hexdigest()[:10]
    kind = "Casa" if name.lower().startswith("casa") else "Apartamento"
    return _row(url, f"{kind} en {where}", text, amount, size, m["rooms"] and int(m["rooms"]), inside, key) | {"currency": "COP"}
