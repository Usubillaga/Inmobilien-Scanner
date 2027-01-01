import argparse
import os

from flask import Flask, jsonify, render_template, request

from .data import CITIES, GUIDES, REVIEWED
from .db import DB
from .parse import RISK_TEXT
from .scan import Scanner
from .score import rate
from .sources import active


def create_app(path, demo=False):
    app = Flask(__name__)
    db = DB(path)
    scanner = Scanner(db)

    @app.after_request
    def headers(r):
        r.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "no-referrer"
        return r

    @app.get("/")
    def index():
        return render_template("index.html", guides=GUIDES, reviewed=REVIEWED, demo=demo)

    @app.get("/api/data")
    def data():
        ready, missing = active()
        rows = rate(db.listings())
        for x in rows:
            lo, hi = GUIDES[x["country"]]["costs"]
            x["total_eur"] = [x["price_eur"] * (1 + p / 100) for p in (lo, hi)] if x["price_eur"] else None
        return jsonify(listings=rows, risks=RISK_TEXT, status=scanner.status, demo=demo,
                       sources=[s.name for s in ready],
                       missing=[{"name": s.name, "env": s.env} for s in missing])

    @app.get("/api/status")
    def status():
        return jsonify(scanner.status)

    @app.post("/api/scan")
    def scan():
        # Other sites cannot send this header, so they cannot spend your API quota.
        if request.headers.get("X-Inmoscan") != "1":
            return jsonify(error="Missing header"), 403
        body = request.get_json(silent=True) or {}
        countries = [c for c in body.get("countries", []) if c in CITIES] or list(CITIES)
        try:
            max_eur = min(max(float(body.get("max_eur") or 150_000), 2_000), 20_000_000)
        except (TypeError, ValueError):
            return jsonify(error="max_eur must be a number"), 400
        if demo:
            return jsonify(error="Demo mode shows invented data and does not scan."), 409
        if not active()[0]:
            return jsonify(error="No source configured. Set TAVILY_API_KEY or BRAVE_API_KEY and restart (see README)."), 409
        if not scanner.start(countries, max_eur):
            return jsonify(error="A scan is already running."), 409
        return jsonify(ok=True), 202

    return app


def main():
    a = argparse.ArgumentParser(description="Property scanner web page")
    a.add_argument("--port", type=int, default=8000)
    a.add_argument("--db", default=os.environ.get("INMOSCAN_DB", "inmoscan.db"))
    a.add_argument("--demo", action="store_true", help="show invented listings to try the page")
    o = a.parse_args()
    if o.demo:
        from .demo import fill
        o.db = "demo.db"
        fill(DB(o.db))
    create_app(o.db, o.demo).run(host="127.0.0.1", port=o.port)


if __name__ == "__main__":
    main()
