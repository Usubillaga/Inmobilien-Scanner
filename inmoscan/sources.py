"""Where listings come from. Each source yields raw dicts and never stores anything."""
import ipaddress
import json
import os
import re
import time
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup
from protego import Protego

from . import argentine, colombian, german, islands, links, spanish

UA = "InmobilienScanner/1.0 (personal property search bot)"
MAX_BYTES = 3_000_000

TERMS = {
    "DE": {"apartment": "Eigentumswohnung kaufen {city} Kaufpreis € m² Zimmer", "house": "Haus kaufen {city} Kaufpreis € m² Einfamilienhaus"},
    "ES": {"apartment": "piso en venta {city} precio € m² habitaciones", "house": "casa en venta {city} precio € m² habitaciones"},
    "AR": {"apartment": "departamento en venta {city} Argentina USD m² ambientes", "house": "casa en venta {city} Argentina USD m² dormitorios"},
    "PY": {"apartment": "departamento en venta {city} Paraguay USD Gs m² dormitorios", "house": "casa en venta {city} Paraguay USD Gs m² dormitorios"},
    "UY": {"apartment": "apartamento en venta {city} Uruguay USD m² dormitorios", "house": "casa en venta {city} Uruguay USD m² dormitorios"},
    "PA": {"apartment": "apartamento en venta {city} Panamá $ m² recámaras", "house": "casa en venta {city} Panamá $ m² recámaras"},
    "CO": {"apartment": "apartamento en venta {city} Colombia $ m² habitaciones", "house": "casa en venta {city} Colombia $ m² habitaciones"},
}


class SourceError(Exception):
    pass


# These portals live at www; the index often has them without it.
_WWW = {"fincaraiz.com.co", "ciencuadras.com", "properati.com.co", "yaencontre.com", "pisos.com", "idealista.com", "kleinanzeigen.de", "immowelt.de"}
# Pages that need a login or sell nights, not homes.
_NO_ADS = re.compile(r"(?:^|\.)(?:(?:facebook|instagram|tiktok|youtube|pinterest|booking|cozycozy|pricetravel|vrbo|expedia|hotels|co-hotel)\.(?:com|net)|(?:airbnb|tripadvisor|trivago)\.[a-z.]+)$")


def usable(url):
    """Whether the link leads to a page that anyone can open and that may offer homes."""
    return not _NO_ADS.search(urlsplit(url).hostname or "")


def clean_url(url):
    """Canonical http(s) URL without tracking parameters, or None."""
    p = urlsplit(url or "")
    if p.scheme not in ("http", "https") or not p.hostname:
        return None
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.lower().startswith(("utm_", "gclid", "fbclid"))]
    host = p.netloc.lower()
    if host in _WWW:
        host = f"www.{host}"
    return urlunsplit((p.scheme, host, p.path, urlencode(q), ""))


def _json(resp, name):
    if resp.status_code != 200:
        raise SourceError(f"{name} answered HTTP {resp.status_code}")
    return resp.json()


class Brave:
    """Searches the open web through Brave's independent index."""
    name = "Brave web search"
    env = ("BRAVE_API_KEY",)
    countries = set(TERMS)
    # Brave has no regional index for PY, UY, PA and CO.
    regional = {"DE", "ES", "AR"}

    def search(self, country, city, kind, max_eur):
        r = requests.get("https://api.search.brave.com/res/v1/web/search", timeout=20,
                         headers={"X-Subscription-Token": os.environ["BRAVE_API_KEY"], "Accept": "application/json"},
                         params={"q": TERMS[country][kind].format(city=city), "count": 20,
                                 "country": country if country in self.regional else "ALL",
                                 "search_lang": "de" if country == "DE" else "es",
                                 "freshness": "pm", "extra_snippets": "true"})
        time.sleep(1.1)
        for x in _json(r, self.name).get("web", {}).get("results", []):
            text = " ".join([x.get("description") or "", *(x.get("extra_snippets") or [])])
            yield {"url": x.get("url"), "title": strip(x.get("title")), "snippet": strip(text)}


