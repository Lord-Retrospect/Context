# Context 1.2.2 — Correction Register

**Branch:** context-1.2.2-dev  
**Baseline:** 93df38eb6211ab11311bce658d9c39acfdc09f7d  
**User acceptance:** pending  
**Full-world data acquisition:** not started.  
**Release approval:** not granted.

| ID | Issue / requirement | Correction and evidence | Status |
|---|---|---|---|
| C122-001 | Empire overlays intermittently disappear during timeline navigation | Live Chromium test retrieved real OHM vector tiles, rendered three distinct dated boundary polygons initially and three after repeated timeline scrubbing; four raw tile render instances were deduplicated by OSM ID; no page errors. The raw Python tile client receives HTTP 403, but the application browser path succeeds. | Automated live browser pass; user-device reproduction remains pending. |
| C122-002 | Context needs persistent infrastructure datasets rather than repeated viewport waits | Geofabrik regional PBF catalogue and explicit bulk acquisition into SQLite/RTree. One successful live catalogue run measured nine top-level extracts at 91,003,218,609 bytes. | Implemented; catalogue availability was intermittent on a later repeat. Recheck before acquisition. |
| C122-003 | Large downloads must be controlled and resumable | Explicit confirmation, measured PBF sizes, disk preflight, HTTP Range resume, optional provider MD5, local SHA-256, progress, pause and resume. Unit tests cover matching and mismatched Range behaviour. | Implemented and regression-tested; no actual PBF transfer has been run. |
| C122-004 | Imported datasets need safe refresh and deletion handling | Regional feature ownership; overlapping extract ownership retained; stale features pruned only after successful snapshot completion. | Implemented and regression-tested. |
| C122-005 | Bulk data must be queryable without loading entire PBF/GeoJSON into memory | PyOsmium streaming parser, disk-backed sparse location index, bounded batches and SQLite/RTree. Local geometry fixture covers points, lines and areas; parser API and Windows packaging are tested. | Implemented and regression-tested. Actual PBF import remains unverified. |
| C122-006 | Offline readiness must not be overstated | Added CONTEXT_1.2.2_OFFLINE_DATASET_READINESS.md, distinguishing bulk OSM infrastructure, persistent source caches, viewport tile caches and live feeds. | Assessment documented; unified Offline Data Manager and additional adapters remain future work. |
| C122-007 | Version labels and package metadata must agree | Browser, profile, server health, Tauri and installer identity updated to 1.2.2. Windows upgrade now uses the retained 1.2.1 installer artifact. | Implemented; Windows lifecycle passed. |
| C122-008 | Build must retain the 1.2.1 corrections | Linux validation run 52655091995 passed; Windows desktop run 52655091891 passed, including 1.2.1 in-place upgrade, app-data/SQLite/WebView profile preservation, clean install and uninstall. | Passed automated validation; user acceptance pending. |

## Storage and acquisition limitation

One successful Geofabrik catalogue check measured **91,003,218,609 bytes (about 91.0 GB / 84.75 GiB)** across nine top-level extracts. A later catalogue repeat was partial due intermittent provider access. The PBF payload is not the total disk requirement: temporary sparse location-index growth and final SQLite/RTree growth remain unmeasured until a representative region is imported. The app must remeasure before acquisition and must not claim that payload size alone is sufficient storage.

No regional or full-world PBF has been downloaded or imported by CI. No PBF is bundled in the installer or validation artefact.

## Data coverage limitation

The Geofabrik bulk manager populates only the approved OSM infrastructure layers. It does not bulk-download aircraft positions, orbital history, news, weather, market prices, all conflict/event history or a complete OHM historical map. Existing source-specific persistent caches are catalogued in CONTEXT_1.2.2_OFFLINE_DATASET_READINESS.md. A universal “download all Context datasets” function is not yet implemented.

## Validation evidence

- Python syntax and **82 Python unit/regression tests**: passed.
- JavaScript syntax and Node classification, clustering, source, Empire and desktop regression checks: passed.
- Chromium and Microsoft Edge browser acceptance: passed.
- Live Empire browser rendering: four visible date-qualified features before and after timeline scrubbing; real OHM tile requests; no browser page errors.
- Live OSM infrastructure/OurAirports: passed; Entebbe-area Overpass returned five aerodrome features, including Entebbe International Airport and Kajjansi Airfield; OurAirports returned 52 records in its bounded London sample.
- NASA EONET/TLS, OpenFreeMap glyphs, OHM Overpass/terrain, Wikidata/Commons spaceport metadata and ADS-B.lol checks: passed.
- Geofabrik catalogue: successful measurement in run 52653416006 (nine extracts, 91.0 GB); the final repeat in run 52655091995 was unavailable due provider access. Remeasure before acquisition.
- Windows installer and portable ZIP: passed in run 52655091891; 1.2.1 in-place upgrade and data-preservation test passed. Artifact 18201945639.
- Validation artifact 18200998981; independent ZIP integrity and SHA-256 checks passed; no PBF files in the candidate.
- Actual regional PBF import: not run.
- User acceptance: pending.
