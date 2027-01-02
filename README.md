# Inmobilien-Scanner

Immobilien günstig finden: a Python bot and local web page that search for flats and houses
for sale in Germany, Spain, Colombia, Argentina, Paraguay, Uruguay and Panama, rate the
prices, flag risky wording, and explain what buying involves in each country.

## Start

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m inmoscan --demo          # invented listings, no key needed
```

Open http://127.0.0.1:8000. For real results set at least one key and start without `--demo`:

```bash
export TAVILY_API_KEY=...          # https://app.tavily.com, free monthly quota, no card
python -m inmoscan
```

To save the page and its results as one file: `python -m inmoscan --export results.html`

To scan from cron, without the page: `python -m inmoscan.scan --countries ES,PY --max-eur 80000`.
Add `--cities Erfurt,Gera` to spend credits on those cities only.

## Public page and weekly scan

`.github/workflows/weekly.yml` scans every Monday and publishes `docs/index.html` with GitHub Pages, in German,
Spanish and English. Set it up once:

1. Settings → Pages: turn Pages on. Source **GitHub Actions** avoids publishing twice; branch `main` also works.
2. Settings → Secrets and variables → Actions → New repository secret: `TAVILY_API_KEY`.
3. Actions → Weekly scan → Run workflow. Untick the scan to publish the saved page without spending credits,
   or name places to scan only those.

Each Monday it scans the places that are due and keeps the page's offers from the others, with the date they were
checked. The large places in Spain are due every week and those in Germany every two. Small islands, Hamburg, Hannover, the other
state capitals added later, all surroundings, Ilmenau, Arnstadt, Sevilla, Zaragoza, Málaga, Santander and the Basque capitals are due every four weeks, the twelve largest
Colombian cities every two weeks, the eight smallest Colombian capitals every eight, everything else every four weeks (`weeks` in `inmoscan/data.py`). That is about 190
Tavily credits a week, at most 200 and never more than the month's free credits have left. Months with five Mondays use nearly all 1,000. If a scan is incomplete, the run fails and the old page stays.
The public page (`--export FILE --public`) shows facts and a short description built from keywords in the ad,
never the ad's own text, and asks search engines not to index it.

## Sources

| Source | Covers | Needs |
|---|---|---|
| Immowelt and Kleinanzeigen via Tavily | Germany | same key; 2 credits per search |
| yaencontre, Idealista and pisos.com via Tavily | Spain | same key; 3 credits per search |
| Fincaraíz, Ciencuadras and Properati via Tavily | Colombia | same key; 1 credit per search |
| Zonaprop, Argenprop and Mudafy via Tavily | Argentina | same key; 2 credits per search |
| Tavily web search | Paraguay, Uruguay, Panama | `TAVILY_API_KEY` (1,000 free credits a month, one per search) |
| Brave web search | all seven countries | `BRAVE_API_KEY` (paid per search) |
| Idealista API | Spain | `IDEALISTA_KEY`, `IDEALISTA_SECRET` (Idealista grants access on request) |
| Mercado Libre API | Argentina, Uruguay, Colombia | `MELI_ACCESS_TOKEN` with search permission |
| Watched pages | pages you choose | `watch.json`, see `watch.example.json` |

A full scan makes one search per city and type, 262 with one web search source (482 Tavily credits). `MAX_QUERIES` (default 300)
caps searches per scan. Places are in `inmoscan/data.py`, in order of priority: cities and all islands with towns of their own
in Germany (17) and Spain (11), the 16 German state capitals with their surroundings (by postcode, `inmoscan/german.py`), the 32 departmental capitals of Colombia, then the other countries. `inmoscan/islands.py`
says which municipality lies on which Spanish island.

DuckDuckGo is not included: it has no official API for full web results, only unofficial scrapers
that get throttled. Google's Custom Search API closed to new customers, and Bing's was retired.

The German, Spanish, Colombian and Argentine portals are read from Tavily's index, never by requesting the portals. Most indexed
pages are result lists, so the offers in them are split up and link to the list, not to the offer itself.
The index can be days or weeks old.

## Limits

- No bot can search the entire internet. Results are what the search index and APIs return.
- Portals such as ImmoScout24 and Idealista restrict scraping. The bot does not bypass logins,
  captchas or blocks. Watched pages are read only where robots.txt allows; check each site's terms too.
  Example: infocasas.com.uy allows its result pages in robots.txt, but its terms (16.2) forbid automated
  extraction without written permission, so it is not a built-in source.
- Prices and sizes from web search are read from text and can be wrong or out of date. Open the listing.
- Colombia: only homes in estrato 4 to 6 (official area rating, 1 to 6) are kept. Without a stated estrato the district
  decides: by what ads say, else by `AREAS` in `inmoscan/colombian.py`, a list from general knowledge, not an official one.
  Offers are compared within the same estrato, else the district, else the city. Where an ad does not state it, the estrato of
  its district is used if at least 3 ads name one and 75% agree; the page calls it "probably". Statements add up over scans.
- Offers from result lists link to their own ad on Fincaraíz, Ciencuadras, pisos.com, Kleinanzeigen, Argenprop, Mudafy and partly
  yaencontre and Zonaprop, as far as
  the index kept the link. Immowelt lists carry none: those offers link to the list, and the page says so.
- "Newest first" uses the day a scan first saw the offer, then the ad number within its portal. Portals rarely give a date.
- The estimated rent is the average in `inmoscan/rents.py` (hand-kept, with sources) times the size, for letting by the month.
  It knows neither condition nor exact location, so yields of cheap homes come out too high. Renew the figures about once a year.
- Sevilla, Málaga, Madrid, Valencia, Alicante, Murcia and Bilbao: districts on an official list of disadvantaged areas, or with the lowest income
  in the city, carry a warning and are hidden by default (`LOW_INCOME` in `inmoscan/spanish.py`, kept by hand, with its criteria).
  Cheaper than the city as a whole is no good price there. Other places have no such list.
- Links are not checked: portals refuse automated visits. Each offer also links to a web search for it.
- Homes that may lie outside the city are shown but not rated: a village near Madrid is not a cheap Madrid flat.
- "Good price" compares asking prices of at least five listings found for the same city and type,
  in Germany within the postcode and in Spain, Colombia and Argentina within the district (on islands the municipality) when it has eight or more. It ignores condition and is not a
  valuation. Occupied homes, auctions, shares, ground rent and the like never count as a good price.
- The guide is orientation, not legal advice. Items marked *verify* were not confirmed with a source.
- The page is for your own computer. It has no login, so do not expose it to the internet.

## Tests

`pip install -r requirements-dev.txt && python -m pytest`
