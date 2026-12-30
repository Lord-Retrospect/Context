# Context 1.2.2 — Implementation Brief

**Branch:** `context-1.2.2-dev`  
**Baseline:** `93df38eb6211ab11311bce658d9c39acfdc09f7d` (1.2.1 corrective baseline)  
**Branch creation commit:** `a69c5865ac7ace5475d25b1584f26dadedaaf9bb` (temporary OHM schema probe)  
**Latest verified implementation/workflow commit before the documentation refresh:** 9a31fa0efe16f7ef671c030546bbf2a0d8e6b4b5  
**Stable release:** unchanged; no merge, publication, deployment or final-release approval.  
**User acceptance:** pending.

## 1. User-authorised scope

The user corrected the page name to **Empire** (not MPR), retaining its existing navigation position between Statistics and Events.

Context 1.2.2 is to complete the existing 1.2.1 corrections, diagnose the Empire timeline overlay defect, and add controlled bulk acquisition of the approved infrastructure datasets. The intended operating model is a persistent local cache that allows map features and reference information to be browsed without repeatedly waiting for upstream downloads.

Bulk acquisition is user-initiated and must be preceded by a visible catalogue, measured download sizes, available disk space and a separate in-app confirmation. No full-world or regional data download has been started during implementation or CI.

## 2. Bulk infrastructure acquisition — implementation

New module: `Source/App/bulk_acquisition.py`.

Source: Geofabrik public regional OpenStreetMap PBF extracts; no API key. ODbL 1.0 obligations and attribution apply.

Implemented source capabilities:
- Read the machine-readable Geofabrik index and list top-level regional extracts only, avoiding parent/child extract duplication.
- Measure each PBF payload using HTTP metadata and retrieve the provider MD5 fingerprint when available.
- Require explicit confirmation and a selected extract list before starting.
- Check free disk against the measured PBF payload plus a 5 GiB / 10% headroom threshold, whichever is larger.
- Download one extract at a time, resume a partial `.part` file using HTTP Range where supported, and calculate a local SHA-256.
- Verify provider MD5 when the sidecar is available.
- Parse PBF data with PyOsmium using disk-backed sparse node-location storage and area assembly.
- Filter OSM objects against the approved Context infrastructure tag register.
- Stream features in bounded batches into the existing SQLite cache and spatial index.
- Track which regional extracts own each cached feature. A completed snapshot prunes features removed upstream only after successful parsing; overlapping regional ownership is retained.
- Skip an extract when its provider checksum matches the successfully imported snapshot.
- Pause transfers and parsing while retaining the partial PBF for a later resume.
- Expose acquisition status, progress, bytes, objects scanned, features written and failure details.

New API routes:
- `GET /api/global-data/catalog`
- `GET /api/global-data/acquisition`
- `POST /api/global-data/start` (requires `confirm: true` and selected region IDs)
- `POST /api/global-data/pause`

New UI:
- Catalogue refresh and select-all controls.
- Per-region PBF size and selection.
- Explicit authorisation checkbox.
- Download and pause controls.
- Progress and local-cache status.

## 3. Acquisition limitations and remaining source scope

The new bulk manager currently covers the approved OSM infrastructure layers. It does not yet convert every live or historical Context source into a bulk-downloadable dataset. See Docs/Development/CONTEXT_1.2.2_OFFLINE_DATASET_READINESS.md for the source-by-source cache and acquisition assessment.

Source classes must remain distinct:
- Static infrastructure: regional OSM PBF bulk acquisition.
- Historical boundaries: OHM vector-tile cache; a complete historical OHM snapshot is not yet implemented.
- Historical statistics: bulk source imports where provider format and licence permit.
- Events and conflicts: persistent historical snapshots plus controlled current-feed refresh.
- Aircraft and orbital observations: short-lived or versioned catalogue caches; these are not permanent static facts.
- Weather, currency, commodities, cryptocurrency and news: refreshable observation caches with source timestamps and retention rules.

Do not claim that every Context source is now fully available offline. A source-by-source offline readiness register is now recorded. Additional static-dataset adapters and a unified Offline Data Manager remain open work.

The PBF payload size is measurable. Temporary sparse location-index growth and final SQLite/RTree growth are explicitly reported as **not measured** until a representative regional PBF import is benchmarked. The application must not imply that payload size alone is the full disk requirement.

## 4. Empire workspace

Live Chromium browser validation now retrieves real OHM boundary tiles and renders three distinct date-qualified boundary polygons before and after repeated timeline scrubbing (four raw tile render instances are deduplicated by OSM ID). The browser reports no page errors. The direct Python tile request receives HTTP 403 from the hosted runner, but the application's Chromium/browser path succeeds; the live source smoke records that distinction rather than treating it as an application failure. The user-reported intermittent issue is not yet verified on the user's own installation.

Existing implementation:
- Standard map style with modern terrain shading.
- OHM administrative boundary vector tiles.
- Historical start/end date filtering.
- Timeline defaults to 1991 and supports earlier years.
- Selected boundary metadata from OHM and Wikidata, with Commons licence verification for heraldry.

Open defect:
- User reported that overlays disappear or intermittently load while moving backwards and forwards through the timeline.
- The current branch has a temporary OHM tile schema probe confirming the sampled `boundaries` layer and date fields, but that does not establish correct in-app rendering.
- Reproduce and diagnose tile retrieval, cache revalidation, source-layer availability, date filters, map load/idle sequencing and rapid slider input.
- Verify the actual rendered result in Chromium and Edge; do not treat a successful metadata probe as browser acceptance.

## 5. Existing corrections to preserve

Carry forward the 1.2.1 corrections:
- Infrastructure browser-cache restoration and SQLite local-cache reads.
- Retention of previously acquired map features during pan/zoom.
- Separate point and shape sources for clustered infrastructure.
- Empty vector tile handling.
- OpenFreeMap Noto Sans glyph rewrite.
- NASA EONET persistent stale-cache fallback with TLS verification retained.
- Terrain hillshade source correction.
- Aircraft provider/filter diagnostics and daily request budget.
- Spaceport source and Commons licence checks.

Do not reactivate automatic viewport Overpass acquisition or bypass the existing safe limits.

## 6. Version and packaging

Version identity is being advanced to 1.2.2 in:
- `Source/App/VERSION.txt`
- Browser sidebar, footer and splash screen
- Profile export metadata and filename
- Local server identity and health endpoint
- Tauri `Cargo.toml` and `tauri.conf.json`

New workflows:
- `.github/workflows/validate-122.yml`
- `.github/workflows/desktop-122.yml`

PyOsmium is required by the bulk parser and must be included in validation and Windows sidecar packaging.

## 7. Validation and release boundary

Validation evidence: 82 Python tests, JavaScript syntax and Node regressions, Chromium and Edge acceptance, bounded live-provider checks, Geofabrik catalogue measurement, and Windows installer/portable/1.2.1-upgrade lifecycle checks have passed in the recorded Actions runs. See Docs/Development/CONTEXT_1.2.2_CORRECTION_REGISTER.md and Source/App/BUILD_REPORT.md for exact run IDs and limitations.

Required: Python unit/regression tests, Node tests, Chromium and Edge acceptance, bounded live-provider checks, Geofabrik catalogue/size smoke test (without downloading PBFs), Windows installer/portable package build, upgrade preservation, ZIP integrity and SHA-256.

CI must not download or bundle regional PBF datasets. A green build does not establish that a full regional PBF has been imported successfully or that the user's existing profile has been accepted.

No merge to a protected branch, public release, deployment or final-release designation without separate user approval.
