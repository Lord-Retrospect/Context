# Context 1.2 — Initial Validation Report

**Date:** 29 December 2026  
**Branch:** `context-1.2-dev`  
**Recorded source HEAD at report creation:** `4df1cd84ae3a72e71085cb2eab654d7218af529e` (subsequent commits may advance it).  
**Status:** Validation in progress; no candidate artefact or user acceptance claimed.

## Scope boundary
The user authorised development but explicitly stated that a completed build does not authorise a large download. No global geometry acquisition has been started. The 1.2 candidate is intended to contain only metadata preflight and local-cache architecture.

## Automated Actions
| Workflow | Run ID | Last observed status | Result |
|---|---:|---|---|
| Context 1.2 validation | 52509341961 | Failed | Python compile passed. Node module-mode syntax check failed because `ensureInfraGlyph` declared `source` twice. Fixed in commit `bab911ce321f920ec59b47b53b15efbe18dc9de0`. Node tests and browser tests were skipped. |
| Context 1.2 Windows desktop build | 52509341878 | Failed | Resource staging and both PyInstaller server executables passed. Tauri failed because version `1.2` is not valid semver; Rust cache also looked for Cargo.toml at repository root. Fixed by setting Tauri/Cargo version to `1.2.0` and configuring Rust cache workspace `Source/App/desktop/src-tauri -> target`. Installer and package tests were skipped. |
| Earlier desktop attempt | 52505962413 | Failed before job creation | Workflow YAML contained an unindented PowerShell here-string; corrected before the later run IDs. |

Verified from run 52509341961: `python -m compileall -q Source/App` passed. The module-mode JavaScript syntax check failed on a duplicate `source` declaration; that declaration has since been corrected. Node UI tests and browser acceptance did not run in that attempt.

Verified from run 52509341878: resource staging, silent server sidecar build and console-enabled portable server build passed. Tauri packaging failed on invalid semver metadata. The Rust cache action was also configured against the repository root instead of the Tauri Cargo workspace. Both configuration defects have been corrected. The workflow uploaded only a 447-byte failure report; no installer or portable package was produced.

Corrected-source runs have been created:
- Validation: `52510288597` (pending at last check).
- Windows desktop: `52510288736` (pending at last check).

Inspect the latest run attempts, job logs and artifacts before any result is marked passed.

## Implemented test coverage (not yet executed/verified)
- Python unit tests: global cache schema and local bbox reads; OSM geometry conversion; Empire date qualifiers/BCE/licence exclusion; spaceport Commons logo/licence handling.
- Node static/UI tests: Map Controls hierarchy, global data preflight, local-only reads, Empire integration, desktop and portable package checks.
- Live OpenHistoricalMap source smoke test: TileJSON fields and bounded Overpass count-only query; no bulk data download.
- Existing aircraft and terrestrial-event tests remain in the validation workflow.

## Known validation gaps
- No measured filtered global payload size.
- No measured temporary processing requirement or final global database/index size.
- No global dataset acquired; local global database schema is initially empty.
- No live coverage audit across all infrastructure categories.
- Empire layer is date-filtered admin-level-2 polygons, not yet an empire-only classification.
- Commons logo retrieval, CORS and per-feature marker rendering require live browser validation.
- Cluster visual requirements and aircraft restrictions require a focused audit.
- No Windows installer/portable ZIP has yet been verified as a usable artifact.
- User acceptance is pending.

## Artefacts
No verified Context 1.2 installer, portable ZIP or package checksum exists at the time of this report. The 447-byte Windows workflow failure-report artifact is diagnostic evidence only, not a distributable.

## Release authority
Do not merge to `main`, publish, deploy or designate a final release. A future global data download requires separate explicit approval.
