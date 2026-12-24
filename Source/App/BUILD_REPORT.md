# Context 0.5.1 — corrective build report (work in progress)

## Repository and release isolation

- Repository: `Lord-Retrospect/Context`
- Working branch: `context-0.5.1-dev`
- Evidence commit for the successful validation run recorded below: `d5b2f37119b4fe7f08eab2b460307b01f3978b20`
- `main` remains unchanged. The corrective branch has not been merged into `main`.
- The version identity is 0.5.1 in the inspected application files.
- No final `Context_0.5.1.zip` has been placed in `Source/Releases`.
- The existing browser origin, Edge profile, IndexedDB geographic cache, local database and raster tile cache have not been cleared or reset. No full-world geographic sync has been run during this work.

## Corrective implementation

### Navigation and Statistics

- Navigation source order is Situation Map, Domain Query, Commodities, Currency, Statistics, News, Data.
- Country Profiles is no longer a separate navigation page; Statistics is consolidated.
- Uganda's selector code is aligned with the World Bank country metadata ISO3 value `UGA`; the prior `UG` check could not match the server's ISO3 country list.
- Live checks established that the World Bank API returns error 175 (indicator not found; may have been deleted or archived) for `EN.ATM.CO2E.PC` and `EG.USE.COMM.KT.OE`, for both World and Uganda. Those archived series are no longer requested by the Statistics loader.
- CO₂ emissions per capita now uses the Global Carbon Budget 2026 dataset through Our World in Data. The metric card and chart show source attribution and a method note. The note identifies territorial fossil-fuel and industrial CO₂, excludes land-use change, and discloses that OWID population estimates from 2024 onward are UN projections.
- The Global Carbon Budget 2026v11 dataset is published under CC BY 4.0: https://zenodo.org/records/23667912
- Energy use per capita continues to use the live World Bank WDI series sourced from IEA data (WDI source 2). The IEA Energy Statistics Data Browser identifies CC BY 4.0: https://www.iea.org/data-and-statistics/data-tools/energy-statistics-data-browser
- Total energy use is explicitly labelled **derived total**. It is calculated from same-year energy use per capita multiplied by same-year World Bank population, divided by 1,000,000 to convert kg oil equivalent to kt oil equivalent. It is not represented as a direct WDI observation. If the inputs do not share a published year, the metric reports an error rather than interpolating.
- Partial indicator responses are not cached as fresh complete responses. Valid empty observations remain distinct from provider errors.
- Browser tests confirmed the Statistics country selector defaults to UGA, changes to WLD, updates the chart title and issues a request for the selected country. The CO₂ card and chart source attribution were present.

### Live Statistics observations recorded on 24 December 2026

| Metric | World | Uganda |
|---|---:|---:|
| Energy use per capita, 2024 | 1,891.875690 kg oil equivalent/person | 503.233028 kg oil equivalent/person |
| Derived total energy use, 2024 | 15,403,805.891 kt oil equivalent | 25,169.246 kt oil equivalent |
| CO₂ emissions per capita, 2025 (Global Carbon Budget 2026) | 4.737237 t/person | 0.136869 t/person |

World Bank population observations were available for both countries through 2025. The total-energy calculation deliberately uses matching 2024 population values for the 2024 energy-use-per-capita observations.

### Situation Map, layer controls and orbital data

- Exact layer group labels and order are present in source and browser-tested: Events; Aircraft & Space; Energy Infrastructure; Comms Infrastructure; Transport Infrastructure.
- Chromium and Windows Edge tests confirmed all five layer groups start collapsed. Expanding and reopening Energy Infrastructure retained the selected layer.
- **Dashboard startup defect found and corrected:** `setupDashboardWorkspace` referenced `ops` and `reports` outside the block in which they had been declared. This raised `ReferenceError: ops is not defined` and stopped map initialisation. The references now have the correct enclosing scope.
- **Counter resize collision found and corrected:** the parent operational-counter group resize handle overlapped the Global Weather Alerts counter's individual handle. The parent retains group movement but no longer has a resize handle; the four counters have individual move/resize controls.
- Individual counter dimensions are now stored by metric ID. The obsolete parent-group height is ignored while its saved width/order is retained.
- Chromium and Windows Edge browser tests exercised resizing of all four counters and all four detailed report panels. Each individual height was persisted. A counter and a report panel were each dragged to a new order. Station Finder and Weather Search controls were present.
- The obsolete Space & Air navigation page is absent from the inspected HTML.
- Map pan/zoom was exercised in both browsers. Neither reported the previous `infraMoveTimer` reference error or another uncaught page error.
- **Orbital defect found and corrected:** the earlier parser retained only a subset of CSV fields and the client attempted a non-existent satellite.js CSV parser before passing incomplete objects to `json2satrec`. The parser now converts OMM numeric fields to numbers, the client uses `json2satrec`, and legacy incomplete cache entries are not treated as valid OMM data.
- Browser tests used a controlled OMM fixture to verify that the Space Station Finder populates, selects ISS (ZARYA), calculates a position and executes the map jump action. The fixture coordinates are test data, not a live ISS position.
- Live CelesTrak check returned 17 station records, all 17 with valid required OMM fields, in a 2,814-byte response. Station and visual CelesTrak groups remain separately cached; visual-object data is requested only when the orbital-object layer is enabled.

### Geographic synchronisation