class Tavily:
    """Searches the open web; has a free monthly quota without a card."""
    name = "Tavily web search"
    env = ("TAVILY_API_KEY",)
    countries = set(TERMS) - {"DE", "ES", "CO", "AR"}  # there it finds almost only result lists; see Portals
    credits = 1
    names = {"DE": "germany", "ES": "spain", "AR": "argentina", "PY": "paraguay",
             "UY": "uruguay", "PA": "panama", "CO": "colombia"}

    def search(self, country, city, kind, max_eur):
        r = requests.post("https://api.tavily.com/search", timeout=30,
                          headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
                          json={"query": TERMS[country][kind].format(city=city), "search_depth": "basic",
                                "topic": "general", "max_results": 20, "country": self.names[country]})
        time.sleep(0.7)
        for x in _json(r, self.name).get("results", []):
            yield {"url": x.get("url"), "title": strip(x.get("title")), "snippet": strip(x.get("content"))}


# Rentals and garden plots turn up among the homes.
_NOT_FOR_SALE = re.compile(r"/alquiler/|/s-grundstuecke-garten/")


class Portals:
    """Single portals through Tavily's index, not by reading the portals."""
    env = ("TAVILY_API_KEY",)
    # As Markdown a page keeps its links, so an offer from a list gets its own address.
    # Immowelt's lists have none, and Idealista's pages are single offers already.
    text_only = {"immowelt.de", "idealista.com"}

    def __init__(self, name, country, index, portals, query, offers, suffix=""):
        self.pages, self.empty = Counter(), []
        self.name, self.countries = f"{name} via Tavily", {country}
        self.index, self.portals, self.query, self.offers, self.suffix = index, portals, query, offers, suffix
        self.credits = len(portals)

    def full(self, city):
        """The place as it is searched for."""
        if city in german.TOWNS:
            return german.TOWNS[city]
        if city in spanish.FULL:
            return spanish.FULL[city]
        if city in argentine.FULL:
            return argentine.FULL[city]
        if city in colombian.DEPARTMENT:
            return f"{city}, {colombian.DEPARTMENT[city]}"
        return city if city in islands.ALL else city + self.suffix

    def search(self, country, city, kind, max_eur):
        seen = set()
        for portal in self.portals:
            r = requests.post("https://api.tavily.com/search", timeout=60,
                              headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
                              json={"query": self.query[kind].format(self.full(city)), "search_depth": "basic", "max_results": 20,
                                    "country": self.index, "include_domains": portal.split(), "include_raw_content": "text" if portal in self.text_only else "markdown"})
            time.sleep(0.7)
            found = []
            for page in _json(r, self.name).get("results", []):
                if not _NOT_FOR_SALE.search(page.get("url") or ""):
                    if portal not in self.text_only:
                        text, ads = links.split(page.get("raw_content") or "", page.get("url") or "")
                        page |= {"raw_content": text, "ads": ads}
                    read = list(self.offers(page, city, kind))
                    found += read
                    site = (urlsplit(page.get("url") or "").hostname or "").removeprefix("www.")
                    self.pages[site, "with offers" if read else "without offers" if page.get("raw_content") else "without text"] += 1
                    if not read:
                        self.empty.append(page.get("url"))
            for x in sorted(found, key=lambda x: bool(x["entry"])):  # pages of their own first
                if (city in islands.ALL or country in ("CO", "AR")) and not x["in_city"]:
                    continue  # small places fill up with offers from elsewhere
                if (x["price"], x["area"]) not in seen:
                    seen.add((x["price"], x["area"]))
                    yield x


GERMAN = Portals("Immowelt and Kleinanzeigen", "DE", "germany", ("immowelt.de", "kleinanzeigen.de"),
                 {"apartment": "Eigentumswohnung kaufen {}", "house": "Haus kaufen {}"}, german.offers)
SPANISH = Portals("yaencontre, Idealista and pisos.com", "ES", "spain", spanish.PORTALS,
                  {"apartment": "piso en venta en {}", "house": "casa o chalet en venta en {}"}, spanish.offers, " capital")


# One search for all three: each of Colombia's 32 capitals costs two credits.
COLOMBIAN = Portals("Fincaraíz, Ciencuadras and Properati", "CO", "colombia", (" ".join(colombian.PORTALS),),
                    {"apartment": "apartamentos en venta en {} estrato 4 5 6", "house": "casas en venta en {} estrato 4 5 6"}, colombian.offers)


