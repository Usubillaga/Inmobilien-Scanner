"""Average monthly rent per m2, to estimate what an offer could earn when let by the month.

Asking rents for long lets without bills, read in search results on REVIEWED. Where sources
disagreed, the lower figure is used. Places without a usable figure are left out: no estimate
is better than an invented one. Update by hand; a year is a sensible interval.
"""
REVIEWED = "2027-01-02"

# Units per euro on REVIEWED. ARS through the dollar, at the rate of the Roomix index.
_FX = {"EUR": 1, "USD": 1.054, "COP": 3684, "ARS": 1559 * 1.054}

_OM = "https://www.ohne-makler.net/mietspiegel/"
_IP = "https://www.immoportal.com/mietspiegel/"
_IS24 = "https://www.immobilienscout24.de/unternehmen/news-medien/news/default-title/die-stadt-zieht-mietnachfrage-in-metropolen-und-grossstaedten-steigt-deutlich-die-mieten-bleiben-stabil/"
_IDEALISTA = "https://www.idealista.com/sala-de-prensa/informes-precio-vivienda/alquiler/report/"
_OCTOBER = "https://www.idealista.com/news/inmobiliario/vivienda/2026/11/03/921672-el-precio-del-alquiler-en-espana-sube-un-5-6-anual-en-octubre"
_APRIL = "https://www.idealista.com/news/inmobiliario/vivienda/2026/05/04/895592-el-precio-del-alquiler-sube-un-5-2-interanual-en-abril-el-repunte-mas-moderado"
_BALEARES = "https://www.idealista.com/sala-de-prensa/informes-precio-vivienda/alquiler/baleares/report/"
_APTO = "https://www.aptologia.com/arriendo/"
_ZP = "https://www.zonaprop.com.ar/blog/wp-content/uploads/2026/"

