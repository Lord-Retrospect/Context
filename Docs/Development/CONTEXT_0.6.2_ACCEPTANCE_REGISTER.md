# Context 0.6.2 — Acceptance register

Status: automated candidate validation passed; live map-provider and local-cache acceptance remains for user testing.

## Verified by automated tests
- [x] 062-01 Version identity: VERSION.txt, browser tab, sidebar, server metadata and startup window identify 0.6.2.
- [x] 062-05 Hillshade and 3D terrain have distinct source IDs.
- [x] 062-12 Operational tools and Event reports group controls support mixed state and group hide/show in Edge and Chromium.
- [x] 062-13 Individual subwindow choices persist independently through group hide/show in Edge and Chromium.
- [x] 062-15 Feature-complete non-map pages pass the existing Edge/Chromium dashboard regression suite.
- [x] 062-16 No infrastructure controls or acquisition were added in this build.
- [x] 062-18 Candidate archive, required files, ZIP integrity and SHA-256 verified.

## Implemented; live or feature-specific confirmation still required
- [ ] 062-02 3D buildings use the valid Liberty base style and extrusion. Static source check and style-switch test pass; live style/source-layer availability remains unverified.
- [ ] 062-03 Glyph/font stack normalisation and dependency caching implemented; live glyph endpoint 404 status not yet verified.
- [ ] 062-04 Style transition queue and camera centre/zoom/bearing preservation tested in both browsers. Full restoration of every source, overlay, icon and event handler still needs map-layer testing.
- [ ] 062-06 Sync Now progress and resource inventory implemented; end-to-end sync progress not exercised in the browser suite.
- [ ] 062-07 Style JSON, sprite and glyph dependency caching implemented; actual cache reuse/expiry needs live provider testing.
- [ ] 062-08 Current-viewport/adjacent-zoom prefetch caps implemented; real request bounds need verification on the user's map area.
- [ ] 062-09 NASA GIBS, GEBCO and terrain tile preparation/cache logic implemented; live provider responses and cache reuse need verification.
- [ ] 062-10 Event cluster popup source now returns aggregate-only content; live clustered-event interaction still needs verification.
- [ ] 062-11 Individual event detail and related-reporting behaviour require event-by-event verification.
- [ ] 062-14 Aircraft silent refresh, bounded cadence, retry backoff and freshness reporting implemented; live ADS-B movement/failure behaviour needs verification.
- [ ] 062-17 Existing Edge profile, IndexedDB and geographic/raster cache preservation must be confirmed during user installation. CI does not access the user's browser profile.

## CI evidence
- JavaScript and Python syntax checks: passed.
- Application identity gate: passed.
- Satellite OMM/SGP4 propagation: passed.
- Edge browser acceptance: passed, including group visibility and rapid style switching.
- Chromium browser acceptance: passed, including group visibility and rapid style switching.
- Python regression suite: 37 passed.
- Live-provider smoke: 10 passed, 4 archived World Bank indicator checks.
- Candidate ZIP integrity and required-file checks: passed.

No user acceptance or release approval is implied by the CI results.
