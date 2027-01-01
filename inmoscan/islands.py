"""The islands, and which municipality lies on which Spanish island (INE list)."""
import re

from .parse import plain

GERMAN = ["Rügen", "Usedom", "Sylt", "Fehmarn", "Föhr", "Amrum", "Pellworm", "Helgoland", "Hiddensee", "Poel",
          "Borkum", "Juist", "Norderney", "Baltrum", "Langeoog", "Spiekeroog", "Wangerooge"]
_TOWNS = {
    "Mallorca": """
        Alaró, Alcúdia, Algaida, Andratx, Ariany, Artà, Banyalbufar, Binissalem, Bunyola, Búger, Calvià,
        Campanet, Campos, Capdepera, Consell, Costitx, Deià, Escorca, Esporles, Estellencs, Felanitx,
        Fornalutx, Inca, Lloret de Vistalegre, Lloseta, Llubí, Llucmajor, Manacor, Mancor de la Vall, Maria de
        la Salut, Marratxí, Montuïri, Muro, Palma de Mallorca, Petra, Pollença, Porreres, Puigpunyent, Sa
        Pobla, Sant Joan, Sant Llorenç des Cardassar, Santa Eugènia, Santa Margalida, Santa Maria del Camí,
        Santanyí, Selva, Sencelles, Ses Salines, Sineu, Son Servera, Sóller, Valldemossa, Vilafranca de Bonany""",
    "Ibiza": """
        Ibiza, Sant Antoni de Portmany, Sant Joan de Labritja, Sant Josep de sa Talaia, Santa Eulària des Riu""",
    "Menorca": """
        Alaior, Ciutadella de Menorca, Es Castell, Es Mercadal, Es Migjorn Gran, Ferreries, Mahón, Sant Lluís""",
    "Formentera": """
        Formentera""",
    "Tenerife": """
        Adeje, Arafo, Arico, Arona, Buenavista del Norte, Candelaria, El Rosario, El Sauzal, El Tanque,
        Fasnia, Garachico, Granadilla de Abona, Guía de Isora, Güímar, Icod de los Vinos, La Guancha, La
        Matanza de Acentejo, La Orotava, La Victoria de Acentejo, Los Realejos, Los Silos, Puerto de la Cruz,
        San Cristóbal de La Laguna, San Juan de la Rambla, San Miguel de Abona, Santa Cruz de Tenerife, Santa
        Úrsula, Santiago del Teide, Tacoronte, Tegueste, Vilaflor de Chasna""",
    "Gran Canaria": """
        Agaete, Agüimes, Artenara, Arucas, Firgas, Gáldar, Ingenio, La Aldea de San Nicolás, Las Palmas de
        Gran Canaria, Mogán, Moya, San Bartolomé de Tirajana, Santa Brígida, Santa Lucía de Tirajana, Santa
        María de Guía de Gran Canaria, Tejeda, Telde, Teror, Valleseco, Valsequillo de Gran Canaria, Vega de
        San Mateo""",
    "Lanzarote": """
        Arrecife, Haría, San Bartolomé, Teguise, Tinajo, Tías, Yaiza""",
    "Fuerteventura": """
        Antigua, Betancuria, La Oliva, Puerto del Rosario, Pájara, Tuineje""",
    "La Palma": """
        Barlovento, Breña Alta, Breña Baja, El Paso, Fuencaliente de la Palma, Garafía, Los Llanos de Aridane,
        Puntagorda, Puntallana, San Andrés y Sauces, Santa Cruz de la Palma, Tazacorte, Tijarafe, Villa de
        Mazo""",
    "La Gomera": """
        Agulo, Alajeró, Hermigua, San Sebastián de la Gomera, Valle Gran Rey, Vallehermoso""",
    "El Hierro": """
        El Pinar de El Hierro, Frontera, Valverde""",
}
SPANISH = list(_TOWNS)
ALL = set(GERMAN) | set(SPANISH)

