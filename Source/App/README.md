# Context 0.5.1 — OSINT

## Windows launch
1. Extract the complete `Context_0.5.1` folder.
2. Copy your existing installation's `data` directory into the new folder before first launch. Merge only if needed; do not overwrite your existing SQLite database or other user data with package contents.
3. Run `START.bat`.
4. Keep the terminal open while using Context.
5. Stop the local server with Ctrl+C.

The application uses `http://127.0.0.1:8787`. Keep the same Edge browser profile and origin to retain the geographic IndexedDB cache. Preserve the existing `data` directory, SQLite records, browser storage and saved layer selections. The 0.5.1 update adds a separate saved sub-window layout record and does not require clearing the browser cache. Do not clear site data or initiate a full-world synchronisation during an upgrade.

## 0.5.1 core MVP validation candidate

This candidate is intentionally scoped to the first core-MVP acceptance stage:

- Active feeds: earthquakes, natural events, conflict records, global weather alerts, aircraft and tracked orbital objects.
- Point Weather remains available.
- The Space Station Finder station catalogue loads independently of the visual satellite catalogue. Visual satellite data is requested only when the tracked-satellite layer is enabled.
- Energy, communications and transport infrastructure acquisition is **deferred** in this candidate. Infrastructure controls remain visible but are labelled DEFERRED and disabled. Automatic, scheduled, manual and internal infrastructure data loaders are gated off; this candidate sends no Overpass infrastructure requests.
- Existing infrastructure cache records and saved layer selections are retained. Do not delete them or clear browser storage. Deferred layers will be reintroduced incrementally after core-MVP acceptance.
- This is a validation candidate for user testing, not the final accepted 0.5.1 release. Do not initiate a full-world sync.



## 0.4.4 changes
- Added a determinate Data Synchronisation progress bar with category/tile status, percentage and a live estimated remaining time based on observed processing rate. Completion and failure summaries are retained in local browser storage.
- Kept geographic infrastructure data in the browser's IndexedDB cache. Cached tile data is displayed while a refresh runs. A tile is replaced only after a valid new response is received; failed or interrupted requests leave the previous cached tile intact. Successful refreshes compare returned feature collections with the previous cached collection before recording whether the tile changed.
- Synchronisation now tracks progress at the individual category/tile level. The progress total is based on the current visible map viewport and the infrastructure categories being checked.
- Collapsed all map layer groups by default. Retained the existing groups and renamed Energy to Energy Infrastructure and Internet & telecommunications to Comms Infrastructure; Transport assets is now Transport Infrastructure.
- Reworked the Situation Map default layout: Data Synchronisation above the map; map and map controls side-by-side; Space Station Finder on the left and Weather Search on the right, with the four event panels arranged centrally in a two-by-two grid.
- Removed the standalone Space & Air navigation page. Aircraft and orbital data controls remain available from Situation Map; the old page markup is retained hidden to preserve existing event bindings.
- Standardised map layer control typography and sizing.
- Added point hover tooltips to Market Terminal historical price graphs, showing observation date/time, close, high, low and volume.
- Improved order-book handling: expose exchange subscription errors, distinguish an empty snapshot from a missing snapshot, and fall back to Coinbase REST order-book retrieval after a WebSocket snapshot timeout. The REST fallback refreshes periodically while the WebSocket snapshot is unavailable.
- Updated all release labels and the local server health/version response to 0.4.4.
- Removed any stale Selected Location dashboard panel at startup; internal map coordinate context remains hidden for map operations.

## Geographic coverage and synchronisation limits
Infrastructure data is retrieved from public Overpass instances for the geographic 18° × 12° tiles intersecting the visible MapLibre viewport. The cache is regional, not a pre-downloaded worldwide infrastructure database. Public endpoints may impose rate limits, timeouts and uneven coverage. The progress bar measures completed tile/category requests; ETA is an estimate based on the observed rate and may change as providers respond. A successful empty tile can be legitimate.

Overpass does not provide a general-purpose incremental change feed for these viewport queries. A forced refresh therefore revalidates the visible tile/category datasets by querying the provider, compares the returned collection with the cached version, and atomically replaces the cached tile only after a valid response. It does not clear the existing cache first. Unchanged responses remain logically unchanged; this is not a delta-only network transfer.

## Currency market data
The Currency terminal reads public Coinbase exchange data for selected USD trading pairs. Context is read-only and does not place or manage trades. Order-book snapshots and updates depend on the public Coinbase WebSocket service and product/channel availability. Historical candles, intervals and volume depend on Coinbase endpoint availability, listing history and public endpoint limits.

## Verification boundaries
Local Python/JavaScript syntax, HTML structure, unique IDs, local server routes, version endpoint and ZIP integrity are checked during packaging. Live public Overpass responses, actual synchronisation duration, live Coinbase WebSocket/order-book delivery, and full Windows/Edge visual interactions require testing on the target computer.


