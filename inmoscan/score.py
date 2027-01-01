"""Rate each asking price against the median price per m2 of comparable listings."""
from collections import defaultdict
from statistics import median

MIN_COMPARABLES = 5
GOOD = 0.20        # at least 20% below the median
SUSPICIOUS = 0.50  # so far below that an error, a hidden defect or fraud is likelier


def rate(listings):
    groups = defaultdict(dict)
    for x in listings:
        x["eur_m2"] = None
        if x["price_eur"] and x["area"] and not x["overview"]:
            x["eur_m2"] = x["price_eur"] / x["area"]
        if x["eur_m2"] and x["in_city"]:
            # The same flat on three portals must count once.
            groups[x["country"], x["city"], x["type"]][round(x["price_eur"], -2), round(x["area"])] = x["eur_m2"]
    for x in listings:
        comps = groups[x["country"], x["city"], x["type"]]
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
