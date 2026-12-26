# Context 0.7.1 — build report

Status: automated validation passed; user acceptance pending.

## Implemented
- Aircraft queries derive a bounded radius from the visible viewport and refresh automatically after map movement and zoom.
- Aircraft status/results and orbital catalogues are on the Data page with refresh controls; the page distinguishes provider-returned aircraft from map markers actually plotted.
- Last successful aircraft positions remain available during provider failures.
- The supplied Map Layers Icon Legend artwork is bundled as the local icon atlas. Individual objects use unframed approved glyphs; clusters use category-aware glyphs inside circles with numerical counts and selectable records. The map legend uses the same approved glyphs.
- Satellite Imagery is a basemap choice; overlays remain separate (None, Terrain Shading and GEBCO).
- MapLibre style changes are debounced and diffed; transition timing and browser long tasks are recorded.
- Map feature rendering and raster-overlay restoration use style readiness rather than waiting for every tile to become idle.
- Map controls are narrower; the existing responsive dashboard window grid remains horizontal.
- 3D Buildings is removed from the orientation selector; Default and Globe Projection remain.
- Missing changeMapLanguage handler implemented.
- Map navigation scrolls Situation Map into view before flying to a selected station.
## Preservation
- Retain IndexedDB context-local-cache-v1 / datasets, localStorage preferences, SQLite data, data directory, browser origin http://127.0.0.1:8787 and existing Edge profile.
- Existing IndexedDB infrastructure/geographic/raster cache records and local synchronisation history are preserved. The previous one-time infrastructure-cache deletion path is removed; infrastructure display/acquisition are disabled without deleting stored records.
- No cache/database clearing, full-world sync or infrastructure acquisition.
- main remains unchanged; this is not a final release.

## Verification
Automated syntax, Microsoft Edge and Chromium browser acceptance, Python regression tests, Satellite.js orbital tests, live provider smoke checks (14 passed, 0 failed), ZIP integrity and SHA-256 verification passed in GitHub Actions. Road-shield filter warnings were not rewritten without verified style-expression semantics and remain a live-provider inspection item. Live NASA imagery, GEBCO, terrain and aircraft coverage still require verification on the user's network.