# country/city or country/city/district: (rent per m2, currency, what the figure describes, source)
_RENTS = {
    "DE/Leipzig": (9.08, "EUR", "Leipzig", _IS24),
    "DE/Berlin": (13.23, "EUR", "Berlin", _IS24),
    "DE/Hamburg": (13.41, "EUR", "Hamburg", _IS24),
    "DE/Hannover": (11.15, "EUR", "Hannover", "https://www.immowelt.de/ratgeber/news/mieten-steigen-schneller-als-die-inflation-bis-zu-200-euro-mehr-im-monat"),
    "DE/Hamburg (Umland)": (13.33, "EUR", "Pinneberg", _IP + "pinneberg"),
    "DE/Hannover (Umland)": (10.06, "EUR", "Garbsen", "https://www.wohnungsboerse.net/mietspiegel-Garbsen/4570"),
    "DE/Chemnitz": (5.99, "EUR", "Chemnitz", _IP + "chemnitz"),
    "DE/Magdeburg": (8.11, "EUR", "Magdeburg", "https://www.immowelt.de/ratgeber/news/1000-euro-miete-in-sachsen-anhalt"),
    "DE/Halle (Saale)": (8.29, "EUR", "Halle (Saale)", "https://www.miet-check.de/mietspiegel/halle/"),
    "DE/Gelsenkirchen": (7.28, "EUR", "Gelsenkirchen", _IP + "gelsenkirchen"),
    "DE/Erfurt": (10.04, "EUR", "Erfurt", _OM + "thuringen/erfurt/"),
    "DE/Jena": (10.24, "EUR", "Jena", "https://www.immowelt.de/ratgeber/news/1000-euro-miete-in-thueringen"),
    "DE/Weimar": (10.24, "EUR", "Weimar", _OM + "thuringen/weimar/"),
    "DE/Gera": (6.18, "EUR", "Gera", _IP + "gera"),
    "DE/Suhl": (7.13, "EUR", "Suhl", _OM + "thuringen/suhl/"),
    "DE/Altenburg": (5.87, "EUR", "Altenburg", _OM + "thuringen/altenburg/"),
    "DE/Ilmenau": (8.15, "EUR", "Ilm-Kreis", _OM + "thuringen/kreis-ilm-kreis/"),
    "DE/Arnstadt": (8.45, "EUR", "Arnstadt", _OM + "thuringen/arnstadt/"),
    "DE/Rügen": (8.12, "EUR", "Bergen auf Rügen", _OM + "mecklenburg-vorpommern/bergen-rugen/"),
    "DE/Usedom": (10.28, "EUR", "Usedom", _OM + "mecklenburg-vorpommern/usedom/"),
    "DE/Fehmarn": (12.77, "EUR", "Fehmarn", "https://www.miet-check.de/mietspiegel/fehmarn/"),
    "DE/Föhr": (14.55, "EUR", "Wyk auf Föhr", _OM + "schleswig-holstein/wyk-fohr/"),
    "DE/Sylt": (19.80, "EUR", "List auf Sylt", "https://www.miet-check.de/mietspiegel/list_sylt/"),
    "DE/Norderney": (8.41, "EUR", "Norderney", "https://www.miete-aktuell.de/mietspiegel/Norderney/Norderney/"),
    "ES/Madrid": (23.4, "EUR", "Madrid", _OCTOBER),
    "ES/Valencia": (16.5, "EUR", "Valencia", _OCTOBER),
    "ES/Murcia": (9.9, "EUR", "Murcia", _IDEALISTA),
    "ES/Alicante": (12.6, "EUR", "Alicante", _IDEALISTA),
    "ES/Almería": (9.3, "EUR", "Almería", _IDEALISTA),
    "ES/Bilbao": (15.4, "EUR", "Bilbao", _IDEALISTA),
    "ES/San Sebastián": (18.6, "EUR", "San Sebastián", _OCTOBER),
    "ES/Vitoria": (12.6, "EUR", "Vitoria", _IDEALISTA),
    "ES/Mallorca": (19.6, "EUR", "Palma", _BALEARES),
    "ES/Ibiza": (25, "EUR", "Sant Antoni de Portmany", _BALEARES),
    "ES/Menorca": (15.5, "EUR", "Ciutadella", "https://www.indomio.es/mercado-inmobiliario/illes-balears/"),
    "ES/Tenerife": (15.4, "EUR", "Santa Cruz de Tenerife (provincia)", _APRIL),
    "ES/Gran Canaria": (15.9, "EUR", "Las Palmas (provincia)", _APRIL),
    "ES/Lanzarote": (15.9, "EUR", "Las Palmas (provincia)", _APRIL),
    "ES/Fuerteventura": (15.9, "EUR", "Las Palmas (provincia)", _APRIL),
    "CO/Bogotá": (47821, "COP", "Bogotá", "https://www.ciencuadras.com/blog/evolucion-del-mercado-de-vivienda/novedades-mercado-inmobiliario-bogota-2026"),
    "CO/Medellín": (41176, "COP", "Colombia", "https://www.portafolio.co/mis-finanzas/vivienda/arriendos-subieron-6-9-por-metro-cuadrado-en-el-2026-paso-de-38-506-a-41-176-entre-enero-y-noviembre-508258"),
    "CO/Medellín/el poblado": (53812, "COP", "El Poblado", "https://www.elcolombiano.com/negocios/arriendo-el-poblado-medellin-aumento-precios-2026-BA43349697"),
    "CO/Cali": (27300, "COP", "Cali", _APTO + "cali"),
    "CO/Barranquilla": (35000, "COP", "Barranquilla", _APTO + "barranquilla"),
    "CO/Cartagena": (42400, "COP", "Cartagena", _APTO + "cartagena"),
    "CO/Santa Marta": (41000, "COP", "Santa Marta", _APTO + "santa-marta"),
    "CO/Bucaramanga": (28000, "COP", "Bucaramanga", _APTO + "bucaramanga"),
    "CO/Pereira": (34000, "COP", "Pereira", _APTO + "pereira"),
    "CO/Cúcuta": (19684, "COP", "Cúcuta", "https://www.properati.com.co/s/cucuta/apartamento/arriendo"),
    "CO/Ibagué": (21300, "COP", "Ibagué", _APTO + "ibague"),
    "CO/Armenia": (28000, "COP", "Armenia", "https://inmopanoramica.com/mercado-inmobiliario-armenia"),
    # Zonaprop states the rent of a flat of 50 or 70 m2.
    "AR/Buenos Aires": (873668 / 50, "ARS", "Buenos Aires", "https://www.lanacion.com.ar/propiedades/casas-y-departamentos/murio-la-ley-de-alquileres-los-contratos-aumentan-por-debajo-de-la-inflacion-nid05082026/"),
    "AR/Córdoba": (840488 / 70, "ARS", "Córdoba", _ZP + "12/INDEX_CBA_REPORTE_2026-11.pdf"),
    "AR/Rosario": (565028 / 50, "ARS", "Rosario", _ZP + "06/INDEX_RSA_REPORTE_2026-05.pdf"),
    "AR/Mendoza": (9610, "ARS", "Mendoza", _ZP + "12/INDEX_MZA_REPORTE_2026-11.pdf"),
    "PY/Asunción": (6, "USD", "Asunción", "https://www.lanacion.com.py/negocios/2026/04/13/alquileres-en-asuncion-precios-demanda-y-nuevas-reglas-del-mercado-en-barrios-exclusivos/"),
    "PA/Ciudad de Panamá": (12.57, "USD", "Ciudad de Panamá", "https://thelatinvestor.com/blogs/news/panama-city-rents"),
}
RENTS = {place: {"m2": round(rent / _FX[currency], 2), "of": of, "url": url} for place, (rent, currency, of, url) in _RENTS.items()}
