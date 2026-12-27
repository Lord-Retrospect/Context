# Context --- Consolidated Changelog

This is an evidence-limited chronology. Earlier releases are not to be
invented; complete history is to be reconciled against the user's
consolidated historical archive.

## 0.0.1--0.4.0

Project history confirmed by user, but detailed release deltas have not
yet been reconstructed from original source archives and first long
conversation. Pending historical archive review.

## 0.4.1

Prior project notes record: - Regional zoom-independent infrastructure
cache. - Draggable/resizable dashboard with map and synchronisation
first. - Domain Query save/reopen/delete replaced Caseboard. - Exchange
prices plus Blockstream recent Bitcoin blocks replaced mempool
overview. - Uganda/GDACS/NOAA alerts. - Exact user-supplied logo
preserved. - Removed LeoLabs link and mempool overview. - Local
compile/syntax/routes/save checks reportedly passed. - Live
infrastructure, MapLibre performance, weather/aircraft/block retrieval
unverified.

## 0.4.2

Built from 0.4.1. - Shared map navigation for Domain Query nameserver
locations and Space Station Finder. - Typed Point Weather search using
Open-Meteo geocoding and map-centre forecasts. - Map Centre coordinates,
zoom and reverse place context. - Permanently visible Map Controls,
collapsible groups and map/control side-by-side layout. - Layout
migration retained other saved widget settings. - Currency market-pair
selector, Coinbase ticker, historical price/volume chart, intervals,
recent trades and bid/ask order book. - All-time historical candle
retrieval paginated and bounded to 20 API windows. - Sync diagnostics
separated geographic infrastructure cache from event feeds. - Preserved
existing Space and Air, Global News, Country Profiles, Market Statistics
and Commodity features. - Local Python/JS/HTML/route checks reportedly
passed; live providers and full browser tests unverified.

## 0.4.3

Built from 0.4.2. - Fixed repeated Domain Query map navigation using
immutable target coordinates, cancellation of superseded navigation, map
resize and independent destination application. - Removed Selected
Location dashboard window while retaining internal context fields. -
Currency chart gained TIME and PRICE axes, currency label, adaptive time
ticks, gridlines and separate volume. - Infrastructure retrieval
expanded to all geographic 18° × 12° tiles intersecting visible map
bounds. - Bounded parallel workers, IndexedDB tile cache, merge for
rendering and cross-zoom reuse. - Sync reports visible viewport coverage
per layer. - Public Overpass limits/timeouts and uneven geographic
coverage remained. - Local structural checks reportedly passed; live
provider throughput and full Edge tests unverified.

## 0.4.4

-   Used as the source baseline for 0.4.5.
-   Source ZIP SHA-256 recorded by 0.4.5 report:
    `c30d143d87b15a9e6020aa5ad3a9e97e3921afbeb94e096e3608030a9e3eb075`.
-   Full 0.4.4 feature delta pending archive/source inspection.

## 0.4.5

Built from the user's existing 0.4.4 ZIP. - Navigation reordered to
eight pages: Situation Map, World Statistics, Country Profiles, Domain
Query, Commodities, Currency, News, Data. - Renamed Global News to News
and Data Sources to Data. - Map groups reordered; first launch collapses
groups while preserving layer selection. - Situation Map dashboard
reorganised: sync top, map/control side-by-side, operational tools
below, reports lower. - Selective infrastructure retry of
missing/failed/expired records; valid cache retained and skipped. -
Valid GeoJSON FeatureCollection required before cache replacement;
failed refresh preserves old record. - Persistent raster cache for NASA
GIBS, Mapzen Terrain Tiles and GEBCO 2026 in existing IndexedDB store. -
Added provider/version/MIME/size/source/stored/expiry metadata and cache
diagnostics. - EIA bulk-download ETA when content length is known. -
World Bank single-indicator retrieval and WDI source 2 fallback. - Build
report says Python/JS/HTML/navigation/local HTTP/mock fallback/ZIP
checks passed. - User later reported sync remained impractically slow
and several defects remained.

## 0.5 --- authorised, not yet built

Planned changes: - Navigation consolidation and Statistics page merge. -
Statistics country-selection binding and World Bank indicator fixes. -
Situation Map movable/resizable windows. - Fix `infraMoveTimer` runtime
exception. - Optimise selective geographic sync without clearing or
re-downloading valid cache. - Improve provider-specific
retry/backoff/cooldown and diagnostics. - Maintain raster cache and data
preservation. - Commodity ETA on every applicable progress bar. - Fix
Currency FX HTTP 400 and investigate WebSocket BFCache lifecycle. -
Preserve all accepted existing functionality.


