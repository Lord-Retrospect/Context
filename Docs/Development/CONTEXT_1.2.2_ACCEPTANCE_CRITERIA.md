# Context 1.2.2 — Acceptance Criteria

## A. Version identity and continuity
- [ ] Browser title/branding, sidebar, footer, splash, server health, profile metadata, Tauri package and installer identify version 1.2.2 consistently.
- [ ] Existing 1.2.1 functionality and user data are preserved.
- [ ] Existing profile import compatibility is retained.

## B. Empire
- [ ] Empire remains between Statistics and Events.
- [ ] Timeline defaults to 1991 and supports the documented historical range.
- [ ] OHM boundary vector tiles load and remain cached/revalidated.
- [ ] Applicable historical overlays remain visibly rendered while moving backwards and forwards through the timeline.
- [ ] Rapid slider movement does not leave the map blank or display stale year status.
- [ ] Pan, zoom, page changes and returning to Empire preserve the selected year and overlay.
- [ ] Empty tiles, HTTP 204, source failures and missing historical coverage produce distinct, accurate status messages.
- [ ] Boundary date filtering respects recorded start/end values; undated start boundaries are not presented as active.
- [ ] Terrain shading remains available and is clearly identified as modern reference terrain.
- [ ] Historical metadata, rulers, capitals, government and heraldry remain source/date/licence-qualified.

## C. Bulk infrastructure acquisition
- [ ] Geofabrik catalogue lists top-level non-overlapping PBF extracts and their measured download sizes.
- [ ] Unknown sizes are clearly identified; unknown-size extracts cannot be started.
- [ ] Catalogue displays available disk space and explicitly identifies temporary processing and final database growth as not measured until benchmarked.
- [ ] No download begins when the user merely opens the Data page or runs preflight.
- [ ] Start requires explicit in-app confirmation and a non-empty valid extract selection.
- [ ] Disk check requires measured PBF payload plus the configured safety headroom; failure blocks acquisition.
- [ ] Partial PBF downloads resume using HTTP Range when the provider supports it; if Range is ignored, the transfer restarts safely.
- [ ] Provider MD5 is verified when available; local SHA-256 is recorded.
- [ ] PBF parsing streams objects and uses disk-backed location storage; the complete planet is never loaded into memory.
- [ ] Only approved Context OSM infrastructure tags are imported into the approved layer allowlist.
- [ ] Point, line and polygon geometry is preserved.
- [ ] Feature insertion is bounded and transactional.
- [ ] Regional extract ownership is recorded; overlapping extracts do not delete shared features.
- [ ] Stale features are pruned only after a complete successful snapshot import.
- [ ] A failed or paused import does not prune the last successful dataset.
- [ ] A matching provider checksum skips an unchanged extract.
- [ ] Progress reports current extract, bytes, percentage, objects scanned, features written and errors.
- [ ] Pause retains the partial PBF and a later start can resume it.
- [ ] No PBF is bundled in the installer or CI artefact.
- [ ] ODbL attribution and source provenance are retained.

## D. Other dataset classes and offline readiness
- [ ] Static datasets, historical datasets and live observations are explicitly distinguished.
- [ ] Aircraft, orbital objects, weather, currency, commodities, cryptocurrency and news are not represented as permanent facts; cache timestamps and expiry policies remain visible.
- [ ] Event/conflict historical snapshots and other static datasets are assessed for bulk availability, format, licensing, attribution and refresh mechanism.
- [ ] The application does not claim complete offline availability for sources that have not been bulk-acquired or cached.
- [ ] No paid APIs, subscriptions or keys are introduced.

## E. Existing functionality and regression
- [ ] Infrastructure cache restoration survives pan/zoom, layer toggles and application restart.
- [ ] Point/line/area features remain visible.
- [ ] Spaceport and port classifications remain intact.
- [ ] Aircraft classification, user-initiated query behaviour and daily request budget remain intact.
- [ ] NASA EONET stale-cache fallback retains TLS verification.
- [ ] OpenFreeMap glyph and terrain fixes remain intact.
- [ ] No external geographic acquisition is reintroduced on ordinary map movement.

## F. Validation and packaging
- [ ] Python compile and unit/regression suite passes, including bulk acquisition and dataset snapshot tests.
- [ ] Node syntax and regression suite passes.
- [ ] Chromium browser acceptance passes.
- [ ] Microsoft Edge browser acceptance passes.
- [ ] Bounded live-provider checks are reported separately from mocks.
- [ ] Geofabrik catalogue and file-size smoke passes without downloading PBF data.
- [ ] Windows installer and portable ZIP build successfully with PyOsmium included.
- [ ] Portable package extracts, launches, reports health and shuts down its own server.
- [ ] In-place upgrade preserves application data, SQLite database and WebView profile.
- [ ] ZIP contents, extraction and SHA-256 are independently verified.
- [ ] Validation report records workflow IDs, source commit, tests, live-provider outcomes, artefact links and checksum.
- [ ] User acceptance remains pending until the user tests the candidate.
- [ ] No protected merge, publication, deployment or final release without separate approval.