# Four credits per city: Mudafy hardly shows up in a search together with the other two. The city's full name keeps out the province of the same name.
ARGENTINE = Portals("Zonaprop, Argenprop and Mudafy", "AR", "argentina", (" ".join(argentine.PORTALS[:2]), argentine.PORTALS[2]),
                    {"apartment": "departamentos en venta en {}", "house": "casas en venta en {}"}, argentine.offers)


class Idealista:
    """Official API; access is granted by Idealista on request."""
    name = "Idealista API"
    env = ("IDEALISTA_KEY", "IDEALISTA_SECRET")
    countries = {"ES"}
    centers = {"Madrid": "40.4168,-3.7038", "Valencia": "39.4699,-0.3763", "Alicante": "38.3452,-0.4810",
               "Murcia": "37.9922,-1.1307", "Almería": "36.8340,-2.4637", "Sevilla": "37.3891,-5.9845", "Zaragoza": "41.6488,-0.8891", "Málaga": "36.7213,-4.4214", "Santander": "43.4623,-3.8100", "Bilbao": "43.2630,-2.9350", "San Sebastián": "43.3183,-1.9812", "Vitoria": "42.8467,-2.6716"}
    _token = None

    def search(self, country, city, kind, max_eur):
        if city not in self.centers:
            return
        if not self._token:
            r = requests.post("https://api.idealista.com/oauth/token", timeout=20,
                              auth=(os.environ["IDEALISTA_KEY"], os.environ["IDEALISTA_SECRET"]),
                              data={"grant_type": "client_credentials", "scope": "read"})
            self._token = _json(r, self.name)["access_token"]
        r = requests.post("https://api.idealista.com/3.5/es/search", timeout=20,
                          headers={"Authorization": f"Bearer {self._token}"},
                          data={"center": self.centers[city], "distance": 15000, "operation": "sale",
                                "propertyType": "homes", "maxItems": 50, "maxPrice": int(max_eur),
                                "order": "publicationDate", "sort": "desc",
                                **({"chalet": "true"} if kind == "house" else {"flat": "true"})})
        time.sleep(1.1)
        for x in _json(r, self.name).get("elementList", []):
            yield {"url": x.get("url"), "title": f"{x.get('propertyType', kind)} {x.get('address', city)}",
                   "snippet": x.get("description") or "", "price": x.get("price"), "currency": "EUR",
                   "area": x.get("size"), "rooms": x.get("rooms")}


class MercadoLibre:
    """Official API; the token must be allowed to use the search resource."""
    name = "Mercado Libre API"
    env = ("MELI_ACCESS_TOKEN",)
    sites = {"AR": "MLA", "UY": "MLU", "CO": "MCO"}
    countries = set(sites)

    def search(self, country, city, kind, max_eur):
        site = self.sites[country]
        word = "casa" if kind == "house" else "departamento" if country == "AR" else "apartamento"
        r = requests.get(f"https://api.mercadolibre.com/sites/{site}/search", timeout=20,
                         headers={"Authorization": f"Bearer {os.environ['MELI_ACCESS_TOKEN']}"},
                         params={"category": f"{site}1459", "q": f"{word} venta {city}", "limit": 50})
        time.sleep(0.5)
        for x in _json(r, self.name).get("results", []):
            at = {a.get("id"): a.get("value_name") or "" for a in x.get("attributes", [])}
            if "alquiler" in at.get("OPERATION", "").lower() or "arriendo" in at.get("OPERATION", "").lower():
                continue
            yield {"url": x.get("permalink"), "title": x.get("title") or "",
                   "snippet": " ".join(filter(None, (at.get("COVERED_AREA") or at.get("TOTAL_AREA"),
                                                     at.get("BEDROOMS") and at["BEDROOMS"] + " dormitorios"))),
                   "price": x.get("price"), "currency": x.get("currency_id")}


