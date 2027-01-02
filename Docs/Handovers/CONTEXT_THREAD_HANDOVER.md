# Context 1.3.1 handover — read first

**Branch:** `context-1.3.1-dev`  
**Base branch/commit:** `context-1.3-dev` @ `f85d866cd0bcc888e51b3f36898ec1de16bfcefa`  
**Target:** 1.3.1 development candidate; not a release.  
**User approval:** Implementation and candidate build authorised on 2 January 2027.  
**Release controls:** Do not merge to main, publish, deploy or designate a final release without explicit approval.

Read first:
1. `Docs/Development/CONTEXT_1.3.1_MANDATE.md`
2. `Docs/Development/CONTEXT_1.3.1_CORRECTION_REGISTER.md`
3. `Docs/Development/CONTEXT_1.3.1_CURRENT_STATE.md`
4. `Docs/Development/CONTEXT_1.3_VALIDATION_REPORT.md`
5. `Docs/Development/CONTEXT_CURRENT_STATE.md`
6. `Docs/Development/CONTEXT_CHANGELOG.md`

Continue the 1.3 architecture and preserve approved icon assets, layer classifications, cache, naval provenance and configured-record icon zoom expressions. Use connected GitHub and the version-specific Actions workflows as the development/build/test/artefact path. Never invent tests, live-provider results or artefacts. User acceptance is pending.

## Current implementation checkpoint
Initial source batch: fresh disk preflight; global acquisition Stop; safe per-package deletion preserving features shared by other datasets; dynamic Empire current year; exact approved Context-logo Map Controls collapse control; sidebar Data label. Further work remains: packet selector and three-level offline catalogue, cache-aware progressive map loading, eight configurable counters, Events grouping and removal of map Event Reports, aircraft quota display, interface zoom, complete layer diagnostics and cross-layer icon zoom validation.

---

# Context 1.2.3.4 work-in-progress handover (read this first)