- Automatic infrastructure prefetch is filtered to enabled layers and uses a two-worker browser queue.
- Server code includes per-provider semaphores, cooldowns, Retry-After handling, bounded backoff and selective subdivision.
- Valid empty FeatureCollections are distinguished from malformed/incomplete responses. Oversized responses are not silently truncated and cached as complete.
- Overpass HTTP failures retain received and declared response bytes, status, content type, elapsed time, Retry-After and a safe response excerpt. The browser persists structured per-tile failure details.
- Successful Overpass responses expose received upstream bytes and provider-declared response bytes separately from processed GeoJSON size.
- The per-layer sync table aligns its headings and values for cached payload estimates, received bytes, declared bytes, processed GeoJSON bytes, features, tiles and provider/status.
- **No controlled geographic sync benchmark has been run.** Actual per-layer geographic task counts, cache-hit rates, byte totals, layer size rankings, throughput, elapsed time and ETA have not been measured. No claim is made that sync now takes minutes.
- The browser interaction tests intercepted API calls with fixtures; they did not issue live Overpass requests or run a geographic sync. No full-world sync has been started.

### Currency and other pages

- Live Frankfurter v2 checks returned 189 currencies, including UGX, and 200 USD reference rates with a USD/UGX observation dated 2026-12-24.
- The local `/api/fx-currencies` route has a dedicated HTTP integration test and schema test.
- Local MapLibre CSS and its licence are included.
- Existing pagehide/pageshow socket lifecycle code remains present.
- Currency converter UI, order book/trades/charts, Coinbase/Kraken/Bitfinex BFCache recovery, Commodities ETA, Domain Query CRUD, News discovery, Data sources/diagnostics and aircraft rendering still require browser-level regression tests.

## Automated and runtime validation evidence

The dedicated workflow `Context 0.5.1 acceptance validation` completed successfully on the corrective branch.

Verified in the successful run:
- JavaScript syntax check passed.
- Python syntax compilation passed.
- Pinned `satellite.js@7.2.0` OMM JSON parsing and SGP4 propagation passed.
- All 24 Python acceptance/regression tests passed.
- Browser dashboard and map interaction tests passed in Chromium on Ubuntu 24.04 and Microsoft Edge on Windows.
- Browser tests verified five collapsed layer groups, selection persistence after collapse/reopen, four independently resizable counters, four independently resizable report panels, per-item dimension persistence, counter/report drag reordering, Statistics UGA/WLD switching, the station finder test fixture, and map camera movement. Both browser runs reported no page errors.
- Browser tests used controlled API fixtures for app requests. They do not constitute live Overpass or geographic sync tests.
- Live public-provider smoke checks completed successfully. Four retired World Bank indicator checks are explicitly recorded as `archived`; all replacement-source and remaining provider checks passed.
- The Our World in Data CO₂ check downloaded 823,234 bytes and parsed 27,238 rows. Frankfurter returned 189 currencies and 200 USD rates. CelesTrak returned 17 station OMM rows, all valid.
- A non-release validation candidate archive was built, reopened, checked for ZIP integrity, checked for required files and checked to exclude the local `data` directory and runtime debris.
- Candidate archive size in that run: 627,497 bytes.
- Candidate archive SHA-256 in that run: `2b7078cd8946eae94e9a13bb492053a65d3659f1d3adc9fc3ae5bc8d5a0b0b9f`.
- GitHub Actions run (Windows Edge + Chromium + 24 Python tests + live-provider checks + candidate archive): https://github.com/Lord-Retrospect/Context/actions/runs/51516079135
- The workflow artifact is named `Context-0.5.1-validation-candidate`. It is a validation artifact, not a release. Artifact ID: `17739114829`.

The candidate archive above was generated before this report/register update. The next successful workflow run will rebuild the candidate with this report embedded and will emit a new archive checksum.

## Verification still outstanding

- Run a controlled, limited viewport infrastructure sync with explicitly selected layers only. Record per-layer requests, exact upstream bytes, declared bytes, processed GeoJSON bytes, cached payload estimates, feature counts, cache hits, retries, provider errors, throughput and elapsed time. Do not clear existing cache or trigger a full-world sync.
- Identify which infrastructure layers are largest using measured samples before considering deferral or removal.
- Verify in-flight request deduplication and provider semaphore limits under actual browser/server load.
- Verify raster imagery, terrain and GEBCO tile cache reuse without changing the existing browser origin or clearing browser data.
- Verify actual Edge Tracking Prevention warning resolution for MapLibre CSS and exercise the `circle-11` fallback under the production style.
- Verify orbital-object layer rendering with live catalogue data, aircraft query/display, all panel move interactions, and repeated map resize/window movement.
- Verify Commodities ETA, currency converter and market views, WebSocket BFCache reconnection, Domain Query CRUD/nameserver navigation, News and Data pages in the browser.
- Confirm provider attribution, licences, quotas, rate limits, caching rules and no paid-service dependency for every source used.
- Do not claim actual user SQLite/IndexedDB data was tested. It was not accessed or modified.
- Update the correction register only when the entire requirement has corresponding evidence. R07, R11 and R12 are verified; all other items remain open pending full acceptance.

## Release status

**Not a final release. Do not install as the accepted 0.5.1 release and do not merge into `main`.**

The automated validation candidate is useful for controlled user acceptance, but geographic sync benchmarking, raster-cache verification and the remaining page regressions are still outstanding. The final release ZIP and checksum remain blocked on those tests.
