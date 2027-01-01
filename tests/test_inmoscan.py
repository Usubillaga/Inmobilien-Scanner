import json

import pytest

from inmoscan import parse, scan, sources
from inmoscan.app import create_app
from inmoscan.data import CITIES, GUIDES
from inmoscan.db import DB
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


def listing(i, price, area=50, **k):
    return {"url": f"https://x.test/{i}", "title": "Piso", "country": "ES", "city": "Murcia", "type": "apartment",
            "price": price, "currency": "EUR", "price_eur": price, "area": area, "overview": 0, "risks": [], **k}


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
