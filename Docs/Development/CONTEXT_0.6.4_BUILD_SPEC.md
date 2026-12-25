# Context 0.6.4 — Build specification

## Objective
Correct the Situation Map display failure before extending map-layer functionality. The build must render a usable base map, load its style dependencies, cache map resources and preserve the user's existing local geographic cache.

## Source diagnosis
The 0.6.3 app.js statically imported MapLibre GL JS and satellite.js from public CDNs at module evaluation time. A failure loading either module could abort the entire application module before map initialisation. This failure path was not covered by the 0.6.3 acceptance tests. The map runtime is therefore localised and the optional satellite dependency is isolated behind a caught dynamic import.

## Required changes
- Package the exact MapLibre GL JS 6.23.0 ESM runtime, matching module worker and CSS locally under Source/App/vendor.
- Import MapLibre from the local vendor path; no runtime MapLibre script CDN dependency.
- Isolate satellite.js 7.2.0 as a non-blocking dynamic import. A failure may disable orbital propagation, but must not stop map startup or unrelated application pages.
- Serve .mjs files with an explicit JavaScript MIME type from the local Python server.
- Keep the current OpenFreeMap Style/Source/Tile/Glyphs/Sprite cache protocol.
- Validate cache entries against provider cache version and expiry before reuse.
- Reject empty or HTML error payloads and unexpected JSON/PNG content before caching dependencies.
- Verify style definitions, sprite JSON/PNG, glyph resources, vector tiles, satellite imagery, GEBCO and terrain tiles.
- Resolve the latest available NASA GIBS imagery date by probing a bounded seven-day window; use the same date for overlay display and cache preparation, and report an explicit overlay failure if no date is available.
- Verify cache write and second-load cache reuse using an isolated browser profile/IndexedDB fixture.
- Require rendered base-map pixels/canvas and successful fixture data-layer rendering, not only MapLibre object construction.
- Make Sync Now report a failed/blocked map preparation as failure; do not imply that a completed feed refresh means map resources loaded.
- Keep all non-map pages regression-only; no new infrastructure acquisition or controls.

## Preservation
- Keep origin http://127.0.0.1:8787 and IndexedDB database context-local-cache-v1 / object store datasets.
- Do not clear, replace, migrate destructively or reset existing user cache.
- Do not touch the user's browser profile, local data directory or SQLite database.
- Keep main unchanged pending user acceptance.
- Keep infrastructure deferred.

## Acceptance gates
1. Application starts with MapLibre runtime loaded locally; test blocks unpkg and jsdelivr hosts and confirms the map still initialises.
2. MapLibre module worker and CSS load locally with correct MIME types.
3. Base style loads and renders a visible canvas and non-empty style.
4. Style JSON and dependent resources are written to IndexedDB.
5. A second page load reuses the cached style without another style request.
6. Enabled fixture event/asset layers produce non-zero map source features over the base map.
7. All seven style choices can be selected and restore the map sources/layers without blanking the map.
8. NASA GIBS, GEBCO and terrain resource requests are validated and cached where provider policy allows.
9. Sync Now shows accurate stage results and marks map preparation failed if base style readiness fails.
10. Edge and Chromium browser tests, Python regression tests, SGP4 test and ZIP integrity pass.
11. No existing cache records are cleared; no full-world prefetch; no infrastructure fetches.
