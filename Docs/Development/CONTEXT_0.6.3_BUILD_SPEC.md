# Context 0.6.3 — Build specification

## Scope
Correct the 0.6.2 Situation Map startup and synchronization failure path, and compact the Visible Dashboard Windows manager. Do not reopen feature-complete non-map pages beyond regression tests. Do not add infrastructure acquisition or controls.

## Diagnosed 0.6.2 defects
1. \`initMap()\` awaited a separate OpenFreeMap style fetch before constructing MapLibre. A pending fetch left \`state.map.instance\` unset; style selection returned early and Sync Now skipped map-resource preparation.
2. Sync Now silently skipped all map preparation when the map instance/style was unavailable, then still showed a generic completion toast.
3. Sync Now had text-only status and no actual progress element.
4. Visible Dashboard Windows groups were vertical grids, consuming unnecessary height.

## Required changes
- Construct the MapLibre instance immediately using the selected provider style URL; do not block map creation on a separate style fetch.
- Route OpenFreeMap Style, Source, Tile, Glyphs, SpriteImage and SpriteJSON requests through the existing persistent cache protocol.
- Keep style-catalog inspection bounded by a 12-second request timeout and retain valid stale cached styles.
- Style switching must use the provider style URL through MapLibre's request pipeline, retain camera state and keep the existing serialised transition guard.
- Detect unsupported WebGL 2 and MapLibre constructor failures explicitly.
- Record map resource errors in a bounded diagnostic buffer and expose them through map debug state; surface the first post-load resource failure to the user.
- Add a real progress bar to Sync Now. Show stage, percentage, details and counts while feeds, styles, vector tiles and raster overlays are processed.
- Wait a bounded period for base map style readiness. If not ready, report map-resource preparation as skipped/failed explicitly; never report generic success implying map resources were synchronised.
- Horizontal, wrapping controls for Operational Tools and Event Reports group/child visibility. Preserve existing group and child preference semantics.
- Keep cache database \`context-local-cache-v1\`, object store \`datasets\`, origin \`http://127.0.0.1:8787\`, user profile and existing geographic/raster cache. No cache clear or schema replacement.
- Keep \`main\` unchanged until user acceptance.

## Validation
- Delayed style-response browser test proves MapLibre instance exists before style network response.
- Browser tests cover style changes, group/child visibility, horizontal layout, sync progress element and existing map/dashboard interactions.
- Python static tests verify non-blocking initialisation, style resource caching, honest sync skip reporting and version identity.
- Edge and Chromium acceptance, full Python regression suite, provider smoke checks and candidate ZIP integrity.
