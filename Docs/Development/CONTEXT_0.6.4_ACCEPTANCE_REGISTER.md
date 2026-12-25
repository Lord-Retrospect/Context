# Context 0.6.4 — Acceptance register

Status: implementation in progress; no build is accepted until automated gates pass.

## Runtime and startup
- [ ] MapLibre GL JS 6.23.0 is packaged locally with its matching ESM worker and CSS.
- [ ] Browser starts with unpkg and jsdelivr blocked; base map still initialises.
- [ ] Satellite module failure is isolated and does not abort map or application startup.
- [ ] Local .mjs files are served with JavaScript MIME type.
- [ ] MapLibre canvas renders and base style reaches loaded state.

## Map display and cache
- [ ] OpenFreeMap style JSON cached.
- [ ] Sprite JSON and PNG dependencies cached.
- [ ] Required glyph ranges cached without invalid font substitutions.
- [ ] Vector tiles cached and reused.
- [ ] NASA GIBS imagery date resolver skips unavailable dates and selects the latest tested available date.
- [ ] Selected NASA GIBS tile is cached and reused by the satellite imagery layer.
- [ ] NASA GIBS satellite imagery cached where provider policy allows.
- [ ] GEBCO bathymetry/elevation tiles cached where provider policy allows.
- [ ] Terrain shading tiles cached where provider policy allows.
- [ ] Cache reuse requires matching provider version and unexpired record.
- [ ] Second browser load reuses cached style and resource records.
- [ ] Enabled fixture data layers render on the loaded basemap.
- [ ] All seven map styles switch without losing map sources/layers or leaving a blank canvas.
- [ ] Sync Now accurately distinguishes feed completion from map preparation success/failure.

## Preservation and scope
- [ ] Existing IndexedDB database/store and cache records preserved.
- [ ] Existing origin remains http://127.0.0.1:8787.
- [ ] No full cache clear, schema replacement, or full-world sync.
- [ ] No infrastructure acquisition or controls reintroduced.
- [ ] Other pages pass regression tests.

## Automated validation
- [ ] Microsoft Edge browser suite.
- [ ] Chromium browser suite.
- [ ] Python regression suite.
- [ ] Satellite OMM/SGP4 propagation.
- [ ] Live-provider smoke checks recorded with failures distinguished from application failures.
- [ ] Candidate ZIP required-file and integrity checks.
- [ ] Version identity 0.6.4 in tab, sidebar, server metadata and startup window.

## User acceptance
- [ ] User confirms base map renders on their machine.
- [ ] User confirms styles, overlays and layers display.
- [ ] User confirms existing geographic cache remains intact.

No merge to main or release approval is implied.
