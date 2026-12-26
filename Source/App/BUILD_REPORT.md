# Context 0.7.1 — build report

Status: development candidate; automated validation and user acceptance pending.

## Implemented
- Manual aircraft radius selection and map-centre loading controls removed from Situation Map.
- Aircraft queries derive a bounded radius from the visible viewport.
- Aircraft status/results and orbital catalogue/status relocated to the Data page with refresh controls.
- Approved map icon sprite atlas cropped from the user's supplied Map Layers Icon Legend bundled locally. Individual map objects use unframed approved glyphs; clusters use category-aware glyphs inside circles with numerical counts.
- Satellite Imagery added as a basemap choice; overlays are limited to None, Terrain Shading and GEBCO.
- 3D Buildings removed from the orientation selector; Default and Globe Projection retained.
- Missing changeMapLanguage handler implemented.
- Map navigation scrolls Situation Map into view before flying to a selected station.
- Map style switching uses MapLibre style diffing.
- Map controls narrowed by default with responsive expansion.

## Preservation
- Retain IndexedDB context-local-cache-v1 / datasets, localStorage preferences, SQLite data, data directory, browser origin http://127.0.0.1:8787 and existing Edge profile.
- No cache/database clearing, full-world sync or infrastructure acquisition.
- main remains unchanged; this is not a final release.

## Verification
Automated syntax, Edge/Chromium browser acceptance, Python regression tests, provider smoke checks, ZIP integrity and SHA-256 verification are pending CI. Live NASA imagery, GEBCO, terrain and aircraft coverage still require verification on the user's network.
