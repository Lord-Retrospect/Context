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
| Context 1.2 validation | 52507668060 | Pending | Not yet verified |
| Context 1.2 Windows desktop build | 52507668029 | Pending | Not yet verified |
| Earlier desktop attempt | 52505962413 | Failed before job creation | Workflow YAML contained an unindented PowerShell here-string; corrected before the newer run IDs |

No Python/Node/browser/installer test result is reported as passed until the relevant job logs and summaries are inspected.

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
No verified Context 1.2 installer, portable ZIP, checksum or release artifact exists at the time of this report.

## Release authority
Do not merge to `main`, publish, deploy or designate a final release. A future global data download requires separate explicit approval.
