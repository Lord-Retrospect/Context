# Context 0.7.0 — validation candidate build report

Status: approved 0.7.0 development candidate. Automated validation and user acceptance are pending until the build workflow completes and the user tests the package.

## Implemented scope

- Separate map style, orientation and overlay selectors. Styles and orientations are single-choice; overlays are also single-choice to avoid unverified layer composition.
- Remove the former Topographical Bright-style alias; terrain shading is a standalone hillshade overlay.
- Decouple 3D Buildings from the basemap style and Globe Projection from the basemap selector. Preserve view mode across style changes and restore camera pitch when leaving 3D Buildings.
- Make event cluster circles and count labels clickable. The cluster handler uses one map-level hit-test and Promise-based `getClusterLeaves()` retrieval (with a callback fallback); the old callback-only path did not complete in the pinned MapLibre browser acceptance run. Add category/geographic/magnitude/severity/time summaries and selectable event records. Show individual event dots/icons at closer zoom and allow overlapping symbols to remain visible.
- Trigger a debounced aircraft query after a meaningful map-area change while retaining the existing periodic refresh/backoff model.
- Replace the runtime satellite.js CDN import with a locally bundled Satellite.js 7.2.0 module in the build artifact.
- Preserve the existing browser origin, Edge profile, IndexedDB namespace and cached geographic/raster records. No full cache reset or full-world sync is introduced.

## Developer-console evidence addressed

- The OpenFreeMap `Open Sans Bold,Arial Unicode MS Bold` glyph 404s were caused by custom cluster label font stacks. Cluster labels now use numeric text and Noto Sans Regular.
- Some Noto Sans glyph requests returned `ERR_CONNECTION_CLOSED`; these are network transport failures and require verification on the user's network.
- The `/api/aircraft` `ERR_CONNECTION_REFUSED` message indicates that the local API was not accepting connections at `127.0.0.1:8787` when the request occurred. This is not evidence of an ADS-B provider outage. Keep the local server window running while using the application.
- The OpenFreeMap interstate-shield null-filter warning is recorded as a provider-style warning; it is distinct from the application runtime errors.

## Validation results

To be completed by CI after the Edge, Chromium, Python, satellite propagation and package-integrity gates pass. Live public-provider checks are reported separately and do not guarantee availability from the user's network.

## Preservation and release status

- Browser origin: `http://127.0.0.1:8787`.
- IndexedDB: `context-local-cache-v1` / `datasets`.
- Existing SQLite database, `data` directory, user preferences and unrelated cached geographic/raster tiles are retained.
- No infrastructure acquisition, no full-world sync, and no `main` update.
- Candidate only; user acceptance remains pending.
