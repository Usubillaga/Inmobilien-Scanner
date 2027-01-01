"""Invented listings, only for trying the page. Nothing here is a real offer."""
import random

from .data import CITIES
from .scan import normalise

LEVEL = {"DE": 3000, "ES": 1900, "AR": 1700, "PY": 1000, "UY": 2100, "PA": 1700, "CO": 1100}
EXTRA = ["", "", "", "", "", "sanierungsbedürftig", "nuda propiedad", "subasta", "en pozo"]


def fill(db):
    rnd = random.Random(7)
    rows = []
    for country, cities in CITIES.items():
        for city in cities[:2]:
            for kind in ("apartment", "house"):
                for i in range(7):
                    size = rnd.randint(45, 110) * (2 if kind == "house" else 1)
                    eur = round(size * LEVEL[country] * rnd.choice([.4, .7, .9, 1, 1, 1.1, 1.3]), -2)
                    rows.append(normalise(
                        {"url": f"https://example.com/demo/{country}/{city}/{kind}/{i}",
                         "title": f"[DEMO] {kind.title()} in {city}, {size} m²", "snippet": rnd.choice(EXTRA),
                         "price": eur, "currency": "EUR", "area": size, "rooms": rnd.randint(1, 5)},
                        country, city, kind, "Demo", {"EUR": 1.0}))
    db.save(rows)