## 0.6 — Core MVP validation build (in progress)

- Carries forward the accepted 0.5.1 corrective functionality.
- Reduces Situation Map layer controls to Events and Aircraft & Space only.
- Removes all infrastructure groups and individual infrastructure selectors from the 0.6 user interface.
- Adds a one-time selective migration that removes known infrastructure vector-cache records and resets saved infrastructure selections to off.
- Preserves unrelated datasets, NASA GIBS, terrain and GEBCO raster cache records, application data, SQLite, browser origin/profile and user layout preferences.
- Keeps infrastructure acquisition disabled while preserving its implementation for later incremental reintroduction.
- Retains the persistent map visibility footer and core map/weather/orbital functions.
- Build and validation remain in progress; no user-test candidate is declared ready until automated and archive checks pass.

## 0.6.5 — Map-style cache correction (validation candidate)

- Corrects the font-stack normalisation defect that wrote booleans into MapLibre `text-font` arrays.
- Normalises fresh style JSON, cached protocol style JSON and dedicated cached style definitions.
- Repairs poisoned legacy style records on read without clearing the geographic or raster cache.
- Adds a browser regression that injects the 0.6.4 malformed cache value and verifies repair after reload.
- Preserves the local origin, IndexedDB database/store, unrelated cache records and deferred infrastructure boundary.
- Candidate remains subject to automated validation and user acceptance.

## 0.8.1 — imagery, icon legend and responsiveness correction

- Replaced guessed rolling seven-day NASA VIIRS date probes with WMTS DescribeDomains temporal availability lookup.
- Selects available dates from the provider's published time domain and probes the current map-centre tile.
- Added per-tile Blue Marble fallback when an individual VIIRS tile returns HTTP 404; records bounded diagnostics for each fallback.
- Added exact approved icon atlas indicators beside aircraft classes, satellite/space-station subtype options, and earthquake, natural-event, conflict and weather layer controls.
- Coalesces repeated map render requests per animation frame.
- Deduplicates approved icon resolution by icon kind instead of by individual feature.
- Avoids writing pinned-object snapshots to localStorage when unchanged.
- Makes projection pitch adjustment immediate rather than adding a separate 350ms animation.
- Retains 0.8.0 behaviour, caches and deferred infrastructure acquisition.
- Automated and browser validation pending; user acceptance pending.


## 0.8.7 — development candidate

- Added the Events workspace between Statistics and News; earthquake, natural-event and weather-alert report panels move out of Situation Map. Conflict reports and map event markers/layers remain on Situation Map.
- Added Ports, Energy Infrastructure and Comms Infrastructure layer taxonomy using the user-approved order.
- Added local GeoJSON/CSV infrastructure import and provenance metadata. New infrastructure layers use local files only; legacy third-party acquisition remains disabled. Repeated regional imports merge using stable source identifiers; unreadable existing files are not overwritten. Imports are stored under the local data directory and excluded from distributable packages.
- Added import diagnostics for dataset age, large files/feature counts and missing explicit stored-resource attributes.
- Added visible active tracking status and a stop-tracking action; Reset View clears the active tracking target.
- Made English the default map-label language and scheduled label application after map style readiness.
- Removed workspace numbering and updated navigation glyphs.
- Moved parent layer checkboxes outside disclosure summaries to correct the interactive-descendant accessibility defect.
- Tightened map/panel headers and responsive layouts.
- Automated validation, live-provider checks, package integrity and user acceptance remain pending.


## 0.8.8 — development candidate

- Re-enabled bounded viewport-based infrastructure acquisition and added server-side mappings for the approved 23 new Ports, Energy and Comms layer identifiers.
- Retained local infrastructure imports and existing cache records.
- Added map-language reapplication after style readiness and corrected map-control sizing/alignment.
- Consolidated Events into one filtered stream and added newest-first conflict records, location grouping and first-seen notifications.
- Unified dark Context styling for selection detail panels.
- Replacement logo and map icon catalogue remain pending binary asset integration; existing assets are retained in this candidate.
- Automated validation passed in run 52064370755; user acceptance pending. Replacement logo and icon catalogue remain outstanding.
