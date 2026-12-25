# Context 0.6.3 — Acceptance register

Status: implementation candidate; automated checks pending.

## Automated acceptance
- [ ] Version identity is 0.6.3 in VERSION.txt, browser tab, sidebar, server user-agent and startup window title.
- [ ] MapLibre instance is created before delayed style response resolves.
- [ ] Initial Style JSON and dependent OpenFreeMap resources pass through persistent cache protocol.
- [ ] Style switching works while retaining centre, zoom and bearing.
- [ ] Unsupported WebGL 2 and MapLibre constructor failures are reported explicitly.
- [ ] Map resource errors are retained in bounded diagnostics.
- [ ] Sync Now has a visible progress bar, stage, percentage and detailed results.
- [ ] Map preparation waits for readiness and reports skipped resources honestly.
- [ ] Visible Dashboard Windows groups and child controls flow horizontally and wrap.
- [ ] Group visibility retains individual child settings.
- [ ] Edge and Chromium browser acceptance pass.
- [ ] Python regression suite passes.
- [ ] Candidate ZIP includes required files and passes integrity checks.

## Manual acceptance still required
- [ ] User's Edge creates a working WebGL 2 context.
- [ ] All OpenFreeMap styles load with fonts, sprites and vector tiles.
- [ ] Satellite imagery, GEBCO and terrain overlays render and cache.
- [ ] Sync Now reports real downloaded/reused/failed counts on the user's current map area.
- [ ] Existing IndexedDB geographic and raster cache remains intact.
- [ ] Event clusters, event detail links and aircraft refresh remain functional.

No merge to main or release approval is implied.
