# Context 0.4.5 — Build and verification report

## Source and release integrity
- Source package: the user's existing `Context_0.4.4.zip`; no duplicate 0.4.4 archive was created.
- Source SHA-256: `c30d143d87b15a9e6020aa5ad3a9e97e3921afbeb94e096e3608030a9e3eb075`.
- The source archive passed ZIP integrity testing before extraction.
- Release: Context 0.4.5.

## Implemented changes

### Workspace navigation and Situation Map
- Reordered the eight workspace pages: Situation Map, World Statistics, Country Profiles, Domain Query, Commodities, Currency, News and Data.
- Renamed Global News to News and Data Sources to Data; updated page headings, navigation numbering and breadcrumb labels.
- Reordered Map Controls groups to Events, Aircraft & Space, Energy Infrastructure, Comms Infrastructure and Transport Infrastructure.
- On first 0.4.5 launch, resets saved group expansion state so groups begin collapsed. Existing layer selections remain separate from group expansion state.
- Reworked Situation Map dashboard layout: synchronisation at top; map and map controls side-by-side; operational tools below; detailed event reports on a separate lower row.
- Space Station Finder and point-weather search occupy opposite ends of the operational-tools row. Four count-only event counters sit between them. Earthquake, natural-event, conflict and weather-alert report panels sit on the row below.
- Preserved aircraft and orbital functionality inside Situation Map; no standalone Space & Air navigation item was added.

### Selective geographic synchronisation
- Synchronisation queues missing, failed or expired infrastructure tile/layer records only.
- All valid cached infrastructure records are retained and skipped regardless of age; they are not downloaded again during retry. The existing 462 successful records from the prior incomplete run should therefore be reused if they remain present in the same IndexedDB database; missing/failed records are the retry candidates.
- Successful responses replace a tile only after a valid GeoJSON FeatureCollection is received. A failed refresh leaves the prior cached GeoJSON record intact.
- Failure identifiers and error details are persisted and inspectable. Failures outside the current viewport remain recorded while the current viewport is retried.
- A 24-hour background check is scheduled while the application remains open, but it only queues missing or failed infrastructure records. Public Overpass queries used here have no general delta feed, so the scheduled check does not re-download successful infrastructure tiles. This is not a guarantee of execution while the application or browser is closed.
- The progress bar and ETA use only the queued checks; already-valid cached checks are reported separately as retained.

### Persistent raster overlay cache
- Added persistent IndexedDB tile caching for NASA GIBS satellite imagery, Mapzen Terrain Tiles (AWS Open Data) and GEBCO 2026 WMS bathymetry/elevation.
- MapLibre raster requests for these overlays use a custom protocol handler. Successful image bytes are stored in the existing `context-local-cache-v1` / `datasets` IndexedDB store and reused for identical tile request URLs across map-view and overlay toggles.
- Cache keys include the complete source URL, including the imagery date or WMS bounding box. Provider and dataset-version metadata, MIME type, byte size, source URL, stored time and expiry are recorded.
- Local freshness windows: NASA GIBS 24 hours; Mapzen terrain 30 days; GEBCO 30 days. HTTP `max-age` / `Expires` headers shorten these windows; `no-store` / `no-cache` responses are not persisted. Expired tiles are not served as valid cache hits.
- These are Context revalidation choices, not claims that the providers mandate those exact expiry periods. Provider attribution is retained in the map and source register.
- The existing IndexedDB database and object store are reused; the upgrade does not clear geographic cache records or require a new browser origin.

### Data diagnostics
- Added cache payload size, browser-origin storage estimate, infrastructure/raster tile counts, stored features by category, last successful synchronisation, last attempted synchronisation, failed/incomplete tile checks and storage by dataset/provider.
- The payload byte count is calculated from stored records. The browser-origin usage estimate is shown separately because it includes all storage for that origin, not only Context's geographic cache.

### Other fixes
- Added remaining-time estimates to EIA bulk download progress when the server supplies a content length. If the source does not supply a total size, an ETA is not fabricated.
- Changed World Bank indicator retrieval to use independent single-indicator requests without forcing a source/date filter, with an explicit WDI source 2 fallback if the default request fails. A failed API request remains an error; a valid empty response remains a no-published-value state.
- Updated release labels, launcher title and `/api/health` version response to 0.4.5.

## Verification performed
- Python syntax compilation: PASS.
- JavaScript module syntax check (`node --check`): PASS.
- HTML parser: PASS; 182 IDs, no duplicates.
- Navigation audit: PASS; exactly eight entries in the required order.
- Local HTTP smoke test: PASS; `/` returned the application, `/api/health` returned version 0.4.5, `/api/sources` returned 28 registered sources.
- World Bank control-flow test with mocked provider responses: PASS; explicit WDI fallback was attempted after a simulated default-request failure, and valid empty observations were kept distinct from errors.
- ZIP integrity test: PASS after release packaging.

## Not verified in this build environment
- Live World Bank responses, including whether the Country Profiles CO₂ indicator now succeeds against the live provider.
- Live NASA GIBS, GEBCO and Mapzen tile responses through the MapLibre custom protocol in Edge. Provider CORS behaviour and actual cache reuse must be checked on the target computer.
- Actual preservation and compatibility of the user's existing IndexedDB records after installing 0.4.5.
- Live Overpass retry results for the user's existing 462/1050 incomplete synchronisation. The selective retry logic is implemented, but the user's browser cache and live provider responses are not available in this build environment.
- Full Windows / Edge visual, responsive and interaction testing.
- Live commodity bulk-download ETA accuracy.
- Existing SQLite records after installation.

## Installation and preservation
1. Extract `Context_0.4.5` to a new folder.
2. Copy the existing installation's entire `data` directory into the new `Context_0.4.5` folder before first launch. Do not replace the user's saved SQLite database with a clean starter database.
3. Launch `START.bat`.
4. Keep the same Edge profile and `http://127.0.0.1:8787` origin. This is required to access the existing browser IndexedDB geographic cache.
5. Do not clear Edge site data for this origin during the upgrade. If the application reports that the existing cache is missing or inaccessible, stop and investigate before initiating a new baseline download.

## Acceptance boundary
This package has passed local structural and smoke checks. It is ready for the user's 0.4.5 acceptance test, but the live provider, browser cache-preservation and Windows/Edge checks listed above remain unverified.


## Post-release startup correction

A browser startup failure was traced to a literal `\\n` sequence inserted between two top-level statements in `app.js`. This was replaced with a real line break. The complete application script was then revalidated using Node.js ES-module syntax checking (`node --check --input-type=module`), matching the module loading mode used by the dashboard. This correction addresses the reported `app.js:765` parse error; Windows/Edge runtime behaviour still requires user acceptance testing.
