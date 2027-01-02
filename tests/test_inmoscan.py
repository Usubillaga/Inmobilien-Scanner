import time
import json

import pytest

from inmoscan import colombian, german, parse, publish, scan, sources, spanish
from inmoscan.app import create_app
from inmoscan.data import CITIES, GUIDES, REGION, weeks
from inmoscan.db import DB
from inmoscan.rents import RENTS
from inmoscan.score import rate

FX = {"EUR": 1.0, "USD": 1.1, "COP": 4500.0, "ARS": 1500.0, "PYG": 8000.0, "UYU": 45.0}


@pytest.mark.parametrize("text,country,want", [
    ("Wohnung Leipzig 89.000 € 60 m²", "DE", (89000, "EUR")),
    ("Kaufpreis: 1,2 Mio. €", "DE", (1200000, "EUR")),
    ("1.450 €/m² Kaufpreis 87.000 €", "DE", (87000, "EUR")),
    ("Hausgeld 1.200 € Preis 99.500,00 €", "DE", (99500, "EUR")),
    ("Precio 95 000 €", "ES", (95000, "EUR")),
    ("Depto USD 85.000", "AR", (85000, "USD")),
    ("Depto U$S 85,000 expensas $ 90.000", "AR", (85000, "USD")),
    ("Apartamento $ 350.000.000", "CO", (350000000, "COP")),
    ("Apartamento $350 millones", "CO", (350000000, "COP")),
    ("Apartamento $ 85,000 USD", "CO", (85000, "USD")),
    ("Casa Gs. 450.000.000", "PY", (450000000, "PYG")),
    ("Casa en David $120,000", "PA", (120000, "USD")),
    ("Alquiler 1.200 €/mes", "ES", None),
    ("sin precio", "ES", None),
])
def test_price(text, country, want):
    assert parse.price(text, country) == want


def test_area_skips_plot_and_price_per_m2():
    assert parse.area("Grundstück 600 m², Wohnfläche 120 m²") == 120
    assert parse.area("1.450 €/m², 62,5 m²") == 62.5
    assert parse.area("nada") is None


def test_flags():
    assert "bare_ownership" in parse.risks("Piso en nuda propiedad")
    assert "possession_only" in parse.risks("Lote con derecho posesorio en Bocas")
    assert "leasehold" in parse.risks("Haus auf Erbbaurecht")
    assert parse.risks("Piso luminoso en el centro") == []
    assert parse.is_rental("Piso en alquiler") and not parse.is_rental("Piso en venta, no alquiler")
    assert parse.is_overview("1.234 pisos en venta en Valencia")
    assert parse.is_overview("Wohnungen kaufen in Leipzig")
    assert not parse.is_overview("Piso en venta en calle Colón, Valencia")
    assert not parse.is_overview("3 Zimmer Wohnung in Leipzig")


@pytest.mark.parametrize("title,text", [
    ("Comprar piso en Valencia: Pisos en venta en Valencia, España - precios desde €105", ""),
    ("Piso en venta en Valencia - Tecnocasa.es", "# Piso en venta en Valencia 102 inmuebles 142.500 €"),
    ("Alicante: evolución del precio de la vivienda en venta y alquiler", ""),
    ("Inicio | Tempohogar Valencia", ""),
    ("El fondo quiere vender", "casa 90.000 €, otra 95.000 € y otra 99.000 €"),
])
def test_pages_that_are_not_one_property(title, text):
    assert parse.is_overview(title, text)


def test_german_result_lists_and_withdrawn_listings():
    assert parse.is_overview("Haus kaufen in Magdeburg | RE/MAX")
    assert parse.is_overview("Gelsenkirchen", url="https://www.immowelt.de/suche/kaufen/haus")
    assert not parse.is_overview("Haus kaufen in Leipzig 04249 - 118 m²")
    assert not parse.is_overview("Etagenwohnung in Chemnitz (Hilbersdorf)")
    gone = {"url": "https://x.test/1", "title": "Casa en Cali", "snippet": "Estás viendo esta página porque la propiedad que estabas buscando no está disponible. $ 500.000.000"}
    assert scan.normalise(gone, "CO", "Cali", "house", "t", FX) is None
    assert parse.price("VENDO CASA | 2 recámaras por 25000.00 en La Chorrera. $ 69,000", "PA") == (25000, "USD")


@pytest.mark.parametrize("title,city,want", [
    ("Tuéjar, Valencia: Casa en venta de 5 habitaciones", "Valencia", False),
    ("Casa de 3 habitaciones en venta en El Molar Madrid, Madrid", "Madrid", False),
    ("Piso en venta calle Clavel 1, Vera", "Almería", False),
    ("Venta casa en Murcia (30161): casa 4 habitaciones 377 m²", "Murcia", True),
    ("Piso en Montequinto, Dos Hermanas", "Sevilla", False),
    ("Piso en Centro, Estepona, Málaga", "Málaga", False),
    ("Piso en Delicias, Zaragoza Capital", "Zaragoza", True),
    ("Piso en Cazoña, Santander", "Santander", True),
    ("Piso en Triana, Sevilla Capital", "Sevilla", True),
    ("Piso en Oliveros - Altamira, Almería Capital", "Almería", True),
    ("Piso en El Mercat, València ciudad en venta", "Valencia", True),
    ("Apartamento en Laureles, Medellín", "Medellín", True),
    ("Apartamento en Envigado", "Medellín", False),
])
def test_in_city(title, city, want):
    assert parse.in_city(title, "https://x.test/", city) is want


def test_homes_outside_the_city_are_not_rated():
    rows = rate([listing(i, 100000 + i * 1000) for i in range(6)] + [listing(9, 30000, in_city=0)])
    assert rows[-1]["rating"] == "elsewhere"
    assert {r["rating"] for r in rows[:-1]} == {"normal"}


def test_export_is_self_contained(tmp_path):
    db = DB(tmp_path / "a.db")
    db.save([listing(1, 90000, title="</script><b>x")])
    html = create_app(tmp_path / "a.db").export()
    assert "/static/" not in html and "window.SNAPSHOT" in html and "</script><b>x" not in html


def listing(i, price, area=50, **k):
    return {"url": f"https://x.test/{i}", "title": "Piso", "country": "ES", "city": "Murcia", "type": "apartment",
            "price": price, "currency": "EUR", "price_eur": price, "area": area, "overview": 0, "in_city": 1, "risks": [], **k}


def test_rating():
    rows = [listing(i, p) for i, p in enumerate([100000, 101000, 102000, 103000, 75000, 40000])]
    got = [r["rating"] for r in rate(rows)]
    assert got == ["normal"] * 4 + ["good", "suspicious"]


def test_same_flat_on_many_portals_is_one_comparable():
    assert {r["rating"] for r in rate([listing(i, 100000) for i in range(6)])} == {"unrated"}


