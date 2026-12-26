# Context 0.8.7 — build report

**Status:** Implementation in progress. This is not yet a validated build candidate.  
**Branch:** `context-0.8.7-dev`  
**Baseline:** `context-0.8.6-dev` at `63fbf1677ae8f1bfadb7146d4c5ec07b3974771a`  
**Main:** unchanged at `50d3e2cc4c34691d92fc90d216ce58025b609e6d`.

## Baseline evidence
The latest 0.8.6 Actions run (51995278907) completed successfully. Edge and Chromium browser acceptance passed, 114 Python regression tests passed, and the candidate package passed ZIP integrity and required-file checks. Live-provider smoke checks reported 38 passed, 4 archived/unavailable and 0 failed. The four unavailable World Bank indicator responses were classified as archived, not successful. The baseline package artifact remains available on that run.

## 0.8.7 implementation register

| Area | Planned change | Current state |
|---|---|---|
| Ports | Airports, Seaports, Land Border Crossings | Taxonomy authored; import pipeline in progress |
| Energy | Renewable, Non-renewable, Energy Transfer groups in approved order | Taxonomy authored; import pipeline in progress |
| Comms | Five approved layers | Taxonomy authored; import pipeline in progress |
| Data acquisition | Local GeoJSON/CSV import; no runtime third-party API for new infrastructure | Server endpoints and UI importer authored; repeat imports merge by stable IDs; diagnostics flag stale/large/missing-resource datasets; validation pending |
| Events | Move earthquake, natural-event and weather reports to Events | DOM relocation logic authored; browser validation pending |
| Conflict reports | Remain in Situation Map | Preserved in relocation logic; browser validation pending |
| Tracking | Visible status, stop action, Reset View clears target | Authored; browser validation pending |
| Map labels | English default and post-style application | Authored; browser validation pending |
| Accessibility | No interactive descendants in summary | Layer group controls restructured; browser validation pending |
| Navigation | Remove numbering and update icons | Authored; browser validation pending |
| Layout | Compact headers and responsive controls | CSS changes authored; browser validation pending |
| Preservation | Keep existing caches and user data | No destructive cache operation introduced; regression validation pending |

## Data source and import constraints
The build does not bundle third-party infrastructure data. The user imports public GeoJSON/CSV files and must record source and licence. GEM, Geofabrik/OSM and OurAirports are identified as candidate public download sources. Dataset completeness is variable; CSV without coordinates/WKT and line assets without line geometry cannot be displayed as routes. Licensing is dataset-specific, and CC BY-NC restrictions must not be redistributed commercially. The app does not automatically fetch these sources.

## Validation status

The first 0.8.7 CI attempt (run 52009367298) passed JavaScript syntax and clustering checks but failed one new Python assertion because the test expected the wrong literal for the package data-exclusion condition. The assertion was corrected. The second attempt (run 52009611476) passed syntax/focused checks and all eight Python tests, but Edge browser startup exposed an early INFRA_KEYS reference in the initial state object. The third attempt (run 52009801281) passed JavaScript syntax and clustering checks but the strengthened static test found a second early reference in the saved-layer-preferences mapping. Both early references have now been removed; defaults are applied after INFRA_KEYS is declared while preserving saved layer preferences. Run 52010129026 subsequently passed Edge browser acceptance. Its package regression stage ran 10 tests but failed two stale assertions in Tests/test_context_083.py: that file still expected release 0.8.6 and a local-language default. The assertions have now been updated to 0.8.7 and English. The next attempt (run 52010926145) passed the updated legacy 0.8.3 expectations but failed one new static assertion that still expected the English option without its selected attribute. The assertion has been corrected to match the explicit English selection in the HTML. Edge browser acceptance, Chromium, live-provider smoke, package archive, extraction and launch checks have not yet completed on the current head.
- Repository baseline and branch creation: verified.
- Automated 0.8.7 tests: pending.
- Edge/Chromium browser tests: pending.
- Live-provider checks: pending.
- ZIP/package, SHA-256, clean extraction and launch smoke test: pending.
- Installation against the user's existing profile/data: pending user acceptance.
- Merge/deployment/final release: not performed and not authorised.

This report must be updated with exact commit IDs, Actions job conclusions/log evidence, package digest and limitations after validation.


Run 52011055292 passed syntax/focused checks but Edge browser acceptance timed out while exiting full-screen with Escape; the full-screen entry and preceding dashboard geometry/resize checks passed. The Escape handler has been changed not to cancel the browser's default Escape handling, and the test wait was extended to 10 seconds. The same correction set raises the browser file-import limit to 16 MB for the current approximately 12.8 MB global OurAirports CSV, with a 75 MB local JSON request cap and 100 MB merged-layer cap. The next run must verify these changes. Chromium, live-provider smoke, package archive, extraction and launch checks remain pending.


The subsequent Edge run (52011055292) failed at the Escape/full-screen exit assertion after full-screen entry and dashboard geometry/resize assertions passed. The application Escape handler no longer calls preventDefault before requesting exit, and the browser test now allows 10 seconds for the fullscreenchange transition. The local import path is now exercised in the extracted-package smoke test: initial storage import, stable-ID update/merge, append/preservation, stored-resource metadata, GET readback, rejection of point geometry for pipelines and acceptance of pipeline LineString geometry. The upload limit has been raised to 16 MB for the current OurAirports global CSV size; server request and merged-layer limits are 75 MB and 100 MB respectively.


Run 52011843767 passed syntax/focused checks but Edge acceptance again timed out at the post-Escape button-label assertion. The browser had exited full-screen (the wait for `document.fullscreenElement === null` succeeded); the remaining issue was the toolbar label not synchronising within five seconds. A dedicated `syncMapFullscreenButton()` helper now updates the label and aria state on fullscreenchange and directly after the fullscreen/exit promises, including the Escape path. The label wait is now ten seconds, and static regression checks cover the explicit synchronisation. A further CI run is required.


Run 52012386468 passed the full Edge browser acceptance suite. Package preflight passed JavaScript syntax, Python compilation, the 0.8.6 regression checks, terrestrial classification (27 cases) and the updated 0.8.3 suite (10 tests). It then stopped at Tests/test_context_082.py, which still hard-coded the 0.8.6 version. Inspection found equivalent stale release-identity checks in Tests/test_context_081.py and Tests/test_context_080.py; all three historical regression tests now target the 0.8.7 release identity. Chromium, remaining Python regression discovery, live-provider smoke, package creation, extracted launch/import smoke and artifact upload remain pending.


Run 52013349850 passed Edge and Chromium acceptance and the preflight suite, but the full Python regression discovery ran 122 tests and exposed 12 stale assertions across older test modules: they expected version 0.8.6, omitted the newly inserted Events navigation item, or asserted the former absence of infrastructure groups. The failures were in historical test expectations, not runtime code. Updated the affected test modules (051, 062, 064, 065, 070, 071, 084 and 085) to assert the 0.8.7 identity, agreed Events order, English default and the separation between legacy layer groups and the new INFRA_GROUPS. The full Python suite must be rerun before provider and packaging steps can proceed.
