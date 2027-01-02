import argparse
import json
import os
import time
from pathlib import Path

from flask import Flask, jsonify, render_template, request, url_for

from . import islands
from .data import CITIES, GUIDES, REGION, REVIEWED
from .db import DB
from .i18n import TEXTS
from .parse import RISK_TEXT
from .publish import describe, merge, public, read
from .rents import RENTS
from .scan import Scanner
from .score import estratos, rate
from .sources import active
from .spanish import LOW_INCOME, LOW_INCOME_TEXT


GUIDES = {c: GUIDES[c] for c in CITIES}  # the page lists countries by priority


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

    def payload(known=None):
        ready, missing = active()
        found = db.listings()
        said = estratos(found, known)  # also what ads say about districts that rate() leaves out
        rows = rate(found, known)
        for x in rows:
            lo, hi = GUIDES[x["country"]]["costs"]
            x["total_eur"] = [x["price_eur"] * (1 + p / 100) for p in (lo, hi)] if x["price_eur"] else None
            x.update({"features": [], "year": None} if x["overview"] else describe(x))
        return dict(listings=rows, risks=RISK_TEXT | {"low_income": LOW_INCOME_TEXT}, low_income=LOW_INCOME, texts=TEXTS, updated=max((x["last_seen"] for x in rows), default=None),
                    scanned=db.get("scanned")[0] or {}, islands=sorted(islands.ALL), regions=REGION, rents=RENTS, estratos=said, status=scanner.status, demo=demo, sources=[s.name for s in ready],
                    missing=[{"name": s.name, "env": s.env} for s in missing])

    @app.get("/api/data")
    def data():
        return jsonify(payload())

    def export(for_public=False, keep=None):
        """The whole page with its data in one file that opens without a server.

        for_public leaves out every text copied from an ad. keep is an earlier public page
        whose offers stay for the places that were not scanned since.
        """
        content = payload((keep or {}).get("estratos"))
        if for_public:
            content = {k: content[k] for k in ("risks", "texts", "updated", "scanned", "islands", "regions", "rents", "low_income", "estratos", "demo")} | {
                "listings": [public(x) for x in content["listings"]], "status": {"errors": []}, "sources": []}
            if keep:
                content = merge(content, keep, CITIES, time.time())
        with app.test_request_context():
            html = render_template("index.html", guides=GUIDES, reviewed=REVIEWED, demo=demo, public=for_public)
            css, js = (url_for("static", filename=f) for f in ("style.css", "app.js"))
        static = Path(app.static_folder)
        # "<" is escaped so that listing text cannot close the script element.
        data = json.dumps(content, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        html = html.replace(f'<link rel="stylesheet" href="{css}">', f"<style>{(static / 'style.css').read_text('utf-8')}</style>")
        html = html.replace(f'<script src="{js}" defer></script>', "")
        return html.replace("</body>", f"<script>window.SNAPSHOT = {data};</script>\n"
                            f"<script>{(static / 'app.js').read_text('utf-8')}</script>\n</body>")

    app.export = export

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
    a.add_argument("--export", metavar="FILE", help="write the page with the saved results to one HTML file and stop")
    a.add_argument("--public", action="store_true", help="with --export: leave out all text copied from the ads")
    a.add_argument("--keep", metavar="PAGE", type=Path, help="with --public: keep this page's offers from places not scanned now")
    o = a.parse_args()
    if o.demo:
        from .demo import fill
        o.db = "demo.db"
        fill(DB(o.db))
    app = create_app(o.db, o.demo)
    if o.export:
        Path(o.export).write_text(app.export(o.public, o.keep and read(o.keep)), "utf-8")
        return print("Written to", o.export)
    app.run(host="127.0.0.1", port=o.port)


if __name__ == "__main__":
    main()