def test_normalise():
    raw = {"url": "https://x.test/1?utm_source=a&id=2#z", "title": "Apartamento Medellín", "snippet": "$ 450.000.000, 60 m2"}
    r = scan.normalise(raw, "CO", "Medellín", "apartment", "t", FX)
    assert (r["url"], r["price_eur"], r["area"]) == ("https://x.test/1?id=2", 100000, 60)
    assert scan.normalise({**raw, "url": "javascript:alert(1)"}, "CO", "x", "house", "t", FX) is None
    assert scan.normalise(raw, "CO", "Medellín", "apartment", "t", {"EUR": 1.0})["price_eur"] is None


def test_jsonld():
    ld = {"@graph": [{"@type": "Product", "name": "Casa", "url": "/a", "offers": {"price": "90000", "priceCurrency": "USD"},
                      "mainEntity": {"numberOfBedrooms": 3, "floorSize": {"value": 80},
                                     "address": {"addressLocality": "Unión"}}}]}
    html = f'<script type="application/ld+json">{json.dumps(ld)}</script><script type="application/ld+json">{{bad</script>'
    assert list(sources.from_jsonld(html, "https://x.test/l"))[0] | {} == {
        "url": "https://x.test/a", "title": "Casa", "snippet": "Unión", "price": 90000.0, "currency": "USD", "area": 80, "rooms": 3}


class Resp:
    is_redirect = False

    def __init__(self, text="", status=200):
        self.text, self.status_code = text, status


def test_robots_is_respected(monkeypatch):
    monkeypatch.setattr(sources.time, "sleep", lambda s: None)
    monkeypatch.setattr(sources.requests, "get", lambda *a, **k: Resp("User-agent: *\nDisallow: /*venta"))
    with pytest.raises(sources.SourceError, match="robots"):
        sources.Watch("none.json").fetch("https://x.test/en/venta")
    with pytest.raises(sources.SourceError, match="public"):
        sources.Watch("none.json").fetch("http://127.0.0.1/")


def test_tavily(monkeypatch):
    sent = {}

    class Answer(Resp):
        def json(self):
            return {"results": [{"url": "https://x.test/1", "title": "Casa en Luque", "content": "USD 90.000, 120 m²"}]}

    monkeypatch.setenv("TAVILY_API_KEY", "k")
    monkeypatch.setattr(sources.time, "sleep", lambda s: None)
    monkeypatch.setattr(sources.requests, "post", lambda url, **k: sent.update(k, url=url) or Answer())
    raw = list(sources.Tavily().search("PY", "Luque", "house", 1))[0]
    assert sent["json"]["country"] == "paraguay" and "Luque" in sent["json"]["query"]
    assert scan.normalise(raw, "PY", "Luque", "house", "t", FX)["price"] == 90000


IMMOWELT = """Wohnung zum Kauf 99.000 € 2 Zimmer 58 m² Ebersdorf Chemnitz 09131

1 / 10
99.000 €1.707 €/m²
Wohnung zum Kauf
2 Zimmer
·
58 m²
Ebersdorf, Chemnitz (09131)
Langfristig vermietete Wohnung.
1 / 10
69.000 € 1.124 €/m² Wohnung zum Kauf · provisionsfrei 3 Zimmer · 61,4 m² · 1. Geschoss Lichtenwalde, Niederwiesa (09577) Schön."""


def test_immowelt_list_is_split_into_offers():
    got = list(german.offers({"url": "https://www.immowelt.de/suche/kaufen/x", "raw_content": IMMOWELT}, "Chemnitz"))
    assert [(x["price"], x["area"], x["rooms"], x["in_city"]) for x in got] == [(99000, 58, 2, True), (69000, 61.4, 3, False)]
    assert got[1]["title"] == "Wohnung, Lichtenwalde, Niederwiesa (09577)"
    rows = [scan.normalise(x, "DE", "Chemnitz", "apartment", "t", FX) for x in got]
    assert rows[0]["risks"] == ["tenanted"] and not rows[0]["overview"] and "#offer-" in rows[0]["url"]


def test_kleinanzeigen_lists_and_ads():
    def run(raw, url="https://www.kleinanzeigen.de/s-wohnung-kaufen/chemnitz/c196l3869", title="Chemnitz"):
        return [(x["price"], x["area"], x["rooms"], x["in_city"])
                for x in german.offers({"url": url, "title": title, "raw_content": raw}, "Chemnitz")]
    assert run("909126 ChemnitzHelle Wohnung in ruhiger Lage...45,58 m² · 2 Zi.38.500 €Makler") == [(38500, 45.58, 2, True)]
    assert run("1109130 ChemnitzMehrfamilienhaus mit Hof...741 m² · 20 Zi.599.000 €X") == []
    assert run("Die Wohnung ist schön und hell...\n61 m² · 3 Zi.\n43.680 €\n") == [(43680, 61, 3, False)]
    ad = "https://www.kleinanzeigen.de/s-anzeige/x/1"
    assert run("3 Zimmer\n85.000 €\nWohnfläche 82,60 m²\nZimmer 3\n", ad) == [(85000, 82.6, 3, True)]


def test_house_lists_leave_out_flats_and_blocks():
    text = ("99.000 € 1.707 €/m² Haus zum Kauf 2 Zimmer · 58 m² Ebersdorf, Chemnitz (09131) Schöne 2-Raum-Wohnung. "
            "299.000 € 1.000 €/m² Mehrfamilienhaus zum Kauf 9 Zimmer · 299 m² Ebersdorf, Chemnitz (09131) Ertrag. "
            "199.000 € 1.990 €/m² Reihenhaus zum Kauf 4 Zimmer · 100 m² Ebersdorf, Chemnitz (09131) Mit Garten.")
    page = {"url": "https://www.immowelt.de/suche/kaufen/haus", "raw_content": text}
    assert [x["price"] for x in german.offers(page, "Chemnitz", "house")] == [199000]


def test_rating_uses_the_postcode_when_it_has_enough_offers():
    de = {"country": "DE", "city": "Berlin"}
    cheap = [listing(f"a{i}", 100000 + i * 1000, title="W (12619)", **de) for i in range(8)]
    dear = [listing(f"b{i}", 300000 + i * 1000, title="W (10115)", **de) for i in range(8)]
    lone = [listing("c", 100000, title="W (13351)", **de)]
    rows = {r["url"]: r for r in rate(cheap + dear + lone)}
    assert rows["https://x.test/a0"]["rating"] == "normal" and rows["https://x.test/a0"]["zone"] == "12619"
    assert rows["https://x.test/c"]["zone"] is None


def test_offer_in_a_list_and_on_its_own_page_shows_once():
    rows = rate([listing("l#offer-1", 90000), listing("own", 90000)])
    assert [r["url"] for r in rows] == ["https://x.test/own"]


class Fake:
    name, env, countries = "Fake", (), {"DE", "ES"}

    def search(self, country, city, kind, max_eur):
        if country == "ES":
            raise sources.SourceError("Fake answered HTTP 500")
        yield {"url": f"https://x.test/{city}/{kind}", "title": f"Objekt {city}", "snippet": "80.000 €, 50 m²"}


