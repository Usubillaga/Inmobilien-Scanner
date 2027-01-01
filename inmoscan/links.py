"""The address of each single offer in a result list that came as Markdown."""
import re
from urllib.parse import urljoin

# What an offer's own address looks like on each portal.
AD = re.compile(
    r"immowelt\.de/expose/[\w-]+|kleinanzeigen\.de/s-anzeige/[^/]+/\d+|yaencontre\.com/(?:venta|venda)/[\w-]+/inmueble-[\w-]+"
    r"|pisos\.com/comprar/[\w.-]+-\d+_\d+|idealista\.com/(?:\w\w/)?inmueble/\d+|fincaraiz\.com\.co/[\w-]+-en-venta[\w-]*/\d+"
    r"|ciencuadras\.com/inmueble/[\w-]+-\d+|properati\.com\.co/detalle/[\w-]+")
_TOKEN = re.compile(r"!\[[^\]]*\]\([^)]*\)|(\[)|\]\(<?([^)\s>]*)>?(?:\s+\"[^\"]*\")?\)|\\([\\`*_{}\[\]()#+.!|-])")


def split(markdown, base):
    """The text without link targets, and (start, end, address) of every link to a single offer."""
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
