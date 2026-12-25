# Context 0.7.0 — map reliability and control separation

Status: approved implementation scope; candidate validation required; user acceptance pending.

## User-approved behaviour

- Map style, map orientation and map overlay are separate controls.
- A single basemap style is active at a time.
- A single orientation mode is active at a time: Default (flat), 3D Buildings or Globe Projection.
- A single overlay is active at a time: None, Satellite Imagery, Terrain Shading or GEBCO Depth/Elevation. The UI does not offer simultaneous overlays until compatibility is proven.
- Pan and Radius remain map interaction tools, independent of the three configuration controls.
- Aircraft and orbital objects remain visible independently of basemap, orientation and overlay selection.

## Map styles

The distinct OpenFreeMap styles used by this build are Dark, Standard (Liberty), Bright, Light (Positron) and Field (Fiord). The former Topographical entry was a Bright-style alias that forcibly enabled terrain; it was not a distinct topographic basemap. It is removed from the style list rather than presented as a separate style. Terrain shading is now an independent overlay.

## Orientation

- Default uses Mercator projection and restores the non-3D camera pitch.
- 3D Buildings uses the selected vector basemap, adds building extrusion when the style source provides compatible building features, and raises the camera pitch. It is not a basemap style.
- Globe Projection uses globe projection and is mutually exclusive with 3D Buildings.
- Changing basemap style retains the selected orientation and camera state.

## Overlays

- Satellite imagery uses NASA GIBS and preserves existing tile caching and date selection.
- Terrain shading uses a hillshade layer only; it does not call `setTerrain()` or alter camera orientation.
- Depth/Elevation uses GEBCO.
- The selector is exclusive. Selecting one overlay removes the previous overlay's map layer/source before adding the new one, including while raster tiles from the previous overlay are still loading. Overlay updates use the current style definition rather than waiting for every source tile to finish. Existing cached raster tiles remain intact.
- Map layer installation now distinguishes a loaded style definition from completion of every tile request. Event, aircraft, orbital and overlay layers can be installed/reinstalled while vector or raster tiles are still loading; they no longer wait for the entire map resource set to become idle.
- Legacy saved overlay booleans are migrated to one selection in priority order: Satellite Imagery, Terrain Shading, GEBCO, then None. This is a one-time preference migration only; it does not clear cache records.

## Event clusters and individual records

- Event clusters remain clustered at smaller scales and break into individual records at closer zooms (cluster maximum zoom 6).
- Individual event dots and icons remain visible at close zoom, including in dense areas; symbol placement no longer suppresses all colliding event icons.
- Both the cluster circle and its count label accept clicks.
- Cluster popup provides category breakdown, geographic range, magnitude/severity/time summaries and a selectable list of individual records. Selecting a record opens its event detail/report dialog.
- Cluster hit-testing is handled once at map level for both the circle and count label. Leaf retrieval supports MapLibre's Promise-returning `getClusterLeaves()` API, with a callback fallback for older builds. The prior callback-only path did not complete under the pinned MapLibre acceptance run, which left the click without a popup.
- Cluster record-button handlers are bound directly after the popup is inserted into the document; they do not depend on the popup `open` event.

## Aircraft

- Keep the current provider-aware refresh/backoff behaviour and the periodic update loop.
- Record the last successful query area. After a meaningful map-centre change, debounce and refresh the aircraft query for the new area.
- Preserve the last successful aircraft positions on transient local API/provider failure; report errors and last update state instead of silently clearing the layer.
- The 30-second normal refresh interval remains subject to provider availability and rate limits. The app does not fabricate/interpolate aircraft positions.

## Orbital objects

- Bundle Satellite.js 7.2.0 locally in the build artifact. Runtime satellite propagation must not require jsDelivr or another external module CDN.
- Keep station and visual satellite catalogues separate. The station finder remains independent; visual catalogue loading follows the visual satellite layer.
- Retain the existing SGP4 propagation and 7-second position recalculation cadence.

## Console evidence incorporated

- OpenFreeMap glyph requests using `Open Sans Bold,Arial Unicode MS Bold` returned HTTP 404. Custom cluster-count labels now use a supported Noto Sans Regular stack and plain numeric text, avoiding custom emoji glyph requests from the cluster label layers.
- Some Noto Sans glyph requests returned `ERR_CONNECTION_CLOSED`; these are network transport failures, not proof of a map-code exception. The build records resource failures and must be tested on the user's Edge/network.
- `GET http://127.0.0.1:8787/api/aircraft ... ERR_CONNECTION_REFUSED` means the local Context API was not accepting the request at that time. It does not establish an ADS-B provider failure. The server must be running and reachable for aircraft data requests.
- The style warning `highway-shield-us-interstate` filter received `null` where a number was expected. It is a provider-style warning, distinct from the application runtime errors; it remains monitored during live style checks.

## Cache and data preservation

- Preserve IndexedDB `context-local-cache-v1` / `datasets`, valid geographic and raster cache entries, localStorage preferences, SQLite data, the `data` directory, browser origin `http://127.0.0.1:8787`, and the existing Edge profile.
- No `indexedDB.deleteDatabase`, full cache clear, forced full-world sync or infrastructure acquisition.
- Keep infrastructure UI/acquisition deferred as in the core MVP.

## Acceptance gates

1. JavaScript/Python syntax and existing Python regression suite.
2. Satellite OMM/SGP4 calculation using the pinned 7.2.0 package.
3. Microsoft Edge and Chromium browser acceptance.
4. All five basemap styles switch without losing the selected orientation or overlay state.
5. All three orientation modes transition correctly; 3D pitch is restored when leaving Buildings.
6. All four overlay selector states work; exactly zero or one overlay layer is active at any time.
7. Event cluster circle and count label both open a popup; individual event records can be selected; close zoom shows individual event markers.
8. Aircraft fixture loads, refreshes after area changes and remains represented during transient failures; live provider checks are reported separately.
9. Station and visual satellite fixtures propagate using the local module, with no satellite.js CDN request.
10. Existing style/tile cache reuse and poisoned-style-cache repair pass without clearing IndexedDB.
11. ZIP integrity, required files, package version and SHA-256 verification.
12. Live Edge verification of map styles, overlays, 3D buildings and Globe Projection remains a user acceptance step; automated fixtures do not prove external provider availability on the user's network.

## Versioning and branch policy

This build is 0.7.0. Subsequent iterative candidates are 0.7.1, 0.7.2 and so on. Development remains on `context-0.7.0-dev`; `main` remains unchanged until the user accepts a milestone and explicitly authorises a merge/new branch.
