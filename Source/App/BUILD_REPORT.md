# Context 0.5.1 — corrective build report (work in progress)

## Repository and release isolation

- Repository: `Lord-Retrospect/Context`
- Working branch: `context-0.5.1-dev`
- Last fully validated commit at the time of this report: `f7d4395cb5b897d5096fee5c117e23cc7febf3fe`
- `main` remains unchanged. The corrective branch has not been merged into `main`.
- The version identity is 0.5.1 in the inspected application files.
- No final `Context_0.5.1.zip` has been placed in `Source/Releases`.
- Existing browser origin, Edge profile, IndexedDB geographic cache, local database and raster tile cache have not been cleared or reset. No full-world geographic sync has been run during this work.

## Corrective implementation

### Navigation and Statistics

- Navigation source order is Situation Map, Domain Query, Commodities, Currency, Statistics, News, Data.
- Country Profiles is no longer a separate navigation page; Statistics is consolidated.
- Uganda's selector code is aligned with the World Bank country metadata ISO3 value `UGA`; the prior `UG` check could never match the server's ISO3 list.
- Live checks established that the World Bank API returns error 175 (indicator not found; may have been deleted or archived) for `EN.ATM.CO2E.PC` and `EG.USE.COMM.KT.OE`, for both World and Uganda. Those archived series are no longer requested by the Statistics loader.
- CO2 emissions per capita now uses the Global Carbon Budget 2026 dataset through Our World in Data. The source link and method note are shown on the metric card and chart. The note identifies territorial fossil-fuel and industrial CO2, excludes land-use change, and discloses that OWID population estimates from 2024 onward are UN projections.
- Energy use per capita continues to use the live World Bank WDI/IEA-sourced series.
- Total energy use is now explicitly labelled **derived total**. It is calculated from same-year energy use per capita multiplied by same-year World Bank population, divided by 1,000,000 to convert kg oil equivalent to kt oil equivalent. It is not represented as a direct WDI observation. If the inputs do not share a published year, the metric reports an error rather than interpolating.
- Partial indicator responses are not cached as fresh complete responses. Valid empty observations remain distinct from provider errors.

### Live Statistics observations recorded on 24 December 2026

| Metric | World | Uganda |
|---|---:|---:|
| Energy use per capita, 2024 | 1,891.875690 kg oil equivalent/person | 503.233028 kg oil equivalent/person |
| Derived total energy use, 2024 | 15,403,805.891 kt oil equivalent | 25,169.246 kt oil equivalent |
| CO2 emissions per capita, 2025 (Global Carbon Budget 2026) | 4.737237 t/person | 0.136869 t/person |

Population observations were available for both countries through 2025; the total-energy calculation deliberately used the matching 2024 population values for the 2024 energy-use-per-capita observations.

### Situation Map and orbital data

- Exact layer group labels and order are present in source.
- The obsolete Space & Air navigation page is absent from the inspected HTML.
- The map movement timer is declared in shared scope.
- A fallback image is added for the MapLibre `circle-11` missing-style-image event.
- **Orbital defect found and corrected:** the earlier parser retained only a subset of CSV fields and the client attempted a non-existent satellite.js CSV parser before passing incomplete objects to `json2satrec`. The parser now converts OMM numeric fields to numbers, the client uses `json2satrec`, and legacy incomplete cache entries are not treated as valid OMM data.
- Station and visual CelesTrak groups remain separately cached; visual-object data is requested only when the orbital-object layer is enabled.
- The station CSV parser, versioned cache behaviour and actual satellite.js OMM/SGP4 propagation are covered by automated tests.
- Live CelesTrak station check returned 17 rows, all 17 with valid required OMM fields, in a 2,814-byte response.

### Geographic synchronization

