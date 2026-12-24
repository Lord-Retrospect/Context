# Context 0.5.1 — corrective build report (work in progress)

## Repository and release isolation

- Repository: `Lord-Retrospect/Context`
- Working branch: `context-0.5.1-dev`
- Application source/test commit validated in the latest run: `f218b89f8e49a240dd5d2131f9786f4b9e682909`
- `main` HEAD observed after validation: `50d3e2cc4c34691d92fc90d216ce58025b609e6d` (all corrective commits remain on the development branch).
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

## Automated and runtime validation evidence — core MVP

**Latest successful workflow:** [Context 0.5.1 acceptance validation, run 51530696690](https://github.com/Lord-Retrospect/Context/actions/runs/51532765616)

**Validated commit:** `8b34cd01f718026779aff1c5656b1ea1a9a5418c`

### README and installation scope

- The Windows launch instructions explicitly preserve the existing `data` directory, SQLite records, browser profile, `http://127.0.0.1:8787` origin and IndexedDB cache.
- The 0.5.1 core-MVP scope is documented: event, aircraft, orbital and Point Weather features remain active; infrastructure acquisition is deferred, its controls are visibly disabled, and no Overpass infrastructure requests are sent.
- The README directs the user not to clear site data or start a full-world sync during the candidate test.

### Implemented for the core MVP

- Infrastructure acquisition is explicitly gated off. All known automatic, scheduled, manual and internal tile-loader entry points return a deferred result without sending infrastructure data requests.
- Infrastructure controls remain visible, labelled **DEFERRED**, and disabled. Bulk controls are disabled. Existing saved layer selections and IndexedDB records are retained.
- Fresh-install defaults enable earthquakes, natural events, conflict records, global weather alerts, aircraft and tracked orbital objects.
- Space Station Finder station-catalogue retrieval remains independent of the visual satellite catalogue. The visual catalogue is requested only when the tracked satellite layer is enabled.
- Point Weather remains active.
- The synchronization panel explains the MVP scope and the no-Overpass state.

### Automated checks passed

- JavaScript syntax check passed.
- Python syntax compilation passed.
- Pinned `satellite.js@7.2.0` OMM parsing and SGP4 propagation passed.
- All 29 Python acceptance/regression tests passed.
- Chromium browser dashboard/map interaction tests passed on Ubuntu 24.04.
- Microsoft Edge browser dashboard/map interaction tests passed on Windows Server 2025.
- Both browser suites verified the core feeds, saved infrastructure selection without infrastructure requests, collapsed layer groups, the station finder fixture, Point Weather, Statistics country switching, map camera movement, dashboard controls and view navigation.
- The Edge run also verified a seeded infrastructure record remained in IndexedDB after the deferred refresh action. It reported `pageErrors: []`.
- The Edge run exercised resizing of all four operational counters, both operational widgets, and all four detailed report panels. It exercised reordering of a counter and a report panel.
- Browser API fixtures were used for deterministic application interaction tests; the UI test also replaces exchange WebSockets with a deterministic mock so external socket availability cannot affect navigation. The mock does not validate live WebSocket/BFCache behaviour. These tests are not live-provider or geographic-sync tests.
- Candidate ZIP integrity, required-file presence, and exclusion of the local `data` directory and runtime debris passed.

### Live-provider checks

The live smoke-check script completed. It performed small availability/schema checks only; it did not run a geographic sync or access the user's local cache.

- **9 checks passed:** World Bank energy use per capita for World and Uganda (WDI source 2); World Bank population for World and Uganda; derived same-year total energy use; Our World in Data CO₂ dataset; Frankfurter v2 currency catalogue; Frankfurter USD reference rates; and CelesTrak station OMM CSV.
- **4 World Bank indicator checks were classified archived:** `EN.ATM.CO2E.PC` and `EG.USE.COMM.KT.OE` for World and Uganda. The API returned error 175 (indicator not found; possibly deleted or archived). These are not reported as successful live observations.
- The replacement World Bank/IEA energy-use-per-capita series returned 5 rows, 4 non-empty observations, latest year 2024, for both World and Uganda.
- World Bank population returned latest year 2025 for World and Uganda. Derived energy totals use matching 2024 inputs.
- Our World in Data returned 823,234 bytes and 27,238 rows for the CO₂ per-capita series.
- Frankfurter v2 returned 189 currencies including UGX, and 200 USD reference rates; the UGX observation date was 2026-12-24.
- CelesTrak returned 2,814 bytes, 17 station records and 17 valid OMM rows.

### Not verified

- Live aircraft query/rendering and live visual satellite rendering were not established by fixture-based browser tests.
- No Overpass infrastructure acquisition, selected-layer geographic sync, measured sync benchmark, global coverage assessment, or per-layer size ranking was performed. Infrastructure is deliberately deferred in this MVP.
- Raster cache reuse for NASA GIBS, terrain shading and GEBCO was not tested.
- Existing user SQLite data, the user's real IndexedDB records, and the user's Edge profile were not opened or modified.
- Currency WebSocket BFCache behaviour, full Commodities workflows, Domain Query CRUD, News discovery and all Data diagnostics still need the remaining acceptance work listed below.

### User acceptance pending

The candidate is ready for controlled user testing of the core MVP. User acceptance is not yet recorded. Infrastructure layers remain deferred until the core MVP is accepted; they are not marked complete in the 36-item register.

### Validation candidate artifact

- Preceding successful candidate: [Context-0.5.1-validation-candidate](https://github.com/Lord-Retrospect/Context/actions/runs/51532765616/artifacts/17746436397)
- Archive filename: `Context_0.5.1-validation-candidate.zip`
- Archive size: 631,662 bytes
- SHA-256: `2996d472831e9375beb69da9a8fe96d44ee783e3c8052b5dacccc68a80e6d1c3`
- Artifact ID: `17746436397`
- The candidate archive and its `.sha256` companion are uploaded together. For any newer workflow run, its paired checksum file is authoritative; an archive cannot embed its own digest.
- The archive excludes the local `data` directory and runtime debris. It includes the correction register, sync design and live-provider report.
- This is a validation candidate, not a final release. The report is being updated on the development branch; a subsequent validation run will rebuild the candidate with this latest report embedded.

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
