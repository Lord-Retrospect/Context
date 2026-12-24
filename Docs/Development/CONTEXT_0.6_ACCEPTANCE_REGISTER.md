# Context 0.6 — Corrective Build Acceptance Register

**Purpose:** This is the controlling acceptance register for the corrective 0.6 release. It supersedes the incomplete 0.5.0 test build. A requirement is not complete merely because code contains a corresponding function or a static check passes.

**Release rule:** Do not package or publish a 0.6 release until every applicable implementation and automated check below passes. Live-provider and Windows/Edge checks must be reported separately. Anything not verifiable in the build environment must be marked **Not verified** or **User acceptance pending**, never PASS.

**Verified register items:** R02, R05, R06, R07, R08, R09, R10, R11, R12, R13, R29, R30, R33 and R35. Current evidence is recorded in the [latest successful core-MVP acceptance workflow](https://github.com/Lord-Retrospect/Context/actions/runs/51546738141) and the application `BUILD_REPORT.md`. R04 and R17 remain open because their full breadcrumb/all-style criteria are not yet evidenced; R31 and R34 remain open pending explicit live WebSocket/BFCache validation.

**Core MVP staging:** Infrastructure acquisition is intentionally deferred for the first test candidate. This does not complete R19–R28; those requirements remain open for staged reactivation and testing after core MVP acceptance.

## Release identity and repository safety

- [ ] **R01 — Version identity:** Set all application-facing version references consistently to 0.6: browser title, sidebar/footer, server banner, server identification, health endpoint, User-Agent, README, startup window title and VERSION.txt.
- [x] **R02 — Branch isolation:** Verified for this corrective build. All corrective commits were made on `context-0.6-dev`; `main` remains at `50d3e2cc4c34691d92fc90d216ce58025b609e6d`. Preserve the incomplete 0.5.0 branch as historical evidence.
- [ ] **R03 — Persistence:** Preserve the existing `data` directory, SQLite database, browser origin `http://127.0.0.1:8787`, IndexedDB database/store `context-local-cache-v1/datasets`, localStorage selections and user layout preferences. Do not clear caches or force a full-world sync.

## Navigation and Statistics

- [ ] **R04 — Navigation order:** Exactly: Situation Map; Domain Query; Commodities; Currency; Statistics; News; Data. Labels, numbering, active state and breadcrumbs must agree.
- [x] **R05 — Statistics consolidation:** Rename World Statistics to Statistics; remove Country Profiles as a separate page and merge any retained useful functions into Statistics.
- [x] **R06 — Country selection:** The selected geography is the single source of truth for all Statistics cards, metrics and charts, including World. No hard-coded Afghanistan data or stale chart closures.
- [x] **R07 — World Bank indicators:** Verified live for World and Uganda. The World Bank returns error 175 (deleted/archived) for `EN.ATM.CO2E.PC` and `EG.USE.COMM.KT.OE`; these are no longer requested as WDI observations. `EG.USE.PCAP.KG.OE` succeeds using WDI source 2. CO₂ per capita is sourced from Global Carbon Budget 2026/Our World in Data; total energy use is explicitly derived from same-year IEA-sourced per-capita use × World Bank population. The live report records URLs, source modes, years, values and archived responses.
- [x] **R08 — Statistics chart:** Retain hover values, year/period labels, meaningful X/Y axes and units. Verify the selected geography and indicator are reflected in the chart.

## Situation Map, windows and layer controls

- [x] **R09 — Accepted default layout:** Preserve the accepted arrangement: Data Synchronisation first; Map and Map Controls side-by-side; operational row below with Space Station Finder and Weather Search at opposite ends and four counters between; detailed reports below.
- [x] **R10 — Independent window controls:** Make the following independently movable and resizable, not merely children of one draggable parent: four counters; Space Station Finder; Weather Search; Earthquakes report; Natural Events report; Global Weather Events report; Conflict Records report. Preserve existing saved top-level layout and migrate sub-window settings without deleting user preferences.
- [x] **R11 — Exact layer group order and labels:** Browser-tested exact order and labels: Events; Aircraft & Space; Energy Infrastructure; Comms Infrastructure; Transport Infrastructure.
- [x] **R12 — Collapsed defaults:** Chromium and Windows Edge tests confirm all five groups start collapsed, expanding reveals toggles, and a selected Energy Infrastructure layer remains selected after collapse/reopen.
- [x] **R13 — Remove obsolete Space & Air page:** Remove the hidden page, its navigation/refresh branches and dead references. Keep orbital objects, station finding and aircraft query functionality accessible from Situation Map. Do not leave data lists inside a hidden orphaned view.
- [ ] **R14 — Orbital and aircraft visibility:** Station catalogue must populate the Space Station Finder. The orbital-object layer must load when enabled and render on the map. Aircraft query results must be visible from Situation Map; aircraft positions remain a separate, location-dependent feed.
- [ ] **R15 — CelesTrak request discipline:** Cache station and visual catalogues separately and persist the cache across server restarts. Respect the provider's two-hour update interval and usage policy. Do not download the visual catalogue unless the satellite layer is requested. Test any CSV-to-OMM conversion before adopting it.
- [ ] **R16 — Map movement timer:** Verify `infraMoveTimer` has correct module scope and lifecycle. Test pan, zoom, resize, window movement/resizing and repeated view changes. No undefined reference, duplicate listeners, leaked timers or unhandled promise rejections.
- [ ] **R17 — Map sprite warning:** Resolve the missing `circle-11` style image safely and test all supported map styles. Do not suppress the warning without providing a valid fallback.
- [ ] **R18 — Map CSS warning:** Investigate the Edge Tracking Prevention warning from the external MapLibre CSS. Prefer a locally hosted, version-pinned stylesheet if the licence and package contents permit it. Verify the warning is removed; do not claim it caused sync failures without evidence.

## Geographic synchronisation and cache

- [ ] **R19 — Selected-layer scope:** Never prefetch all 15 infrastructure layers unconditionally. Queue only enabled layers for the current viewport. An empty selection must generate zero infrastructure requests and a clear explanation.
- [ ] **R20 — Global scheduler:** Use one bounded scheduler across all enabled layers and map-movement requests. No per-layer worker multiplication. Deduplicate in-flight requests by provider/layer/bounding box across the app and local server.
- [ ] **R21 — Provider-aware resilience:** Record provider health; enforce provider-specific concurrency; respect HTTP 429/502/503/504 and Retry-After; use bounded exponential backoff with jitter and cooldown. Avoid repeatedly hammering an overloaded provider. Do not block the entire queue while waiting on a cooling provider.
- [ ] **R22 — Selective subdivision:** Split a request only when response size or query complexity indicates it is oversized. Cache successful child tiles independently; retry only missing/failed children. Never silently truncate a response and cache it as complete.
- [ ] **R23 — Cache integrity:** Retain valid existing IndexedDB records. Skip valid cached records. Never replace a valid cache entry with malformed, HTML, truncated, failed or stale data. Preserve valid empty FeatureCollections as distinct from failure. Do not force a full resync.
- [ ] **R24 — Size telemetry:** During sync, show upstream response bytes, processed GeoJSON bytes and cached payload size separately. Show per-layer totals, feature counts, tiles completed/remaining, provider, response time, status and retry count. Clearly label estimates versus exact byte counts.
- [ ] **R25 — Honest progress and ETA:** Show bytes received and task progress. Estimate remaining bytes and ETA only from measured per-layer payload samples and throughput. Show “Measuring” or “Unknown” when data is insufficient. Do not use average seconds per task as the only ETA.
- [ ] **R26 — Diagnostics:** Record provider, layer, bbox/tile, HTTP status, content type, declared/received body length, elapsed time, retry count, safe response excerpt and actual failure reason. Identify valid empty, failed, unavailable, expired, cached, downloaded and validated states.
- [ ] **R27 — Raster cache:** Preserve and reuse NASA GIBS satellite imagery, terrain shading and GEBCO bathymetry/elevation tiles in the existing IndexedDB store. Respect expiry, attribution and provider rules. Do not clear or replace existing raster records during upgrade.
- [ ] **R28 — Measured performance:** Run a controlled sync with a known viewport and explicitly selected layers. Report actual queue size, bytes, per-layer sizes, cache hits, request counts, throughput, failures and elapsed time. Do not promise a minutes-long sync until measured.

## Other application pages

- [x] **R29 — Commodities:** Retain catalogue and downloads. Show content length/bytes received where available and a measured ETA; otherwise show measuring/unknown.
- [x] **R30 — Currency FX:** Diagnose the actual `/api/fx-currencies` HTTP 400 using the request URL, status and response body. Verify the Frankfurter v2 currencies response schema and the converter.
- [ ] **R31 — Currency WebSockets:** Correctly suspend and resume Coinbase, Kraken, Bitfinex and the market-terminal Coinbase socket across pagehide/pageshow/BFCache. No hidden-page reconnect loops or stale socket references.
- [ ] **R32 — Regression preservation:** Retest Domain Query saved-query CRUD and nameserver map navigation; Commodities; Currency converter, market selector, chart intervals, trades and order book; News discovery; Data sources/diagnostics; map event feeds, weather, aircraft, orbital data, layer toggles and reports.

## Build and verification

- [x] **R33 — Automated checks:** Python syntax; JavaScript syntax; HTML parse and duplicate-ID audit; exact navigation order; exact layer order/labels; obsolete-page removal; version consistency; DOM/CSS control relationships; persistence migration invariants; sync scheduler and provider-policy unit tests; local HTTP smoke tests; ZIP integrity and SHA-256.
- [ ] **R34 — Runtime checks:** Browser tests for navigation, map pan/zoom/resize, sub-window move/resize, layer collapse/selection persistence, station/aircraft UI, and currency BFCache lifecycle. Live-provider checks must be labelled separately from mocked tests.
- [x] **R35 — Build report:** Verified in `Source/App/BUILD_REPORT.md`. It separates implemented work, automated checks passed, live-provider checks (including archived indicators), not verified work and user acceptance pending; it records the candidate archive, SHA-256 and validation run. No claim is made that actual user SQLite/IndexedDB data was tested.
- [ ] **R36 — Release package:** Name archive `Context_0.6.zip`; include README, DATA_SOURCES register and build report; generate SHA-256 from the actual archive bytes. Installation instructions must preserve the existing `data` directory, Edge profile, origin and geographic cache. Do not initiate a full sync after installation.

**Status rule:** Every checkbox remains open until its evidence is recorded in the 0.6 build report and the corresponding automated/runtime test result is available.


## 0.6-specific additions

The original 36 corrective requirements remain in force. The following 0.6 acceptance requirements are additional and remain open until supported by recorded evidence.

- 0.6-01 — Map control scope: only Events and Aircraft & Space groups appear. No infrastructure group, selector, tab or deferred placeholder is visible.
- 0.6-02 — Infrastructure isolation: no Overpass/infrastructure request is made through startup, map movement, manual refresh, scheduler or direct layer entry points.
- 0.6-03 — Selective cache migration: remove only known infrastructure vector-cache keys belonging to the 15 deferred infrastructure datasets.
- 0.6-04 — Raster preservation: NASA GIBS, terrain and GEBCO raster cache records remain intact.
- 0.6-05 — Core dataset preservation: unrelated event, aircraft, orbital and other non-infrastructure cache records remain intact.
- 0.6-06 — Selection migration: saved infrastructure layer selections are set false; core selections and other local preferences remain unchanged.
- 0.6-07 — Map source cleanup: no deferred infrastructure source or layer remains rendered after migration.
- 0.6-08 — Map footer: visibility controls remain accessible when Data Synchronization is hidden.
- 0.6-09 — Core live feeds: independently verify earthquakes, natural events, conflict records, global weather events, aircraft and satellite data; report unavailable providers distinctly.
- 0.6-10 — Orbital catalogue separation: station catalogue remains available independently; visual satellite catalogue is fetched only when tracked-satellite display is requested.
- 0.6-11 — Point Weather: location-specific forecast remains operational.
- 0.6-12 — Upgrade safety: preserve data, SQLite, origin, browser profile, localStorage preferences, non-infrastructure IndexedDB records and raster caches.
- 0.6-13 — Package integrity: verify required files, ZIP integrity and SHA-256; exclude user data and runtime debris.
- 0.6-14 — Evidence report: distinguish automated tests, live-provider checks, unverified requirements and user acceptance still pending.
