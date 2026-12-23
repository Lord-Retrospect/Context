# Context 0.5 --- Authorised Implementation Brief

**Status:** Authorised scope; implementation must wait until actual
source archive bytes are accessible and verified.\
**Baseline:** Context 0.4.5.\
**Release:** Context 0.5 (do not label as 0.4.6).

## 1. Source and preservation gate

1.  Obtain actual source bytes for the user's consolidated historical
    archive, which will include all historical builds and 0.4.5.
2.  Identify the exact 0.4.5 archive within it.
3.  Recompute SHA-256 from the actual ZIP bytes and compare with the
    Library sidecar:
    `3974c619b5bc30d90cdbe50fc2aa25ea8769ac408615cca6bd0408462263dd15`.
4.  If it differs, report the discrepancy and establish which archive is
    the intended source. Do not silently overwrite the recorded
    checksum.
5.  Inspect source tree, dependencies, database schema, IndexedDB stores
    and migration code.
6.  Preserve `data`/SQLite and browser IndexedDB/localStorage. Never
    clear cache or change origin.
7.  Do not start a new full geographic synchronisation as a build or
    migration step.

## 2. Navigation and Statistics consolidation

Set navigation order exactly: 1. Situation Map 2. Domain Query 3.
Commodities 4. Currency 5. Statistics 6. News 7. Data

-   Rename World Statistics to Statistics.
-   Remove Country Profiles as a separate page and merge useful
    functionality into Statistics.
-   Update numbering, labels, headings, breadcrumbs and internal page
    references.
-   Preserve existing useful indicators and functionality.
-   Country selector must be the single state source for all Statistics
    metrics and graphs, including World.
-   Correct the bug where graph displayed Afghanistan regardless of
    selection.
-   Resolve CO₂ emissions per capita.
-   Resolve energy use and energy use per capita returning "No published
    value" for every selection.
-   Inspect the reported World Bank indicator ID 120 invalid-parameter
    error.
-   Inspect actual request parameters, indicator IDs, country codes,
    source IDs, dates and response parsing.
-   Test live World Bank endpoints; mocked fallback test is
    insufficient.
-   Keep valid empty observation distinct from request failure.
-   Add graph hover details and meaningful X/Y axes, units and period
    labels.

## 3. Situation Map dashboard windows

Preserve the accepted default layout: - Data Synchronisation top. - Map
and Map Controls side-by-side. - Operational tools row below. - Space
Station Finder and Point Weather at opposite ends. - Four count-only
counters between: earthquakes, natural events, conflict records, global
weather alerts. - Detailed event report panels below.

Make all relevant windows movable and resizable: - Four counters. -
Space Station Finder. - Earthquake report. - Natural Events report. -
Global Weather Events report. - Conflict Records report.

Known defect: Conflict Records detailed report resizes; other three
detailed reports do not. Ensure consistent resize behaviour.

Preserve accepted default positions and any customised
position/dimension persistence. Do not regress layout or cause overlap.

## 4. Map Controls

Required group order: 1. Events 2. Aircraft & Space 3. Transport
Infrastructure 4. Energy Infrastructure 5. Comms Infrastructure

-   Rename Energy to Energy Infrastructure.
-   Rename Internet & Telecoms Infrastructure to Comms Infrastructure.
-   All groups collapsed by default.
-   Expand reveals layer toggles.
-   Collapse must not alter layer selections.
-   Keep aircraft and orbital features in Situation Map; no separate
    Space & Air page.

## 5. Fix confirmed map runtime exception

Resolve: `Uncaught ReferenceError: infraMoveTimer is not defined` at
`app.js:421`, occurring during map camera/resize/ResizeObserver
handling.

Inspect declaration scope, listener lifecycle and intended timer
semantics. Implement the correct lifecycle rather than declaring a dummy
variable or suppressing the error.

Regression tests: - Pan. - Zoom. - Resize map. - Move/resize dashboard
windows. - Repeated view changes. - Confirm no duplicate listeners,
leaked timers or unhandled promise errors.

## 6. Geographic synchronisation performance and reliability