## 0.4.5 changes
- Reordered the eight workspace pages: Situation Map, World Statistics, Country Profiles, Domain Query, Commodities, Currency, News and Data.
- Reordered map layer groups to Events, Aircraft & Space, Energy Infrastructure, Comms Infrastructure and Transport Infrastructure.
- Changed the Situation Map to separate its four count-only event counters from the four detailed event-report panels. The station finder and point-weather search remain at opposite ends of the operational-tools row.
- Geographic infrastructure synchronisation now queues only missing, failed or expired tile/layer checks. Successful cached checks are retained and skipped, regardless of age; retries do not redownload successful tiles. The public Overpass queries used for these infrastructure categories have no general delta feed, so the scheduled check does not trigger a full re-download. Failed checks remain inspectable and are retained across map pans.
- A selective missing/failed-record check runs on a 24-hour schedule while the application remains open. The browser cache is preserved across upgrades and map view changes when the same Edge profile and `http://127.0.0.1:8787` origin are retained.
- Satellite imagery (NASA GIBS), terrain elevation (Mapzen Terrain Tiles on AWS) and GEBCO bathymetry/elevation tiles are stored in the existing IndexedDB cache. NASA imagery uses date-keyed URLs and a 24-hour local freshness window; terrain and GEBCO tiles use 30-day local freshness windows. Expired tiles are revalidated from the provider and are not served as valid cache hits after expiry. HTTP `max-age` / `Expires` headers can shorten the local window, and `no-store` / `no-cache` responses are not persisted. Attribution is retained.
- Data diagnostics report cache payload size, browser-origin storage estimate, tile counts, features by category, last successful and attempted synchronisation, failed checks and storage by dataset/provider.
- Commodity bulk downloads display a remaining-time estimate when the source provides a content length.
- World Bank indicator requests use an independent single-indicator request without forcing a source/date filter, with explicit WDI source 2 fallback if the default request fails. This is intended to distinguish provider request errors from genuinely empty observations; live provider verification is required on the target installation.

## Cache policy note
The 24-hour and 30-day periods are Context's local freshness/revalidation settings, not claims that NASA, GEBCO or AWS require those exact expiry periods. Provider terms, attribution and dataset versioning remain controlling. NASA GIBS imagery is time-keyed; GEBCO's `latest` WMS layer is periodically revalidated; the Mapzen terrain dataset may be updated through community feedback. No map cache is redistributed by Context.


## Context 0.5.1 corrective build

This release is the corrective implementation of the 0.5 scope. The controlling requirements and verification evidence are in `Docs/Development/CONTEXT_0.5.1_CORRECTION_REGISTER.md` and `BUILD_REPORT.md`.

- Navigation order: Situation Map, Domain Query, Commodities, Currency, Statistics, News, Data.
- Statistics consolidates World Statistics and Country Profiles. The country selector controls all displayed indicators and charts.
- CO₂ emissions per capita uses Global Carbon Budget 2026 data from Our World in Data; the per-capita denominator uses OWID population estimates, with 2024 onward based on UN projections. Total energy use is a clearly labelled derived estimate calculated from same-year IEA-sourced energy use per capita and World Bank population; it is not presented as a direct World Bank observation.
- Situation Map layer groups are Events, Aircraft & Space, Energy Infrastructure, Comms Infrastructure and Transport Infrastructure; groups start collapsed while saved layer selections are retained.
- The standalone Space & Air page is removed. Station finding, orbital objects and aircraft query controls are on Situation Map.
- Infrastructure sync is limited to enabled layers and a single two-worker browser queue. The server applies per-provider concurrency limits, cooldowns, bounded retry/backoff, and selective geographic subdivision for oversized responses. Failed, malformed, truncated and valid-empty responses are distinguished.
- Sync reports per-layer received upstream bytes, provider-declared response bytes, processed GeoJSON size, cached payload estimates, feature counts, provider and tile progress. ETA remains unknown until there is sufficient measured size and throughput.
- Valid existing IndexedDB cache records and raster imagery/terrain/bathymetry tiles are retained. Installation does not require a cache reset or a full sync.
- CelesTrak station and visual-object catalogues are requested separately and retained in a persistent local cache. GP OMM CSV records are converted to numeric OMM JSON objects for satellite.js `json2satrec` and SGP4 propagation. The station finder can load without downloading the full visual catalogue; legacy incomplete OMM cache entries are not reused.
- MapLibre 6.23.0 stylesheet and its required SVG controls are locally hosted with the upstream licence included.
- Currency market sockets are suspended on pagehide and resumed when the Currency view becomes active again.

See `BUILD_REPORT.md` for the exact automated and runtime verification status. A static check is not a substitute for live provider or Windows/Edge interaction testing.
