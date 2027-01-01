"""Rate each asking price against the median price per m2 of comparable listings."""
import re
from collections import defaultdict
from statistics import median

MIN_COMPARABLES = 5
MIN_IN_POSTCODE = 8  # with this many, compare within the postcode instead of the city
GOOD = 0.20        # at least 20% below the median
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


def postcode(x):
    m = re.search(r"\((\d{5})\)", x["title"]) if x["country"] == "DE" else None
    return m and m[1]


def rate(listings):
    listings = unique(listings)
    groups = defaultdict(dict)
    for x in listings:
        x["eur_m2"] = None
        if x["price_eur"] and x["area"] and not x["overview"]:
            x["eur_m2"] = x["price_eur"] / x["area"]
        if x["eur_m2"] and x["in_city"]:
            # The same flat on three portals must count once.
            for zone in {None, postcode(x)}:
                groups[x["country"], x["city"], x["type"], zone][round(x["price_eur"], -2), round(x["area"])] = x["eur_m2"]
    for x in listings:
        x["zone"] = postcode(x)
        comps = groups.get((x["country"], x["city"], x["type"], x["zone"]), {})
        if x["zone"] is None or len(comps) < MIN_IN_POSTCODE:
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
            x["rating"] = ("suspicious" if x["discount"] >= SUSPICIOUS
                           else "good" if x["discount"] >= GOOD else "normal")
    return listings
