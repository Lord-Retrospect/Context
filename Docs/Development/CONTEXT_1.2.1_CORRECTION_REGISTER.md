# Context 1.2.1 — User-test correction register

**Baseline:** Context 1.2 development candidate, `context-1.2-dev`, commit `89d882cbb2e1f318fd9e709b1d8675b981d58540`.  
**Corrective branch:** `context-1.2.1-dev`.  
**Purpose:** Address the defects reported during the user's first Context 1.2 test.  
**Large global download:** Not authorised, not included and not started.

| ID | Reported issue | Corrective change | Status / evidence |
|---|---|---|---|
| C121-001 | Empire page should sit between Statistics and Events | Moved the Empire navigation entry after Statistics and before Events. | Implemented; browser/navigation acceptance pending. |
| C121-002 | Cached ports/other infrastructure disappeared after zooming or panning | Changed feature merging to retain previously cached OSM features independently of current viewport; MapLibre clips features visually. Enabling a layer now schedules the local cache read immediately, without requiring a map movement. | Implemented; browser acceptance pending. |
| C121-003 | Existing browser cache was not rehydrated by the 1.2 local-only SQLite reader | Local map loader now reads existing `infra:` IndexedDB records and merges them with any local SQLite viewport results. It falls back to existing browser records if the SQLite request fails. | Implemented; test against an upgraded real user profile remains part of user acceptance. |
| C121-004 | Cache diagnostics did not distinguish the empty global SQLite store from legacy browser tile cache | Data diagnostics now report browser tile-cache sets/features separately from SQLite record counts, database size and per-layer counts. | Implemented; browser acceptance pending. |
| C121-005 | NASA EONET request failed TLS certificate validation | Added persistent disk-backed EONET cache; successful payloads are retained and served as clearly marked stale data if a verified TLS refresh fails. With no saved payload, API returns an explicit unavailable state. TLS verification and hostname validation remain enabled. | Implemented; unit tests passed in the first validation attempt; live EONET check pending. |
| C121-006 | OpenFreeMap glyph requests returned 404 for the combined Open Sans/Arial font stack | MapLibre glyph requests are rewritten to the supported single Noto Sans Regular/Bold font stacks before caching/request. | Implemented; browser/network acceptance pending. |
| C121-007 | Empire timeline overlays did not remain visible or provide useful feedback | Timeline changes now report the count of rendered dated boundary polygons for the selected year and current map view, or clearly report no matching polygons. OHM boundary vector tiles are now persisted in the same IndexedDB tile cache and reused across timeline filtering/restarts. | Implemented; browser acceptance pending. |
| C121-008 | Empire terrain requests returned repeated OHM static raster 404s | Replaced the static raster reference with the same cached Mapzen Terrarium DEM hillshade source used by the main map. Live bounded tile smoke test updated. | Implemented; live terrain tile smoke pending. |
| C121-009 | Aircraft query reported zero without explaining provider/filter counts | The UI now distinguishes raw provider aircraft, eligible military/unknown aircraft and intentionally excluded commercial/private aircraft. An all-civilian result explains the Asset Finder registration workflow. | Implemented; Florida live provider smoke added; live result pending. |
| C121-010 | No large download may be included or started | All changes remain local-cache-only. Existing browser cache and the empty SQLite global cache are read locally; no viewport Overpass acquisition or global bulk download is enabled. | Preserved. Future global acquisition remains a separate explicit approval. |
| C121-011 | Infrastructure mapped as lines or areas never appeared (ports, pipelines and others) | Clustered MapLibre sources keep only points. Lines and areas now use an unclustered `-shapes` source; areas also add a representative point for icon and count. | Local Chromium (Google Chrome not used, Edge not run): new assertions pass, and fail against the previous app.js. Synthetic fixtures; no live data. |
| C121-012 | Glyph 404s persisted despite C121-006 | The rewrite pattern was double-escaped and never matched. Same fault fixed for numeric event timestamps and `max-age` parsing. | New `context_121_glyphs.mjs` executes the transform: passes. Live endpoint not checked. The other two pattern fixes have no dedicated test. |
| C121-013 | Repeated "Empire map source error" messages | Empty or HTTP 204 vector tiles are now treated as empty, not as failures. | Empty-tile case reproduced and fixed in local Chromium; 204 case untested. Whether this explains all the user's errors is unconfirmed. |
| C121-014 | IndexedDB browser acceptance failure | Test camera was about 111 km from its fixture; it now frames it. Invalid terrain PNG fixture replaced. | Local Chromium run passes. CI and Edge not run. |

## Important data-coverage limitation

The 1.2.1 correction restores and retains records already present in the user's existing browser IndexedDB cache and any records already present in the SQLite global cache. It does **not** invent missing records or initiate new geographic acquisition. If a layer has no cached records in the user's profile and the global SQLite database has no records for that layer, the layer remains empty until a separately approved data-acquisition process populates it. The diagnostics are intended to make that state visible rather than imply global coverage.

## Open: global acquisition not implemented

`/api/global-data/start` returns the "acquisition not included" response. Preflight exists; download, resume and progress do not.

## Validation requirements

- Python syntax and unit/regression suite, including EONET stale-cache and TLS-verification tests.
- JavaScript syntax and Node regression suite, including cache retention, page order, glyph URL mapping, aircraft filter explanation and Empire diagnostics.
- Chromium and Microsoft Edge browser acceptance.
- Live OSM infrastructure, NASA EONET, ADS-B.lol Florida/registration, OHM vector tiles, Mapzen terrain and Wikidata/Commons smoke checks.
- Windows installer build, upgrade preservation from 1.1.1, clean install, portable ZIP launch and shutdown.
- ZIP integrity and SHA-256.
- User acceptance remains pending until the user tests the resulting build.
- No protected merge, publication, deployment or final release without separate explicit approval.

## CI results for commit ef3e4df (supersedes "not run" notes above)

- Validation run 52628978309: success, including Chromium and Microsoft Edge acceptance.
- Windows desktop build run 52628978362: success (artifact Context-1.2.1-Windows-desktop-35).
- Live checks passed: NASA EONET, OpenFreeMap glyphs, ADS-B.lol (Florida: 696 raw aircraft), spaceport logos (two entities), OurAirports.
- Live checks not passed: Overpass unreachable from the runner; one OHM vector tile exceeded the smoke test's 2 MB bound.
- User acceptance pending.
