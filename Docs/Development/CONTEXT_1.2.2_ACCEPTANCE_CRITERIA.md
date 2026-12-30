# Context 1.2.2 — Acceptance Criteria

## A. Version identity and continuity
- [x] Browser title/branding, sidebar, footer, splash, server health, profile metadata, Tauri package and installer identify version 1.2.2 consistently.
- [x] Existing 1.2.1 functionality and user data are preserved.
- [x] Existing profile import compatibility is retained.

## B. Empire
- [x] Empire remains between Statistics and Events.
- [x] Timeline defaults to 1991 and supports the documented historical range.
- [x] OHM boundary vector tiles load in the live Chromium application path. Direct raw Python tile requests receive HTTP 403 on the hosted runner; browser rendering is verified. Cache revalidation across user restarts remains a user-test item.
- [x] Applicable historical overlays remain visibly rendered while moving backwards and forwards through the timeline.
- [x] Rapid slider movement does not leave the map blank or display stale year status.
- [ ] Pan, zoom, page changes and returning to Empire preserve the selected year and overlay.
- [ ] Empty tiles, HTTP 204, source failures and missing historical coverage produce distinct, accurate status messages.
- [x] Boundary date filtering respects recorded start/end values; undated start boundaries are not presented as active.
- [x] Terrain shading remains available and is clearly identified as modern reference terrain.
- [x] Historical metadata, rulers, capitals, government and heraldry remain source/date/licence-qualified.

## C. Bulk infrastructure acquisition
- [x] Geofabrik catalogue lists top-level non-overlapping PBF extracts and their measured download sizes.
- [x] Unknown sizes are clearly identified; unknown-size extracts cannot be started.
- [x] Catalogue displays available disk space and explicitly identifies temporary processing and final database growth as not measured until benchmarked.
- [x] No download begins when the user merely opens the Data page or runs preflight.
- [x] Start requires explicit in-app confirmation and a non-empty valid extract selection.
- [x] Disk check requires measured PBF payload plus the configured safety headroom; failure blocks acquisition.
- [x] Partial PBF downloads resume using HTTP Range when the provider supports it; if Range is ignored, the transfer restarts safely.
- [x] Provider MD5 is verified when available; local SHA-256 is recorded.
- [x] The PBF parser uses streaming objects, disk-backed location storage and bounded batches; a local OSM XML fixture exercises point/line/area import. Actual PBF end-to-end import remains untested.
- [x] Only approved Context OSM infrastructure tags are imported into the approved layer allowlist.
- [x] Point, line and polygon geometry is preserved.
- [x] Feature insertion is bounded and transactional.
- [x] Regional extract ownership is recorded; overlapping extracts do not delete shared features.
- [x] Stale features are pruned only after a complete successful snapshot import.
- [x] A failed or paused import does not prune the last successful dataset.
- [x] A matching provider checksum skips an unchanged extract.
- [x] Progress reports current extract, bytes, percentage, objects scanned, features written and errors.
- [x] Pause retains the partial PBF and a later start can resume it.
- [x] No PBF is bundled in the installer or CI artefact.
- [x] ODbL attribution and source provenance are retained.

## D. Other dataset classes and offline readiness
- [x] Static datasets, historical datasets and live observations are explicitly distinguished.
- [ ] Aircraft, orbital objects, weather, currency, commodities, cryptocurrency and news are not represented as permanent facts; cache timestamps and expiry policies remain visible.
- [x] Event/conflict historical snapshots and other static datasets are assessed for bulk availability, format, licensing, attribution and refresh mechanism.
- [x] The application does not claim complete offline availability for sources that have not been bulk-acquired or cached.
- [x] No paid APIs, subscriptions or keys are introduced.

## E. Existing functionality and regression
- [x] Infrastructure cache restoration survives pan/zoom, layer toggles and application restart.
- [x] Point/line/area features remain visible.
- [x] Spaceport and port classifications remain intact.
- [x] Aircraft classification, user-initiated query behaviour and daily request budget remain intact.
- [x] NASA EONET stale-cache fallback retains TLS verification.
- [x] OpenFreeMap glyph and terrain fixes remain intact.
- [x] No external geographic acquisition is reintroduced on ordinary map movement.

## F. Validation and packaging
- [x] Python compile and unit/regression suite passes, including bulk acquisition and dataset snapshot tests.
- [x] Node syntax and regression suite passes.
- [x] Chromium browser acceptance passes.
- [x] Microsoft Edge browser acceptance passes.
- [x] Bounded live-provider checks are reported separately from mocks.
- [x] Geofabrik catalogue and file-size smoke passed once without downloading PBF data; later live checks were intermittent and must be repeated before acquisition.
- [x] Windows installer and portable ZIP build successfully with PyOsmium included.
- [x] Portable package extracts, launches, reports health and shuts down its own server.
- [x] In-place upgrade preserves application data, SQLite database and WebView profile.
- [x] ZIP contents, extraction and SHA-256 are independently verified.
- [x] Validation report records workflow IDs, source commit, tests, live-provider outcomes, artefact links and checksum.
- [ ] User acceptance remains pending until the user tests the candidate.
- [ ] No protected merge, publication, deployment or final release without separate approval.


## Remaining verification gates

- A representative regional PBF download/import has not been run. The user must review the live local preflight and explicitly authorise a small test region before import benchmarking.
- Sparse location-index and final SQLite/RTree growth are not measured. Do not authorise a full-world import on payload size alone.
- A single universal bulk-download action for all Context sources is not implemented. The source-by-source readiness register identifies existing persistent caches and the remaining adapters.
- User acceptance remains pending. No protected merge, publication, deployment or final release is authorised.