def test_scan_stores_results_and_reports_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(scan, "active", lambda: ([Fake()], []))
    monkeypatch.setattr(scan, "rates", lambda db: FX)
    db = DB(tmp_path / "a.db")
    s = scan.Scanner(db)
    s.run(["DE", "ES"], 100000)
    assert len(db.listings()) == s.status["found"] == 2 * len(CITIES["DE"])
    assert s.status["errors"] == ["Fake answered HTTP 500"]
    assert s.status["done"] == s.status["total"]


def test_web(tmp_path, monkeypatch):
    for k in ("TAVILY_API_KEY", "BRAVE_API_KEY", "IDEALISTA_KEY", "MELI_ACCESS_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)
    c = create_app(tmp_path / "a.db").test_client()
    page = c.get("/").text
    assert all(g["name"] in page for g in GUIDES.values())
    assert c.get("/api/data").json["listings"] == []
    assert c.post("/api/scan", json={}).status_code == 403
    r = c.post("/api/scan", json={}, headers={"X-Inmoscan": "1"})
    assert r.status_code == 409 and "BRAVE_API_KEY" in r.json["error"]


def test_guides_are_complete():
    assert set(GUIDES) == set(CITIES) == set(sources.TERMS) == {"DE", "ES", "AR", "PY", "UY", "PA", "CO"}
    for g in GUIDES.values():
        assert g["requirements"] and g["advice"] and g["warnings"] and g["sources"]


def test_every_german_city_has_postcodes():
    from inmoscan.data import CITIES
    assert set(CITIES["DE"]) == set(german.POSTCODES)


def test_public_page_has_no_ad_text(tmp_path):
    db = DB(tmp_path / "a.db")
    db.save([listing("expose/1", 90000, title="Wohnung, Hauptstraße 9, Buer, Gelsenkirchen (45894)", country="DE", city="Gelsenkirchen",
                     snippet="Traumhaft! Herr Muster 0177 123. Balkon, kein Aufzug, Baujahr 1968", rooms=2)])
    html = create_app(tmp_path / "a.db").export(for_public=True)
    assert "Muster" not in html and "Hauptstraße" not in html and 'content="noindex"' in html
    assert '"features":["balcony"]' in html and '"year":1968' in html


def test_place_drops_the_street():
    x = {"url": "https://www.immowelt.de/suche/x", "country": "DE"}
    assert publish.place(x | {"title": "Wohnung, Hauptstraße 9, Buer, Gelsenkirchen (45894)"}) == ("Buer, Gelsenkirchen", "45894")
    assert publish.place(x | {"title": "Wohnung, 3 Geschosse · Buer, Gelsenkirchen (45894)"}) == ("Buer, Gelsenkirchen", "45894")


def test_every_page_text_is_translated(tmp_path):
    import re
    from html import unescape
    from pathlib import Path

    from inmoscan.i18n import TEXTS
    page = create_app(tmp_path / "a.db").test_client().get("/").text
    shown = {unescape(t) for t in re.findall(r"<[^>]*\bdata-t\b[^>]*>([^<]*)<", page)}
    js = (Path(scan.__file__).parent / "static/app.js").read_text("utf-8")
    shown |= set(re.findall(r'(?<![\w.])t\("([^"]+)"', js)) | set(parse.RISK_TEXT.values()) | {n for n, _ in publish.FEATURES}
    brands = {n for g in GUIDES.values() for n, _ in g["portals"]}
    assert shown - set(TEXTS) <= brands
    for en, other in TEXTS.items():
        for text in other.values():
            assert text and set(re.findall(r"{\w+}", en)) == set(re.findall(r"{\w+}", text)), en


def test_scan_that_lost_a_country_is_incomplete(tmp_path, monkeypatch):
    monkeypatch.setattr(scan, "active", lambda: ([Fake()], []))
    monkeypatch.setattr(scan, "rates", lambda db: FX)
    s = scan.Scanner(DB(tmp_path / "a.db"))
    s.run(["DE"], 100000)
    assert s.status["complete"]
    s.run(["DE", "ES"], 100000)
    assert not s.status["complete"]


def spain(url, raw, title="", city="Valencia", kind="apartment"):
    return [(x["price"], x["area"], x["rooms"], x["in_city"], x["title"])
            for x in spanish.offers({"url": url, "title": title, "raw_content": raw}, city, kind)]


def test_yaencontre_lists():
    base = "https://www.yaencontre.com/venta/pisos/"
    plain_list = "1 / 28\n134.500€\n4 habs.2 baños178 m²755,62 €/m²\nTranquilo.\n"
    named = "Piso en Ruzafa, Valencia 374.900 €\n374.900 €\n3 habs.\n2 baños\n145 m²\nBonito.\nÁtico en Alfafar 99.000 €\n2 habs.\n1 baño\n70 m²\nX.\n"
    assert spain(base + "valencia/barrio-patraix/f-garaje", plain_list) == [(134500, 178, 4, True, "Piso en Patraix, Valencia")]
    assert spain(base + "torrent", plain_list) == []  # place unknown
    assert [x[3:] for x in spain(base + "valencia", named)] == [(True, "Piso en Ruzafa, Valencia"), (False, "Ático en Alfafar")]
    assert spain(base + "valencia", "Te mostramos otros inmuebles que te pueden interesar\n" + plain_list) == []


def test_idealista_tells_the_city_from_the_province():
    raw = "Precio\nPrecio del inmueble: 54.000 €\nPrecio por m²: 540 €/m²\nPiso de tres dormitorios."
    def run(place, city):
        return spain("https://www.idealista.com/inmueble/1", raw, f"Piso en venta en {place} — idealista", city)[0][1:4:2]
    assert run("Calle X, 3, La Fama, Murcia", "Murcia") == (100, True)
    assert run("Mula, Río Mula, Murcia", "Murcia") == (100, False)
    assert run("Plaza, Mercado, Alicante / Alacant", "Alicante") == (100, True)
    assert run("Agost, L'Alacantí, Alicante", "Alicante") == (100, False)


def test_pisos_com_lists_and_ads():
    url = "https://www.pisos.com/"
    block = "TOP\n338.000 €\n{}\n{}\n4 habs.\n3 baños\n95 m²\nTexto.\n"
    assert spain(url + "venta/casas-x", block.format("Casa adosada en calle Y", "Cortes (Distrito Centro. Madrid Capital)"), city="Madrid", kind="house") \
        == [(338000, 95, 4, True, "Casa adosada en Cortes, Madrid")]
    assert spain(url + "venta/pisos-x", block.format("Piso en Z", "Centro (Getafe)"), city="Madrid")[0][3] is False
    own = "430.000 €\n 4 habs.\n 2 baños\n 162 m²\n 2.654 €/m²\nPiso en venta en Algirós\nAlgirós (Distrito Algirós. València Capital)\nmapa\n"
    assert spain(url + "comprar/piso-1", own) == [(430000, 162, 4, True, "Piso en Algirós, Valencia")]


def test_occupied_home_is_not_a_good_price():
    rows = rate([listing(i, 100000 + i * 1000) for i in range(6)] + [listing(9, 70000, risks=["occupied"])])
    assert rows[-1]["rating"] == "reason" and rows[-1]["comparables"] == 6


def test_spanish_offers_compare_within_the_district():
    es = {"country": "ES", "city": "Valencia"}
    rows = rate([listing(f"yaencontre.com/a{i}", 100000 + i * 1000, title="Piso en Orriols, Valencia", **es) for i in range(8)]
                + [listing(f"yaencontre.com/b{i}", 300000 + i * 1000, title="Piso en Ruzafa, Valencia", **es) for i in range(8)])
    assert {r["rating"] for r in rows} == {"normal"} and rows[0]["zone"] == "Orriols"


def test_portals_search_each_site_and_drop_repeats(monkeypatch):
    asked = []
    page = {"url": "https://www.yaencontre.com/venta/pisos/valencia", "title": "",
            "raw_content": "134.500€\n4 habs.2 baños178 m²755,62 €/m²\nTranquilo.\n"}

    class Reply:
        ok, status_code = True, 200

        def json(self):
            return {"results": [page]}

        def raise_for_status(self):
            pass

    def post(url, json, **k):
        asked.append((json["include_domains"], json["query"]))
        return Reply()

    monkeypatch.setenv("TAVILY_API_KEY", "x")
    monkeypatch.setattr(sources.requests, "post", post)
    monkeypatch.setattr(sources.time, "sleep", lambda s: None)
    got = list(sources.SPANISH.search("ES", "Valencia", "apartment", 150000))
    assert [d for d, _ in asked] == [[p] for p in spanish.PORTALS] and "Valencia" in asked[0][1]
    assert [x["price"] for x in got] == [134500]


def test_island_towns():
    from inmoscan import islands
    assert [len(islands.TOWNS[i]) for i in islands.SPANISH] == [53, 5, 8, 1, 31, 21, 7, 6, 14, 6, 3]
    assert islands.town("Palmas de Gran Canaria(Las)", "Gran Canaria") == "Las Palmas de Gran Canaria"
    assert islands.town("palmas-de-gran-canaria-las", "Gran Canaria") == "Las Palmas de Gran Canaria"
    assert islands.town("Ciudadela", "Menorca") == "Ciutadella de Menorca"
    assert islands.town("San Bartolomé", "Gran Canaria") is None  # Lanzarote
    assert islands.island("isla-gran-canaria") == "Gran Canaria" and islands.island("Palma") is None

    def find(text, here):
        return islands.find([p.strip() for p in text.split(",")], here)
    arona = "Los Cristianos, Arona, Tenerife, Santa Cruz de Tenerife"
    assert find(arona, "Tenerife") == ("Arona", True) and find(arona, "La Palma") == (None, False)
    assert find("Tazacorte, La Palma, Santa Cruz de Tenerife", "Tenerife") == (None, False)
    assert find("Tazacorte, La Palma, Santa Cruz de Tenerife", "La Palma") == ("Tazacorte", True)
    assert find("Salud, Santa Cruz de Tenerife", "Tenerife") == ("Santa Cruz de Tenerife", True)
    assert find("Es Viver, Ibiza", "Ibiza") == ("Ibiza", True)
    assert find("San José, Ibiza, Balears (Illes)", "Ibiza") == ("Sant Josep de sa Talaia", True)


def test_spanish_islands():
    base = "https://www.yaencontre.com/venta/pisos/"
    nameless = "1 / 28\n234.500€\n3 habs.2 baños78 m²3.006 €/m²\nTranquilo.\n"
    named = "Piso en Santa Ponça, Calvià 374.900 €\n374.900 €\n3 habs.\n2 baños\n95 m²\nX.\nPiso en Arona 99.000 €\n2 habs.\n1 baño\n70 m²\nX.\n"
    def titles(*a, city="Mallorca"):
        return [x[3:] for x in spain(*a, city=city)]
    assert titles(base + "calvia/distrito-palmanova", nameless) == [(True, "Piso en Palmanova, Calvià")]
    assert titles(base + "isla-lanzarote", nameless, city="Lanzarote") == [(True, "Piso en Lanzarote")]
    assert titles(base + "calvia", nameless, city="Ibiza") == []
    assert titles(base + "isla-mallorca", named) == [(True, "Piso en Santa Ponça, Calvià"), (False, "Piso en Arona")]
    ad = "Precio\nPrecio del inmueble: 200.000 €\nPrecio por m²: 2.000 €/m²\nPiso."
    assert titles("https://www.idealista.com/inmueble/1", ad, "Piso en venta en Cala Millor, Manacor, Mallorca, Balears (Illes) — idealista") \
        == [(True, "Piso en Cala Millor, Manacor")]
    block = "TOP\n338.000 €\nPiso en calle Y\nPaguera (Calvià)\n4 habs.\n3 baños\n95 m²\nTexto.\n"
    assert titles("https://www.pisos.com/venta/pisos-x", block) == [(True, "Piso en Paguera, Calvià")]
    assert titles("https://www.pisos.com/venta/pisos-x", block, city="Menorca")[0][0] is False


def test_island_offers_compare_within_the_municipality():
    rows = rate([listing(f"pisos.com/a{i}", 100000 + i * 1000, title="Piso en Centro, Inca", country="ES", city="Mallorca") for i in range(8)])
    assert rows[0]["zone"] == "Inca"


def test_only_due_places_are_scanned(monkeypatch):
    monkeypatch.setattr(scan, "active", lambda: ([sources.Tavily(), sources.GERMAN, sources.SPANISH, sources.COLOMBIAN, sources.ARGENTINE], []))
    every = {f"{c}/{city}": 0 for c, names in CITIES.items() for city in names}
    now = 1_900_000_000
    day = 86400
    assert scan.due({p: now - 3 * day for p in every}, 200, now) == []
    week = scan.due({p: now - 7 * day for p in every}, 200, now)
    assert ("DE", "Sylt") not in week and ("ES", "Mallorca") in week and ("ES", "El Hierro") not in week and ("CO", "Bogotá") not in week
    first = scan.due({}, 200, now)
    assert first[0][0] == "DE" and sum({"DE": 4, "ES": 6, "AR": 4}.get(c, 2) for c, _ in first) <= 200
    # A month of Mondays stays within the free quota and reaches every place.
    seen, spent = {p: now - 40 * day for p in every}, 0
    for w in range(1, 11):
        at = now + w * 7 * day
        places = scan.due(seen, 200, at)
        cost = sum({"DE": 4, "ES": 6, "AR": 4}.get(c, 2) for c, _ in places)
        spent += cost if w > 5 else 0
        seen |= {f"{c}/{city}": at for c, city in places}
    assert spent <= 1000 and all(at - t <= (weeks(*p.split("/", 1)) + 1) * 7 * day for p, t in seen.items())


def test_places_not_scanned_keep_their_offers():
    old = {"listings": [{"country": "ES", "city": "Madrid", "price": 1, "year": None}, {"country": "ES", "city": "Murcia", "price": 2},
                        {"country": "ES", "city": "Gone", "price": 3}], "scanned": {"ES/Madrid": 100, "ES/Murcia": 100, "ES/Gone": 100}}
    new = {"listings": [{"country": "ES", "city": "Murcia", "price": 5}, {"country": "ES", "city": "Ibiza", "price": 6}],
           "scanned": {"ES/Murcia": 200}}  # the search for Ibiza failed
    got = publish.merge(new, old, CITIES, 300)
    assert [x["price"] for x in got["listings"]] == [5, 1] and "year" not in got["listings"][1]
    assert got["scanned"] == {"ES/Madrid": 100, "ES/Murcia": 200} and got["updated"] == 200


def test_island_search_drops_the_mainland_and_rentals(monkeypatch):
    raw = "Piso en {} 374.900 €\n374.900 €\n3 habs.\n2 baños\n{} m²\nX.\n"
    pages = [{"url": "https://www.yaencontre.com/inmobiliarias/x", "raw_content": raw.format("Arrecife", 90) + raw.format("Chiva", 80)},
             {"url": "https://www.yaencontre.com/alquiler/pisos/arrecife", "raw_content": raw.format("Arrecife", 70)}]

    class Reply:
        status_code = 200

        def json(self):
            return {"results": pages}

    monkeypatch.setenv("TAVILY_API_KEY", "x")
    monkeypatch.setattr(sources.requests, "post", lambda *a, **k: Reply())
    monkeypatch.setattr(sources.time, "sleep", lambda s: None)
    assert [x["title"] for x in sources.SPANISH.search("ES", "Lanzarote", "apartment", 1)] == ["Piso en Arrecife"]


def colombia(url, raw, city, kind="apartment"):
    return [(x["price"], x["area"], x["rooms"], x["in_city"], x["title"]) for x in colombian.offers({"url": url, "raw_content": raw}, city, kind)]


def test_fincaraiz_lists():
    url = "https://www.fincaraiz.com.co/venta/casas/bogota/bogota-dc"
    raw = ("Image\n\n1 / 25\n\nDestacado\n\n$ 685.000.000\n+ $ 280.000 admin\nCasa en Bogotá, Bogotá, d.c.\n\n3 Habs. 3 Baños150 m²\n\n"
           "Casa en venta en villa magdala, bogotá\n\nEsta casa de 150 M2 vale $ 999.000.000.\n\n"
           "$ 1.790.000.000\n\nCasa en Suba urbano, Bogotá, Bogotá, d.c.\n\n2 Habs. 3 Baños320 m²\n\nCasa en venta en bogotá\n\nX\n\n"
           "$ 460.000.000\n\nCasa en Centro, Ibagué, Tolima\n\n2 Habs. 1 Baño160 m²\n\nCasa en venta en centro, ibagué\n\n"
           "$ 350.000.000.000\n\nCasa en Bogotá, d.c.\n\n3 Habs. 3 Baños132 m²\n\nCasa en venta en bogotá\n")  # a typing error
    assert colombia(url, raw, "Bogotá", "house") == [
        (685000000, 150, 3, True, "Casa en Villa magdala, Bogotá"), (1790000000, 320, 2, True, "Casa en Suba urbano, Bogotá"),
        (460000000, 160, 2, False, "Casa en centro, ibagué")]
    assert colombia(url, raw, "Bogotá") == []
    assert colombia(url, "$ 300.000.000\n2 Habs. 1 Baño60 m²\n", "Bogotá", "house") == [(300000000, 60, 2, True, "Casa en Bogotá")]


def test_fincaraiz_ads():
    url = "https://fincaraiz.com.co/apartamento-en-venta-en-ciudad-jardin-cali/193376777"
    own = "# Apartamento en Venta en Ciudad jardin, Cali\n\n3 Habs.\n\n5 Baños\n\n147 m²\n\n$ 850.000.000\n\nPrecio deVenta\n+ $ 650.000 administración\n"
    assert colombia(url, own, "Cali") == [(850000000, 147, 3, True, "Apartamento en Ciudad jardin, Cali")]
    text = ("# Apartamento en Venta en Las palmas, Medellín\nApartamento en Venta en Las palmas, Medellín es un Apartamento con 3 habitaciones, 2 baños y 100 m². "
            "Fue ingresada el 3 de diciembre. El precio de Venta es de $ 1.100.000.000\n")
    assert colombia(url, text, "Medellín") == [(1100000000, 100, 3, True, "Apartamento en Las palmas, Medellín")]


def test_ciencuadras_and_properati():
    raw = ("Valor de compra: $2,210,000,000\nApartamento en venta\nmedellín, el poblado, el diamante no. 2\n314.0 m2\nHabit. 5\nBaños 5\n"
           "Haz tu oferta sobre este valor: $1,500,000,000\nCasa en venta\nmedellín, laureles\n229.0 m2\nHabit. 3\n")
    assert colombia("https://www.ciencuadras.com/venta/medellin", raw, "Medellín") == [(2210000000, 314, 5, True, "Apartamento en El diamante no. 2, Medellín")]
    block = "Casa en Venta en Cali\n$ 410.000.000\n{}, Valle del Cauca\n4 habitaciones 4 baños 117 m² Piscina\nAgencia\nPublicado 24 nov {}\n"
    year = time.gmtime().tm_year
    got = colombia("https://www.properati.com.co/s/cali/casa/venta", block.format("Lili, Cali", year) + block.format("Cali", year - 3), "Cali", "house")
    assert got == [(410000000, 117, 4, True, "Casa en Lili, Cali")]
    own_title = "Hermoso dúplex cerca al mar\n\n$ 750.000.000\n\nSan Andrés, San Andrés Providencia y Santa Catalina\n\n2 habitaciones 2 baños 85 m²\n"
    isle = "https://www.properati.com.co/s/san-andres/apartamento/venta"
    assert colombia(isle, own_title, "San Andrés") == [(750000000, 85, 2, True, "Apartamento en San Andrés")]
    assert colombia("https://www.properati.com.co/s/san-andres", own_title, "San Andrés") == []  # flat or house unknown


def test_a_list_of_the_cheapest_offers_is_no_yardstick():
    es = {"country": "ES", "city": "Zaragoza"}
    cheap = [listing(f"yaencontre.com/venta/pisos/zaragoza/distrito-delicias/e-baratos#offer-{i}", 50000 + i * 1000, title="Piso en Delicias, Zaragoza", **es) for i in range(9)]
    rows = rate([listing(f"yaencontre.com/a{i}", 120000 + i * 1000, title="Piso en Centro, Zaragoza", **es) for i in range(8)] + cheap)
    assert {r["rating"] for r in rows if "baratos" in r["url"]} == {"suspicious"} and rows[-1]["zone"] is None
    assert {r["rating"] for r in rate(cheap)} == {"normal"}


def test_pisos_names_santander_without_capital():
    def inside(place, city):
        text = f"189.000 €\nPiso en venta en calle Alta\n{place}\n3 habs. 1 baño 70 m²\n"
        return [x["in_city"] for x in spanish.offers({"url": "https://www.pisos.com/venta/pisos-x/", "title": "", "raw_content": text}, city)]
    assert inside("General Dávila (Santander)", "Santander") == [True] and inside("Renedo (Piélagos)", "Santander") == [False]
    assert inside("Centro (Zaragoza)", "Zaragoza") == [False]


def test_colombian_offers_compare_within_the_district():
    rows = rate([listing(f"a{i}", 100000 + i * 1000, title="Casa en Lili, Cali", country="CO", city="Cali") for i in range(8)])
    assert rows[0]["zone"] == "Lili"
    assert publish.place({"country": "CO", "title": "Casa en Calle 5, Cali", "url": "x"}) == ("Cali", None)


def test_every_colombian_capital_has_its_department():
    assert set(colombian.DEPARTMENT) == set(CITIES["CO"]) - {"Bogotá"}
    assert sources.COLOMBIAN.full("San Andrés").startswith("San Andrés, Archipiélago") and sources.COLOMBIAN.full("Bogotá") == "Bogotá"
    assert sources.SPANISH.full("Murcia") == "Murcia capital" and sources.SPANISH.full("Ibiza") == "Ibiza"
    assert colombian.is_city("archipielago de san andres", "San Andrés") and not colombian.is_city("san andres et. ii", "San Andrés")


def test_estrato_is_read():
    for text, want in (("Estrato: 6", 6), ("Estrato\n\n•\n\n4\n\n•", 4), ("estrato cuatro", 4), ("Estrato 3, 2 baños. ESTRATO 3", 3), ("El estrato es 5.", 5),
                       ("estratos 3 y 4", None), ("estrato 3 y 4", None), ("Estrato 3 habitaciones", None), ("estrato 2. Estrato 5", None),
                       ("estrato alto", None), ("Estrato 12", None), ("", None)):
        assert colombian.estrato(text) == want, text
    url = "https://www.fincaraiz.com.co/venta/casas/cali/valle-del-cauca"
    raw = ("$ 300.000.000\n2 Habs. 1 Baño60 m²\nCasa en venta en lili, cali\nLinda casa.\n\n"
           "$ 610.000.000\n\nOtra casa, estrato 6.\n\n"  # without size: not an offer, and its estrato is not the first one's
           "$ 400.000.000\n2 Habs. 1 Baño70 m²\nCasa en venta en lili, cali\nBonita, estrato 5.\n")
    got = list(colombian.offers({"url": url, "raw_content": raw}, "Cali", "house"))
    assert [colombian.estrato(x["snippet"]) for x in got] == [None, 5]
    ad = ("Casa en Venta en Lili, Cali\n\n3 Habs.\n\n2 Baños\n\n90 m²\n\n$ 500.000.000\n\nPrecio deVenta\nEstrato\n\n•\n\n4\n\n•\n\nDescripción\n\nLinda.")
    x, = colombian.offers({"url": "https://fincaraiz.com.co/casa-en-venta-en-lili-cali/1", "raw_content": ad}, "Cali", "house")
    assert x["snippet"].startswith("Estrato 4. ")


def test_estrato_decides_the_comparison():
    co = {"country": "CO", "city": "Cali"}
    low = [listing(f"l{i}", 50000 + i * 500, title="Casa en Cali", snippet="Estrato 2. X", **co) for i in range(6)]
    high = [listing(f"h{i}", 200000 + i * 500, title="Casa en Cali", snippet="Estrato 6. X", **co) for i in range(9)]
    alone = listing("a", 90000, title="Casa en Cali", snippet="Estrato 3.", **co)
    unknown = listing("u", 90000, title="Casa en Cali", snippet="", **co)
    rows = {x["url"]: x for x in rate(low + high + [alone, unknown])}
    assert len(rows) == 9  # below estrato 4 or unknown: left out, and no yardstick
    assert all(x["rating"] == "normal" and x["zone"] == "estrato 6" and x["comparables"] == 9 for x in rows.values())
    assert rate([listing("d", 1, title="Haus Estrato 4")])[0]["estrato"] is None


def test_estrato_follows_from_the_district():
    co = {"country": "CO", "city": "Medellín"}
    def ads(n, place, level, price):
        return [listing(f"{place}{level}{i}", price + i * 700, title=f"Casa en {place}, Medellín", snippet=f"Estrato {level}." if level else "", **co) for i in range(n)]
    rows = {x["url"]: x for x in rate(ads(4, "Laureles", 5, 200000) + ads(2, "Laureles", None, 210000) + ads(2, "Belén", 3, 100000) + ads(1, "Belén", None, 90000)
                                     + ads(2, "Centro", 2, 50000) + ads(2, "Centro", 4, 90000) + ads(1, "Centro", None, 60000))}
    got = {u.split("/")[-1]: (x["estrato"], x["estrato_likely"]) for u, x in rows.items()}
    assert got["LaurelesNone0"] == (5, True) and got["Laureles50"] == (5, False)
    assert rows["https://x.test/LaurelesNone0"]["zone"] == "estrato 5" and rows["https://x.test/LaurelesNone0"]["comparables"] == 6
    assert not any(u.startswith("Belén") for u in got)
    assert [u for u in got if u.startswith("Centro")] == ["Centro40", "Centro41"]  # the ads disagree about the district
    from inmoscan.score import estratos
    first = estratos(ads(2, "Belén", 3, 100000))
    assert first == {"Medellín/belen": {"100000-50": 3, "100700-50": 3}}
    # Statements of an earlier scan count, also against what the district is known for.
    first = estratos(ads(2, "Conquistadores", 4, 100000))
    later = rate(ads(1, "Conquistadores", 4, 120000) + ads(1, "Conquistadores", None, 90000), first)
    assert [x["estrato"] for x in later] == [4, 4]
    assert rate(ads(1, "Conquistadores", None, 90000)) and not rate(ads(1, "Conquistadores", None, 90000), estratos(ads(3, "Conquistadores", 3, 100000)))


def test_every_place_has_a_state():
    from inmoscan.data import REGION
    assert set(REGION) == {f"{c}/{city}" for c, cities in CITIES.items() for city in cities}
    assert REGION["CO/Medellín"] == "Antioquia" and REGION["DE/Sylt"] == "Schleswig-Holstein" and REGION["ES/Ibiza"] == "Illes Balears"


def test_links():
    from inmoscan.sources import clean_url, usable
    assert clean_url("https://Fincaraiz.com.co/a?utm_source=x") == "https://www.fincaraiz.com.co/a"
    assert clean_url("https://ca.yaencontre.com/venda") == "https://ca.yaencontre.com/venda"
    for url, ok in (("https://www.facebook.com/groups/1", False), ("https://www.airbnb.com.co/x", False), ("https://www.booking.com/h", False),
                    ("https://www.fincaraiz.com.co/x", True), ("https://notfacebook.com/x", True)):
        assert usable(url) is ok


def markdown(url, raw):
    from inmoscan import links
    text, ads = links.split(raw, url)
    return {"url": url, "title": "", "raw_content": text, "ads": ads}


def test_offers_from_lists_get_their_own_address():
    from inmoscan import german, spanish
    url = "https://www.fincaraiz.com.co/venta/apartamentos/medellin/antioquia"
    raw = ("[![foto](https://x/1.jpg)\n\n$ 450.000.000\n\n\\+ $ 300.000 admin\n\n3 Habs.\n\n2 Baños\n\n96 m²\n\n## Apartamento en venta en belén rincón, medellín\n\nEstrato 4, balcón.]"
           "(/apartamento-en-venta-en-belen-rincon-medellin/192219926)\n\n"
           "[$ 500.000.000\n\n2 Habs.\n\n1 Baño\n\n70 m²\n\nLindo](https://www.fincaraiz.com.co/apartamento-en-venta-en-sabaneta/55)\n")
    got = list(colombian.offers(markdown(url, raw), "Medellín"))
    assert [(x["url"].split(".co/")[1], x["title"], x["in_city"], x["entry"]) for x in got] == [
        ("apartamento-en-venta-en-belen-rincon-medellin/192219926", "Apartamento en Belén rincón, Medellín", True, None),
        ("apartamento-en-venta-en-sabaneta/55", "Apartamento en sabaneta", False, None)]
    assert got[0]["snippet"].startswith("Estrato 4")

    url = "https://www.kleinanzeigen.de/s-wohnung-kaufen/leipzig/c196l4233"
    raw = ("[![Bild](https://x/1.jpg)](/s-anzeige/helle-wohnung/111-196-1)\n\n04229 Plagwitz\n\n## [Helle Wohnung](/s-anzeige/helle-wohnung/111-196-1)\n\nSchön, kostet 5 € mehr.\n\n"
           "58 m²\n·\n2 Zi.\n\n99.000 € VB\n\n[Zweite Wohnung](/s-anzeige/zweite/222-196-1)\n\n04103 Mitte\n\n70 m² · 3 Zi.\n\n150.000 €\n\n"
           "[Ohne Größe](/s-anzeige/dritte/333-196-1)\n\n80.000 €\n")
    got = list(german.offers(markdown(url, raw), "Leipzig"))
    assert [(x["url"].split("/")[-1], x["price"], x["area"], x["title"], x["in_city"]) for x in got] == [
        ("111-196-1", 99000, 58, "Helle Wohnung (04229)", True), ("222-196-1", 150000, 70, "Zweite Wohnung (04103)", True)]

    url = "https://www.pisos.com/venta/pisos-murcia_capital"
    raw = ("99.000 €\n\n[Piso en Calle Mayor](/comprar/piso-centro-11_22)\n\nCentro (Murcia Capital)\n\n3 habs.\n\n1 baño\n\n80 m²\n\nTexto\n\n"
           "120.000 €\n\n[Piso en El Carmen](/comprar/piso-carmen-33_44)\n\nEl Carmen (Murcia Capital)\n\n2 habs.\n\n1 baño\n\n60 m²\n")
    got = list(spanish.offers(markdown(url, raw), "Murcia"))
    assert [(x["url"].split("/")[-1], x["price"]) for x in got] == [("piso-centro-11_22", 99000), ("piso-carmen-33_44", 120000)]

    url = "https://www.yaencontre.com/venta/pisos/valencia"
    raw = ("[Piso en Patraix, Valencia](/venta/piso/inmueble-1-2)\n\nNuevo\n\n149.000\xa0€\n\n~~160.000\xa0€~~ 7%\n\n3 habs. 1 baño 80 m²\n\nTexto\n\n"
           "[Piso en Ruzafa, Valencia](/venta/piso/inmueble-3-4)\n\n200.000 €\n\n2 habs. 1 baño 70 m²\n")
    got = list(spanish.offers(markdown(url, raw), "Valencia"))
    assert [(x["url"].split("/")[-1], x["price"], x["area"], x["in_city"]) for x in got] == [("inmueble-1-2", 149000, 80, True), ("inmueble-3-4", 200000, 70, True)]


def test_an_offer_between_two_links_keeps_the_list_address():
    from inmoscan import links
    page = {"ads": [(0, 5, "a"), (8, 12, "b")]}
    assert links.of(page, 1, 3) == "a" and links.of(page, 6, 8) is None and links.of(page, 3, 9) is None


def test_the_day_an_offer_was_first_seen_is_kept():
    from inmoscan.publish import merge
    day = 86400
    offer = {"country": "ES", "city": "Murcia", "type": "apartment", "price": 90000, "area": 70.2, "url": "a"}
    old = {"listings": [dict(offer), offer | {"city": "Madrid", "url": "m", "seen": 95}], "scanned": {"ES/Murcia": 100 * day, "ES/Madrid": 100 * day}}
    new = {"listings": [offer | {"url": "b", "area": 70, "seen": 110}, offer | {"url": "c", "price": 80000, "seen": 110}], "scanned": {"ES/Murcia": 110 * day}}
    got = merge(new, old, CITIES, 110 * day)["listings"]
    assert {x["url"]: x["seen"] for x in got} == {"b": 100, "c": 110, "m": 95}


def test_argentine_lists():
    from inmoscan import argentine
    zona = "https://www.zonaprop.com.ar/departamentos-venta-cordoba-cb.html"
    raw = ("## USD 75.000\n\n## $ 130.000 Expensas\n\n### 48 m² tot.2 amb.1 dorm.1 baño\n\n#### Chile 195\n\n#### Nueva Córdoba, Córdoba\n\n"
           "## [Departamento renovado](/propiedades/clasificado/veclapin-depto-renovado-5512345.html)\n\nTexto\n\n"
           "## USD 90.000\n\n### 60 m² tot.3 amb.2 dorm.1 baño\n\n#### Colón 1\n\n#### Centro, Córdoba\n\nSin enlace propio y con un texto largo.\n\n"
           "[foto](/propiedades/clasificado/veclapin-otro-5599999.html)\n")
    got = list(argentine.offers(markdown(zona, raw), "Córdoba"))
    assert [(x["price"], x["currency"], x["area"], x["rooms"], x["title"], x["in_city"], x["url"].split("/")[-1], bool(x["entry"])) for x in got] == [
        (75000, "USD", 48, 1, "Departamento en Nueva Córdoba, Córdoba", True, "veclapin-depto-renovado-5512345.html", False),
        (90000, "USD", 60, 2, "Departamento en Centro, Córdoba", True, "departamentos-venta-cordoba-cb.html", True)]
    # A page of the whole province: the town is not the capital.
    away = markdown("https://www.zonaprop.com.ar/departamentos-venta-cordoba.html", raw.replace("Centro, Córdoba", "Villa Carlos Paz, Córdoba"))
    assert [x["in_city"] for x in argentine.offers(away, "Córdoba")] == [True, False]

    arg = "https://www.argenprop.com/departamentos/venta/rosario"
    raw = ("[Mitre 100\n\nUSD 64.000\n\n\\+ $ 50.000 expensas\n\n* 41 m² cubie.\n* 1 dorm.\n\n## Lindo](/departamento-en-venta-en-centro-rosario-2-ambientes--18511181)\n")
    x, = argentine.offers(markdown(arg, raw), "Rosario")
    assert (x["price"], x["area"], x["rooms"], x["in_city"], x["url"].split("--")[1]) == (64000, 41, 1, True, "18511181")

    mud = "https://mudafy.com.ar/venta/casas/mendoza-mendoza-capital"
    raw = ("## [Casa en venta · Quinta Sección, Mendoza Capital](/casas/san-martin-100-casa-en-venta-820118)\n\nLinda casa de 3 dormitorios\n\nExpensas ARS 5.000\n\nUSD 150.000· USD 1.500/m²\n")
    x, = argentine.offers(markdown(mud, raw), "Mendoza", "house")
    assert (x["price"], x["area"], x["rooms"], x["title"], x["url"].split("-")[-1]) == (150000, 100, 3, "Casa en Quinta Sección, Mendoza", "820118")
    assert not list(argentine.offers(markdown(mud, raw), "Mendoza"))


def test_basque_cities_in_both_languages():
    raw = "Precio\nPrecio del inmueble: 300.000 €\nPrecio por m²: 3.000 €/m²\nPiso."
    def inside(place, city):
        return spain("https://www.idealista.com/inmueble/1", raw, f"Piso en venta en {place} — idealista", city)[0][3]
    for place in ("Calle X, Gros, Donostia-San Sebastián", "Gros, San Sebastián", "Gros, Donostia / San Sebastián"):
        assert inside(place, "San Sebastián")
    assert not inside("Centro, San Sebastián de los Reyes", "San Sebastián") and not inside("Centro, Irun", "San Sebastián")
    assert inside("Salburua, Vitoria - Gasteiz", "Vitoria") and inside("Abando, Bilbao", "Bilbao") and not inside("Centro, Barakaldo", "Bilbao")
    pisos = "300.000 €\nPiso en Calle X\n{}\n3 habs.\n1 baño\n100 m²\nTexto\n"
    url = "https://www.pisos.com/venta/pisos-bilbao/"
    assert spain(url, pisos.format("Abando (Distrito Abando. Bilbao)"), city="Bilbao")[0][3:] == (True, "Piso en Abando, Bilbao")
    assert not spain(url, pisos.format("Cruces (Distrito Cruces. Barakaldo)"), city="Bilbao")[0][3]
    lists = "https://www.yaencontre.com/venta/pisos/vitoria-gasteiz/distrito-centro"
    assert spain(lists, "134.500€\n4 habs.2 baños178 m²\nX.\n", city="Vitoria")[0][3:] == (True, "Piso en Centro, Vitoria")


def test_places_wait_for_their_start(monkeypatch):
    monkeypatch.setattr(scan, "active", lambda: ([sources.SPANISH], []))
    january, february = 1799700000, 1801440000  # 11 January and 1 February 2027
    assert ("ES", "Vitoria") not in scan.due({}, 999, january) and ("ES", "Vitoria") in scan.due({}, 999, february)


def test_renovation_is_a_reason_for_a_low_price():
    from inmoscan.parse import risks
    for text in ("Reihenmittelhaus-sanierungsbedürftig - in Suhl", "Haus mit Sanierungsbedarf", "unsaniertes Haus", "Modernisierungsbedürftig", "Piso que necesita reforma", "Casa a reformar"):
        assert "renovation" in risks(text), text
    for text in ("frisch saniert", "voll renoviertes Haus", "Piso con reforma integral reciente"):
        assert "renovation" not in risks(text), text
    rows = rate([listing(f"a{i}", 200000 + i * 1000) for i in range(6)] + [listing("old", 90000, snippet="sanierungsbedürftig", risks=["renovation"])])
    assert rows[-1]["rating"] == "reason" and rows[0]["comparables"] == 6


def test_surroundings_of_hamburg_and_hannover():
    assert german.in_city("22844", "Hamburg (Umland)") and not german.in_city("22844", "Hamburg") and german.in_city("22765", "Hamburg")
    assert german.in_city("30880", "Hannover (Umland)") and german.in_city("30449", "Hannover")
    ad = "Haus bei Hamburg\n\n250.000 €\n\n{} Musterort\n\nWohnfläche\n\n100 m²\n\nZimmer\n\n4\n"
    def inside(code, city):
        x, = german.offers({"url": "https://www.kleinanzeigen.de/s-anzeige/haus/1-208-1", "title": "Haus bei Hamburg", "raw_content": ad.format(code)}, city, "house")
        return x["in_city"]
    assert inside("25421", "Hamburg (Umland)") and not inside("25421", "Hamburg") and not inside("20095", "Hamburg (Umland)")


def test_every_german_state_capital_and_its_surroundings():
    for city in ("Berlin Bremen Dresden Düsseldorf Erfurt Hamburg Hannover Kiel Magdeburg Mainz München Potsdam Saarbrücken Schwerin Stuttgart Wiesbaden").split():
        for name in (city, f"{city} (Umland)"):
            assert name in CITIES["DE"] and german.POSTCODES[name] and REGION[f"DE/{name}"]
        assert f"{city} (Umland)" in german.TOWNS
    assert set(german.POSTCODES) == set(CITIES["DE"])
    spans = sorted((lo, hi, city) for city, codes in german.POSTCODES.items() for lo, hi in codes)
    assert all(a[1] < b[0] for a, b in zip(spans, spans[1:]))  # no postcode belongs to two places


def test_low_income_districts_are_on_the_public_page(tmp_path):
    html = create_app(tmp_path / "a.db").export(for_public=True)
    assert '"low_income":{"ES/Sevilla":["poligono sur"' in html and 'name="nopoor" checked' in html
    assert all(p.split("/")[1] in CITIES["ES"] and all(n == parse.plain(n) for n in names) for p, names in spanish.LOW_INCOME.items())


def test_tavily_usage(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "x")
    class Answer:
        status_code = 200
        def json(self):
            return {"account": {"plan_usage": 950, "plan_limit": 1000}}
    monkeypatch.setattr(sources.requests, "get", lambda *a, **k: Answer())
    assert sources.tavily_usage() == (950, 1000)
    Answer.status_code = 500
    assert sources.tavily_usage() is None


def test_kleinanzeigen_card_whose_link_has_no_text():
    raw = "[](/s-anzeige/wohnung/3527840059-196-26492)\n\n30449 Hannover\n\nHelle Wohnung\n\n58 m² · 2 Zi.\n\n99.000 € VB\n"
    x, = german.offers(markdown("https://www.kleinanzeigen.de/s-wohnung-kaufen/hannover/c196l3155", raw), "Hannover")
    assert (x["price"], x["area"], x["in_city"]) == (99000, 58, True)


def test_rents_belong_to_known_places_and_are_plausible(tmp_path):
    for key, r in RENTS.items():
        country, city = key.split("/")[:2]
        assert city in CITIES[country], key
        assert 3 < r["m2"] < 30 and r["of"] and r["url"].startswith("https://"), key
    assert '"CO/Medellín/el poblado"' in create_app(tmp_path / "a.db").export(for_public=True)