- Automatic infrastructure prefetch is filtered to enabled layers and uses a two-worker browser queue.
- Server code includes per-provider semaphores, cooldowns, Retry-After handling, bounded backoff and selective subdivision.
- Valid empty FeatureCollections are distinguished from malformed/incomplete responses. Oversized responses are not silently truncated and cached as complete.
- Overpass HTTP failures now retain received and declared response bytes, status, content type, elapsed time, Retry-After and a safe response excerpt. The browser persists structured per-tile failure details.
- Successful Overpass responses expose received upstream bytes and provider-declared response bytes separately from processed GeoJSON size.
- The per-layer sync table now aligns its headings and values for cached payload estimates, received bytes, declared bytes, processed GeoJSON bytes, features, tiles and provider/status.
- **No controlled geographic sync benchmark has been run.** Actual per-layer geographic task counts, cache-hit rates, byte totals, throughput, elapsed time and ETA have not been measured. No claim is made that sync now takes minutes. Do not start a full-world sync to obtain these measurements.

### Currency and other pages

- Live Frankfurter v2 checks returned 189 currencies, including UGX, and 200 USD reference rates with a USD/UGX observation dated 2026-12-24.
- The local `/api/fx-currencies` route has a dedicated HTTP integration test and schema test.
- Local MapLibre CSS and its licence are included.
- Existing pagehide/pageshow socket lifecycle code remains present.
- Commodities ETA, currency socket BFCache recovery, detailed report interactions and the remaining page regressions still require browser-level testing.

## Automated validation evidence

The dedicated workflow `Context 0.5.1 acceptance validation` completed successfully on the corrective branch.

Verified in the successful run:
- JavaScript syntax check passed.
- Python syntax compilation passed.
- Pinned `satellite.js@7.2.0` OMM JSON parsing and SGP4 propagation passed.
- All 24 Python acceptance/regression tests passed.
- Live public-provider smoke checks completed successfully. The two retired World Bank indicator IDs for World and Uganda are explicitly recorded as `archived`; all replacement-source and remaining provider checks passed.
- A non-release validation candidate archive was built, opened again, checked for ZIP integrity, checked for required files and checked to exclude the local `data` directory and runtime debris.
- Candidate archive size in that run: 626,606 bytes.
- Candidate archive SHA-256 in that run: `6d2168a3d7ea12e5cc004f6ea182834fd274383359068bc0c6380712bd92e050`.
- GitHub Actions run: https://github.com/Lord-Retrospect/Context/actions/runs/51512111090
- The workflow artifact is named `Context-0.5.1-validation-candidate`. It is a validation artifact, not a release.

The candidate archive will be rebuilt after this report update so its embedded report reflects the current evidence. The final archive hash will be available in that subsequent workflow's logs and checksum file.

## Verification still outstanding

- Run browser-level tests in Chromium/Edge for actual navigation, country-selector updates, chart updates, map pan/zoom/resize, MapLibre image fallback, all four independent detailed-report move/resize controls, operational-row widgets and saved layout persistence.
- Verify that the browser's map camera movement triggers no `infraMoveTimer` error and that the layer toggles and group collapse/expand behaviour preserve selection state.
- Verify the live station finder and orbital layer rendering in the browser, not only OMM parsing and propagation.
- Run a controlled, limited viewport infrastructure sync with selected layers only. Record per-layer requests, exact upstream bytes, declared bytes, processed GeoJSON bytes, cached payload estimates, feature counts, cache hits, retries, provider errors, throughput and elapsed time. Do not clear existing cache.
- Verify in-flight request deduplication and provider semaphore limits under actual browser/server load.
- Verify raster imagery, terrain and GEBCO tile cache reuse without changing the existing browser origin or clearing browser data.
- Verify Commodities ETA, currency order book/trades/charts, Coinbase/Kraken/Bitfinex BFCache reconnection, Domain Query, News and Data pages in the browser.
- Confirm provider attribution, licences, quotas, rate limits, caching rules and no paid-service dependency for every source used.
- Update the correction register only when the entire requirement has corresponding evidence. Its checkboxes remain open pending full runtime acceptance.

## Release status

**Not a final release. Do not install as the accepted 0.5.1 release and do not merge into `main`.**

The automated validation candidate is useful for controlled browser testing, but browser/Edge acceptance, geographic sync benchmarking, raster-cache verification and the remaining page regressions are still outstanding. The final release ZIP and checksum remain blocked on those tests.
