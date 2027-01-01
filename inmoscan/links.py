"""The address of each single offer in a result list that came as Markdown."""
import re
from urllib.parse import urljoin

# What an offer's own address looks like on each portal.
AD = re.compile(
    r"immowelt\.de/expose/[\w-]+|kleinanzeigen\.de/s-anzeige/[^/]+/\d+|yaencontre\.com/(?:venta|venda)/[\w-]+/inmueble-[\w-]+"
    r"|pisos\.com/comprar/[\w.-]+-\d+_\d+|idealista\.com/(?:\w\w/)?inmueble/\d+|fincaraiz\.com\.co/[\w-]+-en-venta[\w-]*/\d+"
    r"|ciencuadras\.com/inmueble/[\w-]+-\d+|properati\.com\.co/detalle/[\w-]+"
    r"|zonaprop\.com\.ar/propiedades/(?:clasificado/)?[\w-]+-\d+\.html|argenprop\.com/[\w-]+--\d+|mudafy\.com\.ar/[a-z]+/[\w-]+-\d{5,}")
_TOKEN = re.compile(r"!\[[^\]]*\]\([^)]*\)|(\[)|\]\(<?([^)\s>]*)>?(?:\s+\"[^\"]*\")?\)|\\([\\`*_{}\[\]()#+.!|-])")


def split(markdown, base):
    """The text without link targets, and (start, end, address) of every link to a single offer."""
    markdown = markdown.replace("\xa0", " ").replace("\u202f", " ")
    out, size, last, opened, links = [], 0, 0, [], []
    for m in _TOKEN.finditer(markdown):
        part = markdown[last:m.start()]
        out.append(part)
        size += len(part)
        last = m.end()
        if m[1]:
            opened.append(size)
        elif m[2] is not None:
            start = opened.pop() if opened else size
            url = urljoin(base, m[2])
            if AD.search(url):
                links.append((start, size, url.split("?")[0].split("#")[0]))
        elif m[3]:
            out.append(m[3])
            size += 1
    out.append(markdown[last:])
    return "".join(out), links


def of(page, start, end):
    """The address of the one offer that is linked within this part of the text, or None."""
    found = {u for a, b, u in page.get("ads", []) if a < end and b > start}
    return found.pop() if len(found) == 1 else None


def cards(page):
    """(address, longest link text, text up to the next offer) for every offer linked from a list."""
    text, seen = page["raw_content"], {}
    for a, b, u in page.get("ads", []):
        seen.setdefault(u, []).append((a, b))
    first = sorted((spans[0][0], u) for u, spans in seen.items())
    for (a, u), after in zip(first, first[1:] + [(len(text), None)]):
        name = max((text[x:y].strip() for x, y in seen[u]), key=len)
        yield u, name, text[a:min(after[0], a + 1500)]
