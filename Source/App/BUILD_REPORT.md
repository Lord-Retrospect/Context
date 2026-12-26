# Context 0.7.2 — Build report

Status: implementation in progress; automated validation and user acceptance pending.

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
- Availability probing checks an actual date-specific WMTS tile and validates JPEG response content.
- Existing IndexedDB tile cache records and cache policy are retained.

## Preservation
- The 0.7.1 development branch and main remain unchanged.
- Existing IndexedDB context-local-cache-v1 / datasets records, browser origin, local database, user preferences, geographic and raster caches, and deferred infrastructure cache records are preserved.
- No destructive cache migration, full-world sync or infrastructure acquisition is introduced.
- Local data and SQLite files remain excluded from the release archive.

## Validation
- Python regression tests cover version identity, dashboard layout, cluster source separation and styling, aircraft viewport sampling and retention, WMTS configuration and cache preservation.
- Microsoft Edge and Chromium acceptance cover dashboard geometry, orientation labels, category separation, cluster click-through, aircraft query coverage and retention, map style changes, overlays and NASA tile caching.
- Satellite.js OMM/SGP4, live provider smoke checks, ZIP integrity, required-file inventory and SHA-256 verification run through GitHub Actions.

## Known limitations
- ADS-B provider coverage is community-receiver coverage, not guaranteed worldwide coverage. The viewport sampling plan uses a bounded number of requests and does not claim complete global aircraft coverage.
- Natural-event subtype separation depends on source metadata. Unspecified natural events use the Natural Event category.
- NASA imagery is constrained by product availability and the WMTS product's maximum zoom level.
- Live public-provider checks are best-effort; final operation must be checked on the user's network.
- Road-shield filter warnings carried forward from 0.7.1 remain a live style-expression inspection item.

This is a validation candidate, not a final release. User acceptance remains pending.
