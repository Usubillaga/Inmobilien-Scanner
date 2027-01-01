"""Single offers from Immowelt and Kleinanzeigen pages, as text in Tavily's index.

Most indexed pages are result lists. They state price, size, rooms and postcode
for every offer, so the list is split into its offers. Where the index kept no
link to an offer, as with Immowelt, its link is the list page plus "#offer-...".
"""
import hashlib
import re

from . import links
from .parse import area, number, price

# Postcodes of the cities in data.CITIES, to leave out the surrounding towns.
POSTCODES = {
    "Leipzig": [(4103, 4357)], "Chemnitz": [(9111, 9131), (9224, 9224), (9228, 9228), (9247, 9247)],
    "Magdeburg": [(39104, 39130)], "Halle (Saale)": [(6108, 6132)],
    "Gelsenkirchen": [(45879, 45899)], "Berlin": [(10115, 14199)],
    "Erfurt": [(99084, 99099)], "Jena": [(7743, 7749)], "Weimar": [(99423, 99427)], "Gera": [(7545, 7553)],
    "Suhl": [(98527, 98530)], "Altenburg": [(4600, 4600)],
    "Ilmenau": [(98693, 98694), (98704, 98704), (98708, 98708)], "Arnstadt": [(99310, 99310)],
    "Hamburg": [(20095, 21149), (22041, 22769)], "Hannover": [(30159, 30669)],
    "Hamburg (Umland)": [(21217, 21279), (21423, 21423), (21435, 21435), (21465, 21465), (21502, 21529), (21614, 21614), (21629, 21629),
                         (22844, 22969), (24558, 24568), (25335, 25337), (25421, 25499)],
    "Hannover (Umland)": [(30823, 30989), (31275, 31275), (31303, 31319), (31515, 31515), (31535, 31535), (31832, 31832)],
    # 17438 (Wolgast) and 17440 are left out: they are mostly mainland.
    "Rügen": [(18528, 18528), (18546, 18546), (18551, 18556), (18569, 18586), (18609, 18609)],
    "Usedom": [(17406, 17406), (17419, 17429), (17449, 17459)], "Hiddensee": [(18565, 18565)],
    "Fehmarn": [(23769, 23769)], "Poel": [(23999, 23999)], "Sylt": [(25980, 25999)], "Föhr": [(25938, 25938)],
    "Amrum": [(25946, 25946)], "Pellworm": [(25849, 25849)], "Helgoland": [(27498, 27498)], "Borkum": [(26757, 26757)],
    "Juist": [(26571, 26571)], "Norderney": [(26548, 26548)], "Baltrum": [(26579, 26579)], "Langeoog": [(26465, 26465)],
    "Spiekeroog": [(26474, 26474)], "Wangerooge": [(26486, 26486)],
}
# Towns to search for where the place is a city's surroundings.
TOWNS = {"Hamburg (Umland)": "Pinneberg Norderstedt Ahrensburg Seevetal Umland Hamburg", "Hannover (Umland)": "Garbsen Langenhagen Laatzen Lehrte Region Hannover"}
_NUM = r"\d[\d.]*(?:,\d+)?"
# "99.000 € 1.707 €/m² Wohnung zum Kauf 2 Zimmer · 58 m² · EG Ebersdorf, Chemnitz (09131) ..."
_IMMOWELT = re.compile(
    rf"(?P<price>{_NUM}) € ?{_NUM} €/m² (?P<kind>[\w-]+) zum Kauf(?P<note>[^€]{{0,60}}?) (?:(?P<rooms>{_NUM}) Zimmer · )?"
    rf"(?P<area>{_NUM}) m²(?P<place>[^€]{{0,140}}?)\((?P<zip>\d{{5}})\)")
_FLOOR = re.compile(r"^(?:[ ·,]|\d[\d.,]* m² Grundstück|EG\b|DG\b|\d+[.] (?:Geschoss|UG)|Geschoss [\w/]+|frei ab (?:sofort|[\d.]+))+")
_KLEIN = re.compile(
    rf"(?P<zip>\d{{5}}) (?P<text>\S.*?)(?P<area>{_NUM}) m²(?: · {_NUM} m²)?(?: · (?P<rooms>{_NUM}) Zi\.)?\s*(?P<price>{_NUM}) €(?!/)")
# The same portal without postcodes: text, then size, then price on lines of their own.
_KLEIN_LINES = re.compile(
    rf"^(?P<text>[^\n]{{10,}})\n(?P<area>{_NUM}) m²(?: · (?P<rooms>{_NUM}) Zi\.)?[^\n]*\n(?P<price>{_NUM}) €[^\n]{{0,4}}$", re.M)
