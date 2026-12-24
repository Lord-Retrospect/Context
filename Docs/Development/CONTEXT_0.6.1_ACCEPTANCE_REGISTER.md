# Context 0.6.1 — Corrective Acceptance Register

**Status:** Build in progress. No requirement in this register is considered passed until backed by source review and a recorded automated or browser test. Live-provider checks are reported separately.

## Approved corrections

- [ ] **061-01 — Individual marker icons:** Render the approved unframed icons for aircraft, satellites, space stations and events. Confirm the icon image is registered before features are supplied to MapLibre.
- [ ] **061-02 — Aircraft classification:** Commercial, private, military and unknown filters; independent class colours; no generic aircraft colour selector.
- [ ] **061-03 — Military subtype icons:** Cargo/transport, bomber, fighter, drone and other/special-mission silhouettes. Use subtype only on a reliable type/reference match; otherwise general military.
- [ ] **061-04 — Aircraft tracking:** Refresh visible-area aircraft positions automatically while enabled, with bounded polling, provider backoff and honest coverage/freshness reporting.
- [ ] **061-05 — Point-layer clustering:** Cluster aircraft, satellites, space stations and event records at wider zooms. Cluster symbols and colours reflect category; mixed clusters expose composition.
- [ ] **061-06 — Cluster interaction:** Cluster click shows composition/count and allows zoom/inspection; individual markers become selectable at closer zoom.
- [ ] **061-07 — Pinning:** Pin/unpin aircraft and space objects; clear unpinned objects without removing pinned objects.
- [ ] **061-08 — Event iconography:** Crossed-swords conflict icon; wildfire and volcano orange; flood blue; category-specific natural-event symbols; earthquake and global-weather symbols retained.
- [ ] **061-09 — Event details and reporting:** Cluster summaries and individual event details; related article links only when specifically relevant and verifiable.
- [ ] **061-10 — Manual synchronization:** Restore Sync Now for enabled core feeds and map resources; show progress, reused/refreshed/skipped/failed/deferred counts.
- [ ] **061-11 — Raster overlays:** Repair NASA GIBS imagery, terrain shading and GEBCO bathymetry/elevation. Preserve and reuse existing valid cache records.
- [ ] **061-12 — Map-style caching:** Verify all map styles, including 3D buildings; cache eligible style documents/dependencies under provider terms; surface actionable errors.
- [ ] **061-13 — Bounded map-resource preparation:** Prepare styles/overlays for current map area and controlled adjacent zoom range; no unbounded full-world download.
- [ ] **061-14 — Cache integrity:** Preserve browser origin, Edge profile, IndexedDB store, existing geographic/raster cache, app data, SQLite and preferences. No blanket cache clear.
- [ ] **061-15 — Statistics hover:** Crosshair/value tooltip appears only over an actual data point with a value.
- [ ] **061-16 — Regression:** Domain Query, Commodities, Currency, News and existing accepted 0.6 functionality remain intact.
- [ ] **061-17 — Core MVP boundary:** No infrastructure controls or acquisition reintroduced in 0.6.1.
- [ ] **061-18 — Package integrity:** Build report, source register, README, VERSION, data sources, manifest, checksum and candidate archive are consistent.

## Verification record

| Area | Status | Evidence |
|---|---|---|
| Branch isolation | Verified | `context-0.6.1-dev` created from 0.6 development branch; `main` unchanged at branch creation. |
| Approved specification | Recorded | `CONTEXT_0.6.1_BUILD_SPEC.md` |
| Individual icon frame removal | Source patched; test pending | `Source/App/app.js` |
| Crossed-swords conflict symbol | Source patched; test pending | `Source/App/app.js` |
| Icon registration before marker render | Source patched; test pending | `Source/App/app.js` |
| Point-layer clustering | Source patched; test pending | `Source/App/app.js` |
| All remaining items | Not verified | Implementation and tests pending |

## Release gate

Do not merge into `main` or label the package a release until the user has tested and accepted the candidate. Distinguish automated fixture results, browser results, live-provider results and user acceptance.
