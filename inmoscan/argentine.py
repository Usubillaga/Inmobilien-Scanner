"""Single offers from Zonaprop, Argenprop and Mudafy pages, as Markdown in Tavily's index.

Like german.py: result lists are split into their offers.
"""
import hashlib
import re

from . import links
from .german import _row
from .parse import number, plain

PORTALS = ("zonaprop.com.ar", "argenprop.com", "mudafy.com.ar")
_USD = r"(?:USD|U\$S|US\$) ?\$? ?(?P<price>\d{1,3}(?:\.\d{3})+)"
_NUM = r"\d[\d.]*(?:,\d+)?"
_GAP = r"[\s#*·•|]*"
_COSTS = rf"(?:\+? ?(?:\$|ARS) ?[\d.]+\s*Expensas{_GAP})?"
# "USD 110.000" "$ 130.000 Expensas" "68 m² tot.3 amb.2 dorm.1 baño" "Chile 195" "Nueva Córdoba, Córdoba"
_ZONAPROP = re.compile(
    rf"{_USD}{_GAP}{_COSTS}(?P<area>{_NUM}) m² (?:tot|cub)\.(?:\s*\d+ amb\.)?(?:\s*(?P<rooms>\d+) dorm\.)?[^\n]*\n{_GAP}"
    rf"(?P<street>[^\n]+)\n{_GAP}(?P<place>[^\n]+)", re.I)
# "Chile 195" "USD 74.000" "+ $ 50.000 expensas" "55 m² cubie." "3 dorm."
_ARGENPROP = re.compile(rf"{_USD}{_GAP}{_COSTS}(?P<area>{_NUM}) m² cub\w*\.?(?:{_GAP}(?P<rooms>\d+) dorm)?", re.I)
# "Departamento en venta · Nueva Córdoba, Córdoba Capital" ... "USD 95.000· USD 1.500/m²"
_MUDAFY = re.compile(
    rf"(?P<name>Departamento|Casa|PH) en venta · (?P<place>[^\n]{{3,120}})\n(?P<text>(?:(?!en venta ·)[\s\S]){{0,1200}}?){_USD}\s*·\s*(?:USD|U\$S) ?(?P<per>{_NUM})/m²", re.I)
# Only these pages or places are the city itself, not its province.
CITY = {"Buenos Aires": r"capital federal|\bcaba\b|ciudad (?:autonoma )?de buenos aires", "Córdoba": r"cordoba,? capital|cordoba cb\b|nueva cordoba, cordoba$",
        "Rosario": r"\brosario\b", "Mendoza": r"mendoza,? capital|capital,? mendoza|ciudad de mendoza|mendoza, mendoza"}
FULL = {"Buenos Aires": "Capital Federal (CABA), Buenos Aires", "Córdoba": "Córdoba Capital, Córdoba", "Rosario": "Rosario, Santa Fe", "Mendoza": "Mendoza Capital, Mendoza"}
_BLOCK = re.compile(r"\b(?:en pozo|edificio (?:completo|entero)|en block|terreno|lote|cochera en venta|fideicomiso)\b", re.I)


def offers(page, city, kind="apartment"):
    for x in _offers(page, city):
        if (x["title"].startswith("Casa") == (kind == "house") and 8_000 <= x["price"] <= 20e6 and 15 <= x["area"] <= 600
                and (x["rooms"] or 0) <= 12):
            yield x


def _here(text, city):
    return bool(re.search(CITY[city], re.sub(r"[-_/]+", " ", plain(text))))


def _offers(page, city):
    url, raw = page.get("url") or "", page.get("raw_content") or ""
    here = _here(f"{url} {page.get('title') or ''}", city)
    pattern = next((rx for portal, rx in (("zonaprop.", _ZONAPROP), ("argenprop.", _ARGENPROP), ("mudafy.", _MUDAFY)) if portal in url), None)
    if not pattern or "alquiler" in url or "emprendimientos" in url:
        return
    found = list(pattern.finditer(raw))
    for m, after in zip(found, found[1:] + [None]):
        end = after.start() if after else min(len(raw), m.end() + 1200)
        yield from _offer(page, m, raw[m.end():end], end, here, city)


def _offer(page, m, text, end, here, city):
    g = m.groupdict()
    address = links.of(page, m.start(), m.end())
    if not address and "zonaprop." in page["url"]:
        # There the link stands on the title, right below the figures. One further down may be the next offer's.
        address = links.of(page, m.end(), min(end, m.end() + 12))
    slug = (address or "").split("/")[-1]
    words = f"{g.get('name') or ''} {slug} {page['url']}".lower()
    kind = re.search(r"casa(?=s?\b)|departamento|\bph\b|depto|monoambiente", words)
    place = g.get("place") or ""
    if not place and (named := re.search(r"-en-venta-en-(.+?)(?:-\d+-ambientes?|-monoambiente)?--\d+$", slug)):
        place = named[1].replace("-", " ").title()
    parts = [p.strip(" .#*") for p in place.split(",") if p.strip(" .#*")]
    quarter = parts[0] if parts and not _here(parts[0], city) and plain(parts[0]) != plain(city) else None
    inside = here or _here(place, city)
    where = ", ".join(p for p in (quarter, city) if p) if inside else ", ".join(parts)
    if not kind or not where or "alquiler" in slug:
        return
    amount = number(m["price"])
    size = round(amount / number(m["per"])) if g.get("per") else number(m["area"])
    text = (g.get("text") or text).strip()
    if _BLOCK.search(text[:200]):
        return
    rooms = g.get("rooms") or (r := re.search(r"(\d+) dorm", text)) and r[1]
    key = None if address else hashlib.sha1(f"{amount}|{size}|{city}".encode()).hexdigest()[:10]
    name = "Casa" if kind[0] == "casa" else "Departamento"
    yield _row(address or page["url"], f"{name} en {where}", text[:1500], amount, size, rooms and int(rooms), inside, key) | {"currency": "USD"}