- Branch: `context-1.2.3.4-dev`, created from `context-1.2.3.3-dev` at `e16fa87`.
- Requirements: `Docs/Development/CONTEXT_1.2.3.4_MANDATE.md` (owner's brief, verbatim).
- Per-item state: `Docs/Development/CONTEXT_1.2.3.4_CORRECTION_REGISTER.md`.
- Rules: no merge to `main`, no release or deploy, no paid services, keep user data and caches.
- Baseline at `e16fa87`: 131 Python tests and all non-browser Node tests passed.

## How to run the tests
    cd Source/App
    pip install -r requirements-bulk.txt
    python -m unittest discover -s Tests -p "test_*.py"
    for f in Tests/context_*.mjs Tests/terrestrial_event_classification.mjs Tests/test_satellite_omm.mjs; do [[ $f == *browser* ]] || node $f; done

## Progress and next step
Updated at each push.

- [x] Branch, brief, register, handover.
- Next: diagnose and fix provider failures, then historical map, data manager, loading indicators, version and CI, build.

---

# Current handover — Context 1.2.2 development

**Branch:** context-1.2.2-dev  
**Application source commit:** 04274dddf445f42d54c37ec298d3f1e2f12fcdbf  
**Corrective baseline:** 93df38eb6211ab11311bce658d9c39acfdc09f7d  
**Development:** implemented and automated validation passed; user acceptance pending.  
**Release approval:** not granted.

## Read these records first

1. Docs/Development/CONTEXT_1.2.2_IMPLEMENTATION_BRIEF.md
2. Docs/Development/CONTEXT_1.2.2_CORRECTION_REGISTER.md
3. Docs/Development/CONTEXT_1.2.2_ACCEPTANCE_CRITERIA.md
4. Docs/Development/CONTEXT_1.2.2_OFFLINE_DATASET_READINESS.md
5. Docs/Development/CONTEXT_CURRENT_STATE.md
6. Docs/Development/CONTEXT_CHANGELOG.md
7. Docs/Releases/CONTEXT_1.2.2_CANDIDATE_MANIFEST.txt

## Implemented and verified

- Empire workspace identity and navigation position retained.
- Live Chromium Empire smoke retrieved OHM tiles and rendered three distinct date-qualified boundary polygons before and after repeated timeline scrubbing; four raw tile render instances were deduplicated by OSM ID.
- Geofabrik catalogue measurement: one successful live run measured nine top-level extracts totalling approximately 91.0 GB. The latest repeat was unavailable; remeasure before acquisition.
- Explicit selection/confirmation, disk preflight, resumable PBF transfer, provider MD5 when available, local SHA-256, PyOsmium streaming import, bounded SQLite/RTree storage, regional ownership, safe snapshot pruning, progress and pause/resume.
- Failed/paused regional acquisition now updates sync-state records.
- Python syntax and 82 unit/regression tests, Node source regressions, Chromium and Edge browser acceptance passed.
- Live OSM/OurAirports, EONET/TLS, OpenFreeMap glyph, OHM Overpass/terrain, Wikidata/Commons and ADS-B.lol smoke checks passed.
- Windows installer and portable package passed. The Windows lifecycle test used the retained 1.2.1 installer, verified app-data/SQLite/WebView profile preservation, then tested clean install and uninstall.
- Windows installer, portable ZIP and Windows x64 ZIP integrity and SHA-256 were independently verified.

## Remaining gates

1. User acceptance of the 1.2.2 candidate remains pending.
2. No regional PBF was downloaded/imported. Before any import, review the local catalogue and disk preflight; request explicit approval for a small representative region.
3. Measure sparse location-index and final SQLite/RTree growth from that authorised sample before considering the 91 GB full-world PBF payload.
4. The current bulk manager covers OSM infrastructure only. A universal Offline Data Manager and additional static-source adapters remain future work; use the readiness register for source-specific cache scope.
5. Remeasure Geofabrik immediately before acquisition; provider access was intermittent across the live checks.
6. Verify user-specific Empire timeline behaviour on the user's own installation; automated Chromium rendering passed, but this does not replace user acceptance.

## Important boundaries

- No full-world or regional PBF download has been started by development or CI.
- No paid data providers or API keys introduced.
- Do not re-enable automatic viewport Overpass acquisition.
- Do not merge to a protected branch, publish, deploy or designate a final release without separate user approval.

## Latest workflow evidence

- Linux validation: https://github.com/Lord-Retrospect/Context/actions/runs/52655091995, artifact 18200998981.
- Windows desktop: https://github.com/Lord-Retrospect/Context/actions/runs/52655091891, artifact 18201945639.
- Exact hashes and test limitations are recorded in the candidate manifest and workflow-generated reports.

---

# Current handover — Context 1.2 development

**Date:** 29 December 2026  
**Branch:** `context-1.2-dev`  
**Base:** `aea134301fa15d784bfcf44f81823dd1f777626a`  
**Recorded HEAD at handover update:** pending final verification after this documentation commit.  
**User authorisation:** development approved; large global download explicitly not approved.

## Version identity
- Product/runtime version: `1.2`.
- Tauri/Cargo semver package metadata: `1.2.0`.
- Main installed application window title and shortcut identity: `Context`, without a version suffix.

## Immediate operating boundary
Do not include or start a large global data download. The 1.2 candidate includes a manual four-region sample preflight and persistent local-cache architecture, but no global feature acquisition. Sample-derived byte ranges are low-confidence scenarios based on uncompressed Overpass JSON and SQLite/RTree growth, not the future compressed global extract. Any future download requires a separate measured preflight and explicit user approval.

## Implemented source work
- Global SQLite cache schema, RTree spatial index/fallback, transactional upsert, local bbox query endpoint.
- Infrastructure map reads from local cache only; in-memory features are bounded to the current viewport while persisted browser/global cache records are preserved.
- Daily Taginfo metadata refresh plus manual four-region geometry sampling; UI displays low-confidence high-overlap/no-overlap payload, DB and required-free-disk scenarios. Actual compressed global download size remains unknown.
- Expanded OSM tag selectors and relation/closed-way geometry handling.
- Empire map/timeline with OHM dated empire/union admin_level=1 and explicit imperial/subordinate border_type filters, terrain reference overlay, date-qualified Wikidata facts, Commons-verified P94 heraldry and attributed Wikipedia summaries.
- Spaceport capability popup and Wikidata P154/Commons licence-verified entity logo resolver; verified logo can replace neutral marker.
- Windows workflow extension for installer and portable browser ZIP.

## Known incomplete work
1. Validate live Taginfo and OpenHistoricalMap/Overpass sources; verify CORS, imagery and Commons logo marker rendering.
2. Verify the implemented OHM admin_level=1/border_type Empire classification against live historical records; coverage is incomplete, and heraldry pattern is currently applied to the selected boundary only.
3. Validate the implemented cluster changes: single-category outline colour, centred icon, mixed-category grid, event man-made group inclusion, orbital category handling, selection/zoom behaviour.
4. Revalidate aircraft query restrictions, request budget persistence, loading/progress and provider response.
5. Run Python, Node, browser, live-provider and Windows installer/portable workflows; inspect logs and artefacts.
6. Verify app/window/shortcut identity and full 1.2 version metadata.
7. Update validation report with actual results; distinguish automated/live/manual checks.
8. Obtain user testing. Do not infer user acceptance from green CI.

## Latest Actions runs at time of this handover
- Validation run `52509341961` failed at module-mode JavaScript syntax due duplicate `source` declaration; fixed in `bab911ce321f920ec59b47b53b15efbe18dc9de0`. Python compile passed; Node/browser tests skipped.
- Windows run `52509341878` passed resource staging and both server executable builds, then failed at Tauri because version `1.2` was not semver and Rust cache was pointed at repository root. Fixed with `1.2.0` and the Tauri workspace cache path. No package was produced.
- Corrected-source Actions runs: validation `52510288597` and Windows desktop `52510288736` were pending at the last check. Inspect their jobs and logs before claiming results.

## Governing documents
- `Docs/Development/CONTEXT_1.2_IMPLEMENTATION_BRIEF.md`
- `Docs/Development/CONTEXT_1.2_CORRECTION_REGISTER.md`
- `Docs/Development/CONTEXT_1.2_ACCEPTANCE_CRITERIA.md`
- `Docs/Development/CONTEXT_1.2_VALIDATION_REPORT.md`

The previous 1.1/1.1.1 handover material remains below for historical continuity and is superseded by this section.

---

# Context 1.1 — development handover

**Current branch:** `context-1.1-dev`  
**Stable baseline:** Context 1.0 release `v1.0`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.  
**Release status:** Built development/validation candidate. User acceptance pending. No release approval.

## Read these records first

1. `Docs/Development/CONTEXT_1.1_MANDATE.md` — recovered full 1.1 mandate from the preceding development thread.
2. `Docs/Development/CONTEXT_1.1_IMPLEMENTATION_STATUS.md` — implemented work, actual validation results and limitations.
3. `Docs/Development/CONTEXT_1.1_CORRECTION_REGISTER.md` — requirement-by-requirement status.
4. `Docs/Development/CONTEXT_1.1_ACCEPTANCE_CRITERIA.md` — user acceptance checklist.
5. `Docs/Development/CONTEXT_1.1_SOURCE_ASSESSMENT.md` — free/open source findings and live provider evidence.
6. `Docs/Development/CONTEXT_1.1_VALIDATION_PLAN.md` — test evidence and reporting boundaries.
7. `Docs/Releases/CONTEXT_1.1_CANDIDATE_MANIFEST.txt` — artifact IDs, hashes and workflow runs.
8. `Docs/Development/CONTEXT_CURRENT_STATE.md` and `CONTEXT_CHANGELOG.md` — current project state and chronology.

## GitHub source of truth

- Repository: `Lord-Retrospect/Context` (public).
- Work branch: `context-1.1-dev`.
- Protected baseline: `main`, still at 1.0 commit `6e665c8bdd101ac531bac97af608b988169f37f1`.
- Source tree: `Source/App`.
- Latest application-source change in the validated candidate: `6837b84b54cd90271b6279412350d06c099ba7af`.
- Do not reset, recreate or rebase the development branch. Continue from its current HEAD.
- Do not merge to `main`, publish a GitHub Release, deploy or designate a final release without explicit user approval.

## Verified candidate artefacts

### Windows desktop installer and package

- Actions run: [52451265184](https://github.com/Lord-Retrospect/Context/actions/runs/52451265184)
- Artifact ID: `18114414738`, name `Context-1.1-Windows-desktop-94`.
- Contains the NSIS setup executable, standalone executable, Windows ZIP package, validation report and SHA256SUMS.
- Installer SHA-256: `d9e36635689b31eea137bce878260ced589c75db5c3d6f787bb2ea09c1722f66`.
- Executable SHA-256: `b6c57d433256e0ac8d7f3b364c0c755c2444d1efadf9a63218c966721022447d`.
- Windows ZIP SHA-256: `0c2aead4dce1ec58754fafd64f6a0e2e6444677b0666fbfba99a6107b4dfb837`.
- All three checksum entries were verified against the downloaded Actions artifact; the inner Windows ZIP passed integrity testing.

### Source validation ZIP

- Actions run: [52454805342](https://github.com/Lord-Retrospect/Context/actions/runs/52454805342)
- Artifact ID: `18115589276`, name `Context-1.1-validation-171`.
- ZIP SHA-256: `757622b34488e3bfc7947eae67f26abb702ad193036fe6fc106c11027fd44e3d`.
- 139 files, 6,977,692 bytes; downloaded checksum matched and ZIP integrity passed.
- Chromium and Edge screenshots are included.

Use the artifact links on the corresponding Actions run pages to download. Artifact retention is 30 days from upload; download and keep a local copy before expiry.

## What has passed

- Python syntax and unit/regression suite.
- JavaScript syntax, Node classification/infrastructure/clustering/desktop/UI assertions.
- Chromium and Microsoft Edge browser acceptance.
- Aircraft visible-bounds viewport planner fixtures, including a global viewport.
- Live OurAirports public-domain CSV check.
- Earlier live Overpass smoke test: HTTP 200, 266 mapped elements in selected test areas.
- Tauri/Rust build, PyInstaller sidecar, NSIS installer, desktop shortcut, launch, local health, graceful close, owned server shutdown, saved-port conflict handling, preservation of an unrelated process, uninstall and shortcut removal.
- Source ZIP and Windows package integrity/checksum verification.

## Important limitations before user acceptance

- Latest Overpass run `52454805342` succeeded with HTTP 200 and 266 elements in selected test boxes. An earlier run `52451798507` failed because the hosted runner reported `[Errno 101] Network is unreachable`; that was a transient runner-network failure. OurAirports remained live.
- OSM returned zero cable, cable-landing and IXP features in the selected sample boxes. Global completeness is not established.
- No global aircraft registration/tail-number registry is integrated. ADS-B.lol coverage is receiver-dependent and provider-limited; its live retrieval was not tested in the latest run.
- Browser-to-desktop profile export/import has source-level tests only. It has not been exercised against the user's existing Edge profile or binary IndexedDB cache.
- Hosted Windows testing does not replace testing on the user's Windows PC.
- User acceptance is pending.

## User testing handover

1. Download the Windows desktop artifact from Actions run `52451265184`.
2. Verify the installer or package SHA-256 against the manifest before running it.
3. Install using the NSIS setup executable. Test first launch, map startup, standard window controls, server lifecycle, restart and uninstall.
4. Keep the existing browser-launched Context profile and data intact. The desktop profile is separate; use the in-app profile export/import only after reviewing the stated JSON-compatible IndexedDB limitations.
5. Work through `CONTEXT_1.1_ACCEPTANCE_CRITERIA.md` and record failures with screenshots and exact steps. Do not clear existing cache or force a full resync as a troubleshooting shortcut.
6. Return findings for correction on `context-1.1-dev`. Keep all fixes focused and rerun GitHub Actions.

## Release authority

This candidate is not user-accepted and not a final release. Do not merge, publish, deploy or mark final without explicit user approval.


## Context 1.1.1 — current user-testing handover (29 December 2026)

### Candidate and evidence
- Tested source snapshot: `context-1.1.1-dev`, commit `011d1b3f707f7a5fecafc60265d40c750307c0d7`.
- Validation run `52479407076` passed.
- Windows desktop build and upgrade run `52479407086` passed.
- Windows artifact ID `18126769722`: [download from GitHub Actions](https://github.com/Lord-Retrospect/Context/actions/runs/52479407086/artifacts/18126769722).
- Validation/source artifact ID `18125924725`: [download from GitHub Actions](https://github.com/Lord-Retrospect/Context/actions/runs/52479407076/artifacts/18125924725).
- Independently checked Windows installer SHA-256: `04899e0a0bdd7f76fee4737b3f553a2636c471e43cfe8a2a2bcceaf579b1165e`.
- Windows artifact ZIP SHA-256: `6cf6aa8a9f149f9cad8c667a98937db788a725d0b5db65c085d07dd5460d1f5f`.
- See `CONTEXT_1.1.1_VALIDATION_REPORT.md` for full test evidence, checksums, provider limits and remaining acceptance gaps.

### Installation and testing
1. Download the Windows desktop artifact from the link above. It contains the NSIS installer, standalone executable, combined Windows ZIP and `SHA256SUMS.txt`.
2. Verify the installer SHA-256 before running it.
3. Install over the existing Context 1.1 installation. The hosted Windows runner already passed a seeded in-place upgrade test, but the user's own PC test remains necessary.
4. Confirm Context 1.1.1 launches, shows the expected map and retained layer groups, and does not open a separate console window.
5. Test aircraft preview/query, Asset Finder registration lookup, map icon rendering, event/orbital/conflict clusters, zoom separation, cluster selection/details, infrastructure marker selection, Data Synchronization/Save Now, diagnostics and currency chart layout.
6. Test normal restart, cache/profile persistence and uninstallation. Do not clear existing cache or force a full resync as a troubleshooting shortcut.
7. Record any issue with exact steps and screenshots; corrections remain on `context-1.1.1-dev`.

### Known evidence limitations
- The automated browser suite verifies icon registration, composite cluster contents/counts and screenshots in Chromium and Edge. It does not yet exercise every cluster click/detail path or prove all geographic separation interactions.
- Responsive compact-header alignment, currency chart Y-axis positioning, offline Save Now/revisit behaviour and runtime diagnostics toggling are not fully measured end-to-end.
- Live provider smoke tests are bounded sample requests; they do not prove global completeness or ongoing provider availability.
- Hosted Windows upgrade testing does not replace user-machine acceptance.
- User acceptance and release approval remain pending.