class Watch:
    """Reads result pages you list in watch.json, if the site's robots.txt allows it."""
    name = "Watched pages"
    env = ()

    def __init__(self, path="watch.json"):
        p = Path(path)
        self.pages = json.loads(p.read_text("utf-8")) if p.exists() else []
        self.countries = {x["country"] for x in self.pages}
        self._robots = {}

    def search(self, country, city, kind, max_eur):
        for p in self.pages:
            if (p["country"], p["city"], p["type"]) == (country, city, kind):
                html, base = self.fetch(p["url"])
                yield from from_jsonld(html, base)

    def allowed(self, url):
        p = urlsplit(url)
        root = f"{p.scheme}://{p.netloc}"
        if root not in self._robots:
            try:
                r = requests.get(root + "/robots.txt", headers={"User-Agent": UA}, timeout=15)
            except requests.RequestException as e:
                raise SourceError(f"{p.hostname}: robots.txt unreachable, page skipped") from e
            if r.status_code == 200:
                rules = r.text
            elif 400 <= r.status_code < 500 and r.status_code not in (401, 403, 429):
                rules = ""
            else:
                rules = "User-agent: *\nDisallow: /"
            self._robots[root] = Protego.parse(rules)
        rp = self._robots[root]
        time.sleep(min(float(rp.crawl_delay(UA) or 2), 30))
        return rp.can_fetch(url, UA)

    def fetch(self, url):
        for _ in range(4):
            host = urlsplit(url).hostname or ""
            if not clean_url(url) or host == "localhost" or _is_ip(host):
                raise SourceError("Watched page is not a public web address")
            if not self.allowed(url):
                raise SourceError(f"{host}: robots.txt does not allow this page")
            r = requests.get(url, headers={"User-Agent": UA}, timeout=20, allow_redirects=False, stream=True)
            if r.is_redirect:
                url = urljoin(url, r.headers["Location"])
                continue
            if r.status_code != 200:
                raise SourceError(f"{host} answered HTTP {r.status_code}")
            body = b""
            for chunk in r.iter_content(65536):
                body += chunk
                if len(body) > MAX_BYTES:
                    break
            return body, url
        raise SourceError("Too many redirects")


def _is_ip(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _positive(value):
    try:
        return float(value) if float(value) > 0 else None
    except (TypeError, ValueError):
        return None


def strip(html):
    html = html or ""
    return BeautifulSoup(html, "html.parser").get_text(" ", strip=True) if "<" in html or "&" in html else html.strip()


def from_jsonld(html, base):
    """Listings that a page publishes as schema.org data."""
    for tag in BeautifulSoup(html, "html.parser").find_all("script", type="application/ld+json"):
        try:
            stack = [json.loads(tag.string or "")]
        except ValueError:
            continue
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack.extend(x)
            if not isinstance(x, dict):
                continue
            offer = x.get("offers")
            offer = offer[0] if isinstance(offer, list) and offer else offer
            if isinstance(offer, dict) and offer.get("price") and x.get("name"):
                url = x.get("url") or offer.get("url")
                # Size and rooms sit on the listing or on the home it describes.
                home = x.get("mainEntity") if isinstance(x.get("mainEntity"), dict) else {}
                size = x.get("floorSize") or home.get("floorSize")
                place = home.get("address") if isinstance(home.get("address"), dict) else {}
                try:
                    amount = float(offer["price"])
                except (TypeError, ValueError):
                    amount = None
                if isinstance(url, str):
                    yield {"url": urljoin(base, url), "title": strip(str(x["name"])),
                           "snippet": strip(str(x.get("description") or place.get("addressLocality") or "")), "price": amount,
                           "currency": offer.get("priceCurrency"),
                           "area": _positive(size.get("value")) if isinstance(size, dict) else None,
                           "rooms": _positive(x.get("numberOfBedrooms") or home.get("numberOfBedrooms"))}
            else:
                stack.extend(v for v in x.values() if isinstance(v, (dict, list)))


def tavily_usage():
    """(used, limit) of this month's credits, or None. The question itself is free."""
    try:
        r = requests.get("https://api.tavily.com/usage", timeout=20, headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"})
        account = _json(r, "Tavily")["account"]
        return int(account["plan_usage"]), int(account["plan_limit"])
    except (KeyError, TypeError, ValueError, SourceError, requests.RequestException):
        return None


def active():
    """(usable sources, sources that lack a key)"""
    every = [Tavily(), GERMAN, SPANISH, COLOMBIAN, ARGENTINE, Brave(), Idealista(), MercadoLibre(), Watch()]
    ready = [s for s in every if all(os.environ.get(k) for k in s.env) and s.countries]
    return ready, [s for s in every if s.env and s not in ready]
