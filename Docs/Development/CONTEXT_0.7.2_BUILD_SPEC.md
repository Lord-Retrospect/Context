# Context 0.7.2 — Approved build specification

Status: approved by the user; implementation complete; automated validation passed; user acceptance pending.

## Starting point and release controls
- Repository: Lord-Retrospect/Context.
- Source branch: context-0.7.1-dev.
- Development branch: context-0.7.2-dev.
- Preserve main and context-0.7.1-dev. Do not merge before user acceptance.
- Retain local data, SQLite database, browser origin, IndexedDB caches, geographic/raster caches, and deferred infrastructure cache records.

## Dashboard layout
- Default desktop grid: Map 9/12 columns; Map Configuration 3/12 columns immediately to its right.
- Map controls use the full available grid cell, not a restrictive 250px maximum width.
- Reset order: Map, Map Configuration, Data Synchronisation, Operational Tools, Event Reports.
- Dashboard widgets stretch to their cells; dense auto-placement fills available space.
- Responsive breakpoints stack the map and controls when the viewport is too narrow.
- Orientation labels: Flat; Globe Projection.

## Markers and clusters
- Preserve the exact approved Map Layers Icon Legend artwork at Source/App/assets/context-map-icons.png.
- Individual objects use icon-only approved artwork.
- Cluster circle interior is transparent; the outline uses the category's approved colour; the approved category icon and numeric count remain visible.
- Separate cluster sources are mandatory for earthquake, conflict, weather, wildfire, volcano, flood, natural-event-other, commercial aircraft, private/general aircraft, military aircraft, unknown aircraft, satellite and space station.
- Do not combine different event categories or aircraft classifications in one cluster.
- Co-located categories remain independently selectable.

## Zoom-dependent icon detail
- Increase approved individual icon size progressively with map zoom.
- Preserve the approved artwork; do not substitute approximations.
- Cluster icon and count remain legible at global, regional and local zooms.

## Aircraft
- Use zoom-aware viewport sampling: 3x3 at global zoom, 2x2 at intermediate zoom and one query at closer zoom.
- Each ADS-B query remains bounded to 250 nautical miles.
- Batch requests, deduplicate aircraft by stable identity and merge fresh records with previously successful positions.
- Retain positions for up to three minutes during coverage changes or provider failures.
- Queue a new viewport refresh if the map moves while a previous request is still running.
- Keep aircraft classes separate in cluster sources.
- Distinguish fresh provider-returned counts from retained plotted markers.
- Do not claim complete worldwide ADS-B coverage.

## Satellite imagery
- Use NASA GIBS WMTS GoogleMapsCompatible_Level9 JPEG tiles with a date-specific VIIRS product path; fall back to the WMTS default time or Blue Marble GoogleMapsCompatible_Level8 imagery if recent VIIRS tiles are unavailable.
- Probe actual imagery tiles over a recent-date fallback window and prefetch the current viewport centre tile into the persistent cache.
- Validate JPEG MIME type before caching.
- Preserve existing cache records and NASA attribution.
- Satellite imagery remains a basemap; terrain shading and GEBCO remain separate overlays.

## Verification — passed
- Microsoft Edge and Chromium browser acceptance passed.
- 75 Python acceptance/regression tests passed.
- Category-specific cluster rendering, click-through, dashboard geometry and aircraft zoom-retention tests passed.
- Satellite.js OMM/SGP4 propagation passed.
- 13 of 14 map-provider smoke checks passed. NASA GIBS default-date VIIRS WMTS and Terrain RGB passed; the GEBCO WMS request returned connection refused from the GitHub runner and remains unverified from the user's network.
- NASA GIBS WMTS default-date VIIRS tile returned a valid JPEG during live verification; Blue Marble is retained as secondary fallback.
- ZIP integrity, required-file checks and SHA-256 generation passed.
- Live provider checks remain best-effort snapshots, not guarantees of availability from the user's network.
