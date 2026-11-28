# Metro Guide data

Metro schemes (stations, lines, transfers, fares) for the Metro Guide Android app.

- `data/versions.json` — content hash per city; the app compares it with its local copy and downloads only changed cities.
- `data/cities/<WikidataID>.json` — one file per city.
- Updated automatically on the 1st of every month by GitHub Actions (`.github/workflows/update.yml`), or manually via *Actions → Update metro data → Run workflow*.
- To change fares, edit `scripts/fares.json`.

Station and line data: [Wikidata](https://www.wikidata.org) (CC0).
