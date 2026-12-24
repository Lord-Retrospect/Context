# Context 0.6.2 — Acceptance register

Status: implementation in progress. No item is passed without recorded evidence.

- [ ] 062-01 Version identity: VERSION.txt, browser tab, sidebar, archive and workflow all identify 0.6.2.
- [ ] 062-02 3D buildings use a valid base style and extrusion; no invalid /styles/3d endpoint.
- [ ] 062-03 Glyph/font requests use valid font stacks; no repeated 404 for requested glyphs.
- [ ] 062-04 Style changes serialised; preserve camera/projection and restore map sources, layers, icons, clusters, overlays and handlers once.
- [ ] 062-05 Hillshade and 3D terrain use distinct sources.
- [ ] 062-06 Sync progress shows measurable totals, downloaded/reused/failed/deferred resources and completion.
- [ ] 062-07 Style JSON and eligible sprite/glyph dependencies cached under provider rules.
- [ ] 062-08 Viewport resources bounded to current area/adjacent zooms; no full-world sync.
- [ ] 062-09 NASA GIBS, GEBCO and terrain overlays cache/reuse; resource cap and provider failures are disclosed.
- [ ] 062-10 Event cluster popup is aggregate-only with no individual record/article links.
- [ ] 062-11 Individual event detail and relevant reporting retained.
- [ ] 062-12 Operational tools and Event reports have all-on/all-off/mixed group controls.
- [ ] 062-13 Individual subwindow choices persist independently of group visibility.
- [ ] 062-14 Aircraft polling only while enabled, bounded, same area, backoff/freshness; silent refresh preserves list and camera.
- [ ] 062-15 Domain Query, Commodities, Currency, Statistics and News regression pass.
- [ ] 062-16 No infrastructure controls or acquisition.
- [ ] 062-17 Cache, origin, Edge profile, IndexedDB, local data and preferences preserved.
- [ ] 062-18 Candidate archive contents, ZIP integrity and SHA-256 verified.

## Evidence
Record CI, browser, live-provider and cache-preservation results here. Source edits alone are not evidence.
