# Context 1.1.1 — development handover

**Current branch:** `context-1.1.1-dev`  
**Stable baseline:** Context 1.0 release `v1.0`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.  
**Release status:** 1.1.1 development/validation candidate in progress. User acceptance pending. No release approval.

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