# An offer in the Markdown of a list, after its title: "58 m² · 2 Zi." "99.000 € VB".
_KLEIN_CARD = re.compile(rf"(?P<area>{_NUM}) m²(?:\s*·\s*{_NUM} m²)?(?:\s*·\s*(?P<rooms>{_NUM}) Zi\.?)?[^€\d]{{0,60}}(?P<price>{_NUM}) €(?!/)")
# Blocks of flats and shops appear in the same lists but are not a home.
_NOT_A_HOME = re.compile(
    r"mehrfamilienh|mfh\b|wohn- und gesch[äa]ft|gewerbe(?:einheit|objekt|immobilie)|salon|wohneinheiten\b|stellplatz zum kauf|mehrparteien|mobil(?:heim|home)|wohnwagen|wohnmobil|campingplatz|hausboot", re.I)
_FLAT = re.compile(
    r"eigentumswohnung|\d[\d.,]*[- ]?(?:raum|zimmer|zi\.?)[- ]*(?:\w+-?)?wohnung|(?:etagen|dachgeschoss|erdgeschoss|maisonette)-?wohnung", re.I)
_ZIP = re.compile(r"\((\d{5})\)")


def in_city(postcode, city):
    return any(lo <= int(postcode) <= hi for lo, hi in POSTCODES.get(city, []))


def offers(page, city, kind="apartment"):
    for x in _offers(page, city):
        text = f"{x['title']} {x['snippet'][:250]}"
        # House lists also contain flats, and both contain whole buildings.
        if _NOT_A_HOME.search(x["title"]) or (kind == "house" and _FLAT.search(text)):
            continue
        # Anything larger is a block of flats, whatever the text calls it.
        if x["area"] and x["area"] <= 400 and (x["rooms"] or 0) <= 12:
            yield x


def _offers(page, city):
    url, title, raw = page.get("url") or "", page.get("title") or "", page.get("raw_content") or ""
    if "immowelt.de/expose/" in url:
        found = price(title, "DE")
        code = _ZIP.search(title)
        if found and code:
            yield _row(url, title, raw[:1500], found[0], area(title), None, in_city(code[1], city))
    elif "immowelt.de/" in url:
        text = re.sub(r"\s+", " ", raw)
        heads = list(_IMMOWELT.finditer(text))
        for m, after in zip(heads, heads[1:] + [None]):
            name = f"{m['kind']}, {_FLOOR.sub('', m['place']).strip()} ({m['zip']})"
            yield _listed(url, m, name, m["note"] + " " + text[m.end():after.start() if after else m.end() + 400], m["zip"], city)
    elif "kleinanzeigen.de/" in url:
        place = city.split(" (")[0].lower()
        here = place in title.lower() or f"/{place}/" in url.lower()
        # A withdrawn ad shows a result list instead, which starts with a count.
        if "/s-anzeige/" in url and not re.search(r"\d+ - \d+ von ", raw[:3000]):
            found = price(raw[:600], "DE")
            size = re.search(rf"Wohnfläche[\s*:|]+({_NUM}) m²", raw)
            if found and size:
                rooms = re.search(rf"^\W*Zimmer[\s*:|]+({_NUM})", raw, re.M)
                name = raw.split("\n", 1)[0].strip() or title
                code = re.search(r"\b(\d{5}) [A-ZÄÖÜ]", raw[:1500])
                inside = in_city(code[1], city) if code else here and city not in TOWNS
                yield _row(url, name, raw[:1500], found[0], number(size[1]), rooms and number(rooms[1]), inside)
            return
        if page.get("ads"):
            for address, name, text in links.cards(page):
                m = _KLEIN_CARD.search(text)
                if m and not _NOT_A_HOME.search(name):
                    code = re.search(r"\b\d{5}\b", text[:m.start()])
                    about = text[:m.start()].split(name, 1)[-1] if name else text[:m.start()]  # a link may hold only a picture
                    yield _listed(url, m, name[:90].rstrip(" .") + (f" ({code[0]})" if code else ""), about, code and code[0], city, address)
            return
        listed = False
        for line in raw.split("\n"):
            if (m := _KLEIN.search(line)) and not _NOT_A_HOME.search(m["text"]):
                listed = True
                # The page text runs words together: "ChemnitzHelle Wohnung".
                text = re.sub(r"(?<=[a-zäöüß])(?=[A-ZÄÖÜ\d])", " ", m["text"])
                yield _listed(url, m, f"{text[:90].rstrip(' .')} ({m['zip']})", text, m["zip"], city)
        if not listed and here:
            for m in _KLEIN_LINES.finditer(raw):
                if not _NOT_A_HOME.search(m["text"]):
                    yield _listed(url, m, m["text"][:90].rstrip(" ."), m["text"], None, city)


def _listed(url, m, name, text, postcode, city, address=None):
    size, amount = number(m["area"]), number(m["price"])
    key = None if address else hashlib.sha1(f"{amount}|{size}|{postcode}".encode()).hexdigest()[:10]
    return _row(address or url, name, text, amount, size, m["rooms"] and number(m["rooms"]), bool(postcode) and in_city(postcode, city), key)


def _row(url, title, text, amount, size, rooms, inside, entry=None):
    return {"url": url, "title": title, "snippet": text.strip(), "price": amount, "currency": "EUR",
            "area": size, "rooms": rooms, "in_city": inside, "single": True, "entry": entry}
