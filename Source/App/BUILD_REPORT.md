# Context 0.7.2 — Build report

Status: implementation complete; automated validation passed; user acceptance pending.

## Approved changes

### Situation Map layout
- Default desktop layout places Global Activity first at 9/12 columns and Map Configuration at the rightmost 3/12 columns.
- Map Configuration fills its grid cell rather than being capped at 250 px; the map fills the remaining width.
- Reset layout order is Map, Map Configuration, Data Synchronisation, Operational Tools and Event Reports.
- Dashboard widgets stretch to their cells; dense grid auto-placement and responsive breakpoints avoid artificial gaps and stack the map and controls when needed.
- Orientation labels are Flat and Globe Projection.

### Category-specific clusters
- Separate cluster sources are defined for earthquakes, conflicts, weather alerts, wildfire, volcano, flood, other natural events, commercial aircraft, private/general aircraft, military aircraft, unknown aircraft, satellites and space stations.
- Cluster interiors are transparent; outlines use category colours.
- The exact approved icon atlas is used for individual markers and cluster icons; numerical counts are rendered separately.
- Individual markers remain icon-only. Mixed-category cluster artwork is no longer generated or used.

### Zoom-dependent icons
- Individual event and asset icons progressively increase in size with zoom using the supplied approved artwork.
- Cluster icons and counts retain a legible scale.

### Aircraft coverage
- Zoom-aware viewport sampling uses a 3x3 plan at global zoom, 2x2 at intermediate zoom and one area at closer zooms.
- Each ADS-B request remains bounded to 250 nautical miles and requests are batched.
- Results are deduplicated and merged with recent successful positions; retained records expire after three minutes.
- Provider failures do not erase retained positions. Map movement during an active query queues a follow-up refresh.
- Data-page status distinguishes fresh provider-returned positions from retained markers still plotted.

### NASA satellite imagery
- Satellite imagery uses date-specific NASA GIBS WMTS GoogleMapsCompatible_Level9 JPEG tiles rather than WMS GetMap requests.
- Availability probing checks an actual date-specific WMTS tile and validates JPEG response content. The current viewport centre tile is explicitly prefetched into the persistent tile cache when the satellite basemap is enabled.
- Existing IndexedDB tile cache records and cache policy are retained.

## Preservation
- The 0.7.1 development branch and main remain unchanged.
- Existing IndexedDB context-local-cache-v1 / datasets records, browser origin, local database, user preferences, geographic and raster caches, and deferred infrastructure cache records are preserved.
- No destructive cache migration, full-world sync or infrastructure acquisition is introduced.
- Local data and SQLite files remain excluded from the release archive.

## Validation — passed
- Microsoft Edge map/layer browser acceptance: passed.
- Chromium map/layer browser acceptance: passed.
- Python acceptance and regression suite: 75 tests passed.
- Satellite.js OMM/SGP4 propagation: passed.
- Live map-provider smoke checks: 13 passed, 1 failed. The GEBCO WMS request returned connection refused from the GitHub runner; this does not establish that GEBCO is unavailable from the user's network.
- NASA GIBS WMTS: date-specific VIIRS tiles were unavailable during the check; the WMTS default-date VIIRS tile returned a valid JPEG (10,229 bytes) and passed. Blue Marble remains a secondary fallback. Terrain RGB passed.
- ZIP integrity and required-file inventory: passed.
- SHA-256: `2bf176a30cd108361d483d7a4a2710c89caaec7ae84f0c246016043112c7801f`.

## Known limitations
- ADS-B provider coverage is community-receiver coverage, not guaranteed worldwide coverage. The viewport sampling plan uses a bounded number of requests and does not claim complete global aircraft coverage.
- Natural-event subtype separation depends on source metadata. Unspecified natural events use the Natural Event category.
- NASA imagery is constrained by product availability and the WMTS product's maximum zoom level.
- Live public-provider checks are best-effort; final operation must be checked on the user's network.
- Road-shield filter warnings carried forward from 0.7.1 remain a live style-expression inspection item.

This is a validation candidate, not a final release. User acceptance remains pending.