Separate: - Raster tile imagery. - Structured infrastructure GeoJSON. -
Event feeds. - Dynamic aircraft/position feeds.

Requirements: 1. Retain valid cached records and skip them. 2. Retry
only missing, failed, incomplete or legitimately expired records. 3.
Avoid duplicate/in-flight requests for same provider/layer/tile. 4. Use
provider-specific bounded concurrency. 5. Respect HTTP 429/502/503/504
and Retry-After. 6. Bounded exponential backoff with jitter. 7. Provider
health/cooldown after overload. 8. Split oversized geographic requests
only when response size/query complexity indicates this is appropriate.
9. Persist successful subdivisions independently. 10. Failed
subdivisions alone remain retry candidates. 11. Never replace valid
cache with malformed, truncated, HTML or invalid responses. 12.
Distinguish valid empty, failed, unavailable, expired, cached,
downloaded and validated. 13. Capture HTTP status, content type, body
length, elapsed time, provider, dataset, tile, retry count and safe
truncated response excerpt. 14. Improve promise rejection diagnostics
with operation and actual reason. 15. Progress/ETA from measured
throughput and real remaining queue; show measuring/unknown when
insufficient. 16. Static/dynamic refresh policies must be separate. 17.
Do not assume Overpass has a delta feed. 18. Preserve existing cache and
do not require a global resync.

Providers already reported overloaded: - overpass.kumi.systems:
503/504/timeouts. - overpass-api.de: 429 queue full and response-size
limit. - overpass.private.coffee: timeouts/504.

Do not claim the sync will take only minutes until measured.

## 7. Raster cache

Preserve the existing persistent raster cache for: - NASA GIBS satellite
imagery. - Mapzen Terrain Tiles. - GEBCO bathymetry/elevation.

Reuse existing IndexedDB database/store and exact cache keys. Preserve
provider cache rules, expiry, attribution and version metadata. Do not
clear or replace existing geographic cache. Verify actual cache reuse
across map views and overlay toggles.

## 8. Commodities

Add remaining-time estimate wherever a download progress bar shows
measurable transfer progress. Use content length and measured throughput
where available. Otherwise show "measuring" or "unknown", never a
fabricated ETA.

## 9. Currency

-   Fix `/api/fx-currencies` HTTP 400. Inspect exact request, query
    parameters and server response body.
-   Investigate Coinbase, Kraken and Bitfinex WebSocket BFCache
    messages. Test appropriate pagehide/pageshow suspend/reconnect
    lifecycle.
-   Preserve FX converter, exchange rates, market selector, ticker,
    historical chart, intervals, recent trades and bid/ask order book.
-   Currency market terminal remains read-only.

## 10. Regression preservation

Regression-test: - Domain Query saved query CRUD and nameserver map
navigation. - Commodities catalogue and downloads. - Currency terminal
and FX converter. - News discovery. - Data sources and diagnostics. -
Situation Map event feeds, aircraft/orbital, weather, layer toggles, map
controls and reports. - Existing SQLite records. - Existing browser
cache and layout preferences.

## 11. Build and verification

At minimum: - Python syntax compile. - JavaScript syntax check. - HTML
parse and duplicate-ID audit. - Navigation/page-ID audit. - Local HTTP
smoke tests for `/`, `/api/health`, `/api/sources`. - ZIP integrity. -
Focused tests for each changed behaviour. - Live provider tests
separately from mocks. - Browser/Edge user acceptance tests clearly
marked pending until performed.

The build report must separate: - Implemented. - Automated checks
passed. - Live provider checks passed/failed. - Not verified. - User
acceptance pending.

Do not claim SQLite/IndexedDB preservation tested unless the actual
existing user data was used.

## 12. Release packaging

-   Name output `Context_0.5.zip`.
-   Include README, DATA_SOURCES register and build report.
-   Provide SHA-256 sidecar generated from actual archive bytes.
-   Preserve source archive and prior releases.
-   Installation instructions must explicitly preserve the user's
    existing `data` directory and same browser profile/origin.
-   Do not initiate full sync after installation.