# Other names the portals use: Spanish or Catalan, short or long.
_ALSO = {
    "Ibiza": "Eivissa, Ibiza/Eivissa, Eivissa/Ibiza, Ibiza ciudad",
    "Santa Eulària des Riu": "Santa Eulalia del Río, Santa Eulalia",
    "Sant Antoni de Portmany": "San Antonio de Portmany, San Antonio Abad, Sant Antoni",
    "Sant Josep de sa Talaia": "San José de sa Talaia, San José, Sant Josep",
    "Sant Joan de Labritja": "San Juan de Labritja, San Juan Bautista",
    "Mahón": "Maó, Maó-Mahón, Mahón-Maó, Maó/Mahón, Mahón/Maó", "Ciutadella de Menorca": "Ciutadella, Ciudadela de Menorca, Ciudadela",
    "Sant Lluís": "San Luis", "Ferreries": "Ferrerias", "Alaior": "Alayor", "Es Castell": "Villacarlos", "Es Migjorn Gran": "Mitjorn Gran",
    "Palma de Mallorca": "Palma", "Santa Maria del Camí": "Santa María", "Sant Llorenç des Cardassar": "San Lorenzo de Cardessar, Sant Llorenç",
    "Sant Joan": "San Juan", "Maria de la Salut": "María de la Salud", "Santa Margalida": "Santa Margarita",
    "Santa Lucía de Tirajana": "Santa Lucía", "Santa María de Guía de Gran Canaria": "Santa María de Guía, Guía",
    "Valsequillo de Gran Canaria": "Valsequillo", "Vega de San Mateo": "San Mateo", "La Aldea de San Nicolás": "San Nicolás de Tolentino, Aldea de San Nicolás",
    "San Cristóbal de La Laguna": "La Laguna", "Vilaflor de Chasna": "Vilaflor", "Icod de los Vinos": "Icod",
    "Fuencaliente de la Palma": "Fuencaliente", "Villa de Mazo": "Mazo", "El Pinar de El Hierro": "El Pinar, Pinar de El Hierro",
}


def _words(name):
    return " ".join(re.findall(r"[a-zñ]+", plain(name)))


def _key(name):
    """One spelling for "Palmas de Gran Canaria(Las)", "Las Palmas de Gran Canaria" and "palmas-de-gran-canaria-las"."""
    words = _words(name).split()
    article = {"la", "las", "los", "el", "es", "sa", "ses"}
    if len(words) > 1 and words[0] in article:
        words = words[1:]
    elif len(words) > 1 and words[-1] in article:
        words = words[:-1]
    return " ".join(words)


TOWNS = {island: [" ".join(t.split()) for t in text.split(",")] for island, text in _TOWNS.items()}
_KEYS = {island: {_key(n): t for t in towns for n in [t, *_ALSO.get(t, "").split(", ")] if n}
         for island, towns in TOWNS.items()}
_ISLAND = {k: i for i in SPANISH for k in (_words(i), "isla " + _words(i), "isla de " + _words(i), " ".join(_words(i).split()[::-1]))}


def town(name, island):
    """The municipality of this island that a portal calls name, or None."""
    return _KEYS[island].get(_key(name))


def island(name):
    """The island that name means as a whole, as in "isla-gran-canaria"."""
    return _ISLAND.get(_words(name))


def find(parts, here):
    """(municipality or None, whether it is on the island) from "Los Cristianos, Arona, Tenerife, Santa Cruz de Tenerife"."""
    # The first name is a quarter, unless it is the only one.
    named = {island(p) for p in (parts[1:] or parts)} - {None}
    if named and here not in named:
        return None, False
    towns = [town(p, here) for p in parts if town(p, here)]
    last = _words(parts[-1])
    # The province and the island of Ibiza are called like one of their towns.
    if here == "Tenerife" and last == "santa cruz de tenerife" and len(towns) > 1:
        towns = towns[:-1]
    if len(set(towns)) > 1 and here == "Ibiza":
        towns = [t for t in towns if t != "Ibiza"]
    return (towns[-1], True) if towns else (None, here in named)
