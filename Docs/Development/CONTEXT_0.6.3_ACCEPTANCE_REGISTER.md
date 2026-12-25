# Context 0.6.3 — Acceptance register

Status: automated validation passed; live provider and local-cache acceptance remains with the user.

## Verified by automated tests
- [x] Version identity is 0.6.3 in VERSION.txt, browser tab, sidebar, server user-agent and startup window title.
- [x] MapLibre instance is created before the deliberately delayed style response resolves.
- [x] OpenFreeMap Style/Source/Tile/Glyphs/Sprite resource types use the persistent cache protocol; JSON response decoding follows MapLibre request type.
- [x] Style switching retains centre, zoom and bearing.
- [x] Sync Now includes a progress element, stage/percentage reporting and explicit map-not-ready skip reporting.
- [x] Visible Dashboard Windows groups and child controls flow horizontally and wrap.
- [x] Group visibility retains individual child settings.
- [x] Microsoft Edge browser acceptance passed.
- [x] Chromium browser acceptance passed.
- [x] Python regression suite: 41 passed.
- [x] Satellite OMM/SGP4 propagation passed.
- [x] Candidate archive required-file and ZIP integrity checks passed.

## Implemented; further confirmation required
- [ ] Unsupported WebGL 2 and MapLibre constructor failure paths need testing on the user's Edge installation.
- [ ] Map resource error diagnostics need review against the user's actual provider failures.
- [ ] End-to-end Sync Now progress and downloaded/reused/failed counts need confirmation on the user's map area.
- [ ] Actual OpenFreeMap styles, fonts, sprites and vector tiles load in the user's environment.
- [ ] Satellite imagery, GEBCO bathymetry and terrain shading render and cache.
- [ ] 3D buildings and topographical style render correctly with live sources.

## User acceptance
- [ ] Existing IndexedDB geographic and raster caches remain intact after installation.
- [ ] Event clusters, individual event details and related reporting links remain functional.
- [ ] Aircraft updates automatically and reports current data freshness.
- [ ] User accepts 0.6.3 for release.

No merge to main or release approval is implied.
