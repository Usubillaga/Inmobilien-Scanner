"""Rate each asking price against the median price per m2 of comparable listings."""
import re
from collections import Counter, defaultdict
from statistics import median

from . import islands
from .parse import plain
from .colombian import AREAS, estrato, is_city
from .spanish import PORTALS

MIN_COMPARABLES = 5
MIN_IN_ZONE = 8  # with this many, compare within the postcode or district instead of the city
MIN_STATEMENTS, AGREE = 3, 0.75  # ads that must name a district's estrato, and the share that must agree
GOOD = 0.20        # at least 20% below the median
# These explain a low price: such an offer is no bargain and no yardstick for others.
REASONS = {"bare_ownership", "occupied", "leasehold", "possession_only", "auction", "share", "renovation"}
# A portal's list of only its cheapest offers: fine to show, but as a yardstick it would make a district look cheap.
CHEAP_LIST = re.compile(r"/(?:e-)?bara(?:to|t)s?(?:[/?#]|$)")
SUSPICIOUS = 0.50  # so far below that an error, a hidden defect or fraud is likelier


def unique(listings):
    """Drop an offer read from a result list if the same offer is already there."""
    seen, out = set(), []
    for x in sorted(listings, key=lambda x: "#offer-" in x["url"]):
        key = x["country"], x["city"], x["type"], x["price"], x["area"] and round(x["area"])  # portals round sizes differently
        if "#offer-" in x["url"] and key in seen:
            continue
        seen.add(key)
        out.append(x)
    return out


def zone_of(x):
    """Postcode in Germany; in Spain and Colombia the district, from "Piso en Patraix, Valencia", or the town on an island."""
    if x["country"] == "DE":
        m = re.search(r"\((\d{5})\)", x["title"])
        return m and m[1]
    if x["country"] == "ES" and any(p in x["url"] for p in PORTALS) and x["in_city"]:
        parts = re.split(r" en ", x["title"].split(" — ")[0], maxsplit=1)[-1].split(",")
        if x["city"] in islands.ALL:
            return parts[-1].strip() if parts[-1].strip() != x["city"] or x["city"] == "Ibiza" else None
        return parts[-2].strip() if len(parts) > 1 else None
    if x["country"] == "CO" and x["in_city"]:
        m = re.fullmatch(r"(?:Casa|Apartamento) en ([^,]+), ([^,]+)", x["title"])
        return m[1] if m and is_city(m[2], x["city"]) else None
    if x["country"] == "AR" and x["in_city"]:
        m = re.fullmatch(r"(?:Casa|Departamento) en ([^,]+), ([^,]+)", x["title"])
        return m[1] if m and m[2] == x["city"] else None
    return None


def level_of(x):
    """"estrato 4" if a Colombian ad states it. Prices follow this official rating of the area."""
    level = estrato(f"{x['title']}. {x.get('snippet') or ''}") if x["country"] == "CO" else None
    return level and f"estrato {level}"


def estratos(listings, known=None):
    """What the ads say about each Colombian district: {"Medellín/laureles": {"185000000-52": 5}}.

    known holds the statements of earlier scans, so that the small share of ads that name it adds up.
    """
    out = {k: dict(v) for k, v in (known or {}).items()}
    for x in listings:
        level, zone = level_of(x), same(zone_of(x))
        if level and zone and x["price"] and x["area"]:
            said = out.setdefault(f"{x['city']}/{zone}", {})
            key = f"{x['price']:.0f}-{x['area']:.0f}"
            said.pop(key, None)
            said[key] = int(level[-1])
            while len(said) > 40:
                del said[next(iter(said))]
    return out


def likely(said):
    """The estrato of a district if enough ads name it and nearly all agree; many districts mix several."""
    if len(said or {}) < MIN_STATEMENTS:
        return None
    level, n = Counter(said.values()).most_common(1)[0]
    return f"estrato {level}" if n / len(said) >= AGREE else None


def same(zone):
    """One key for "Oliveros-Altamira" and "Oliveros Altamira"."""
    return zone and " ".join(re.findall(r"\w+", plain(zone)))


def rate(listings, known=None):
    """Adds the rating. Colombian offers stay only if they are, as far as known, in estrato 4, 5 or 6."""
    listings = unique(listings)
    districts = estratos(listings, known)

    def level_near(x):
        """The stated estrato, or the one its district most likely has."""
        zone = x["country"] == "CO" and same(zone_of(x))
        return level_of(x) or (likely(districts.get(f"{x['city']}/{zone}")) if zone else None)

    def good_area(x):
        level = level_near(x)
        return int(level[-1]) >= 4 if level else x["in_city"] and same(zone_of(x)) in AREAS.get(x["city"], ())

    listings = [x for x in listings if x["country"] != "CO" or (not x["overview"] and good_area(x))]
    groups, cheap = defaultdict(dict), defaultdict(dict)
    for x in listings:
        x["eur_m2"] = None
        if x["price_eur"] and x["area"] and not x["overview"]:
            x["eur_m2"] = x["price_eur"] / x["area"]
        if x["eur_m2"] and x["in_city"] and not REASONS & set(x["risks"]):
            # The same flat on three portals must count once.
            for zone in {None, same(zone_of(x)), level_near(x)}:
                (cheap if CHEAP_LIST.search(x["url"]) else groups)[x["country"], x["city"], x["type"], zone][round(x["price_eur"], -2), round(x["area"])] = x["eur_m2"]
    for key, comps in cheap.items():  # better than nothing where a city has too few others
        if key[3] is None and len(groups.get(key, {})) < MIN_COMPARABLES:
            groups[key] = comps | groups.get(key, {})
    for x in listings:
        place = x["country"], x["city"], x["type"]
        level, x["zone"] = level_near(x), zone_of(x)
        x["estrato"] = level and int(level[-1])
        x["estrato_likely"] = bool(level) and not level_of(x)
        comps = groups.get((*place, level), {}) if level else {}
        if len(comps) >= MIN_COMPARABLES:
            x["zone"] = level
        else:
            comps = groups.get((*place, same(x["zone"])), {})
            if x["zone"] is None or len(comps) < MIN_IN_ZONE:
                x["zone"] = None
                comps = groups.get((*place, None), {})
        x["comparables"] = len(comps)
        x["discount"] = None
        if x["overview"]:
            x["rating"] = "overview"
        elif not x["in_city"]:
            x["rating"] = "elsewhere"
        elif x["eur_m2"] is None or len(comps) < MIN_COMPARABLES:
            x["rating"] = "unrated"
        else:
            x["discount"] = 1 - x["eur_m2"] / median(comps.values())
            x["rating"] = ("reason" if x["discount"] >= GOOD and REASONS & set(x["risks"])
                           else "suspicious" if x["discount"] >= SUSPICIOUS
                           else "good" if x["discount"] >= GOOD else "normal")
    return listings
