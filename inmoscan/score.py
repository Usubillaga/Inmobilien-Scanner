"""Rate each asking price against the median price per m2 of comparable listings."""
import re
from collections import defaultdict
from statistics import median

from . import islands
from .parse import plain
from .colombian import is_city
from .spanish import PORTALS

MIN_COMPARABLES = 5
MIN_IN_ZONE = 8  # with this many, compare within the postcode or district instead of the city
GOOD = 0.20        # at least 20% below the median
# These explain a low price: such an offer is no bargain and no yardstick for others.
REASONS = {"bare_ownership", "occupied", "leasehold", "possession_only", "auction", "share"}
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
    return None


def same(zone):
    """One key for "Oliveros-Altamira" and "Oliveros Altamira"."""
    return zone and " ".join(re.findall(r"\w+", plain(zone)))


def rate(listings):
    listings = unique(listings)
    groups = defaultdict(dict)
    for x in listings:
        x["eur_m2"] = None
        if x["price_eur"] and x["area"] and not x["overview"]:
            x["eur_m2"] = x["price_eur"] / x["area"]
        if x["eur_m2"] and x["in_city"] and not REASONS & set(x["risks"]):
            # The same flat on three portals must count once.
            for zone in {None, same(zone_of(x))}:
                groups[x["country"], x["city"], x["type"], zone][round(x["price_eur"], -2), round(x["area"])] = x["eur_m2"]
    for x in listings:
        x["zone"] = zone_of(x)
        comps = groups.get((x["country"], x["city"], x["type"], same(x["zone"])), {})
        if x["zone"] is None or len(comps) < MIN_IN_ZONE:
            x["zone"] = None
            comps = groups.get((x["country"], x["city"], x["type"], None), {})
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
