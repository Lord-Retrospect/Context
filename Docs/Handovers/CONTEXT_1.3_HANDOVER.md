# Context 1.3 handover (checkpoint 2027-01-01, Africa/Kampala)

- Repository: Lord-Retrospect/Context. Branch: `context-1.3-dev`, from `context-1.2.3.4-dev` at 974def2cb7dc994439361a70a37b89596f6977fb. The branch head is the checkpoint commit.
- `main` (6e665c8, 2026-12-28) declares a "Context 1.0" stable baseline and holds docs and archives. It was not used. Owner to confirm.
- Version strings: unchanged.

## Update 2 (2027-01-01 23:43 onward); supersedes conflicting lines below
- Owner: 1.0 is the stable release; 1.2.3.4 is the latest iteration and the correct 1.3 base.
- Owner: the four JPEG sheets are the icon source; no ZIP is coming. Do not wait for one.
- Timeline: service metadata is saved in CONTEXT_1.3_CLIOPATRIA_SERVICE_METADATA.json. The app sent a 2,477-character GET; ArcGIS Online is reported to answer long GETs with 404. Queries are now batched. NEXT CHECK: run the app with network access and confirm the timeline bar fills.
- Icons: `tools/extract_naval_icons.py` regenerates `assets/icons/naval/` (39 files plus manifest.json: 37 vessel types, strike group, spaceport).
- Spaceport: `ports-spaceports.png` is the supplied art; logo badge is offset up-right; only `controller` is badged. Check placement on a live map.
- Next action: Offline Data Manager size estimation (register item 5).

## Update 3 (2027-01-01); supersedes earlier next actions
- Estimate Size: `size_estimates.py`, `/api/offline-manager/estimate`, `summarizeEstimates` in page-datasets.mjs. Gaps in register item 5. Added to desktop/scripts/prepare_desktop.py required list.
- Tests: 153 Python pass, same 2 PyOsmium failures; Node all pass except context_090_browser_acceptance.mjs.
- Next action: register item 7, single Empire dataset (then item 8, window redesign).

## Update 4 (2027-01-01 about 23:55); supersedes earlier next actions
- Empire package stage 1: `Source/App/empire_package.py`; GET /api/empire/package; POST .../package/start {"confirm":true}; POST .../package/pause. Data in <data>/empire/package/. No UI yet.
- The public Git tag v1.2-dev holds v1.1 PMTiles only (to 1497), so acquisition uses the ArcGIS service, 508 snapshots.
- Not verified: a live download (host blocked here). To check on a connected machine: start the server, then POST start and watch `snapshots_done`.
- Rights to decide per component: Wikipedia summaries are CC BY-SA; Commons heraldry licences vary by file; OHM boundary tiles are not included in the package.
- Next action: Empire dataset card and progress on the Empire page and one Offline Data Manager entry (items 7, 8); then briefs, capitals, heraldry.

## Objective
Implement CONTEXT_1.3_MANDATE.md. Status per item: CONTEXT_1.3_CORRECTION_REGISTER.md.

## Done
- Chevron placement: `trackEmpireDetailsOffset` in `Source/App/app.js`; `--empire-details-top` in `styles.css`.
- Timeline failure handling: `load_cliopatria_timeline` in `empire_data.py` returns `stale` or `unavailable` (HTTP 200) and backs off (404: 1 h; other: 60 s, in memory). `app.js` handles `unavailable`.
- Test: `Source/App/Tests/test_context_130.py`.

## Validation actually run
- `python3 -m pytest -q Tests`: 150 passed, 2 failed (PyOsmium bulk tests; `osmium` is not installed here; same 2 failed before changes).
- `node --check app.js`: passed. `Tests/*.mjs`: all passed except `context_090_browser_acceptance.mjs` (failed before changes too; cause not investigated).
- Headless Chromium chevron geometry check (external hosts blocked).
- Not run: GitHub Actions, Windows, live providers.

## Findings
- 502 mechanism: the `/api/empire/cliopatria-timeline` route has no handler, so the generic handler turned the upstream HTTP error into 502.
- 404 cause: unknown. The service URL is `CLIOPATRIA_SERVICE_URL` in `empire_data.py`; `services2.arcgis.com` is blocked in the development sandbox. The map fallback uses the same URL.
- Africa coverage lead (unverified): `server.py` has an Africa-only Overpass provider; the Empire map code inspected adds no energy or port sources, so confirm which page the report refers to. Inspect `/api/infrastructure` and `/api/global-data/features` callers in `app.js`.

## Needed from owner
1. The naval icon ZIP and the spaceport icon ZIP. Only four JPEG reference sheets were received.
2. The result of opening the Cliopatria service URL + `?f=json` in a browser.

## Next action
Offline Data Manager size estimation (register item 5), unless the ZIPs arrive first.

## Resume commands
    cd Source/App
    PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider Tests
    for f in Tests/*.mjs; do node $f; done
Delete the `Source/App/data` folder that tests create; do not commit it.
Workflows are branch-filtered; none targets `context-1.3-dev`.


## Update 5 (2027-01-02); current Build 1.3 continuation

- Confirmed development branch: `context-1.3-dev`; the existing 1.2.3.4-derived implementation is retained.
- New user amendment: diagnose all map layers; oil/gas pipelines must be visible as actual line geometry, green only when explicitly operational, orange when out of service/damaged/decommissioned/under construction, neutral when status is unknown, and show record details only on selection. Terrestrial event markers must be geographically faithful; the large West African cluster is specifically under investigation.
- Source diagnosis: `GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=true` had disabled new viewport acquisition entirely, so enabled layers could only show existing cached records. The current correction restores cache-first, bounded viewport acquisition for explicitly enabled layers. Disabled layers are not reacquired, and no implicit full-world download is introduced.
- Pipeline source correction: expand Overpass selectors across `substance`, `content`, `product`, `commodity`, `resource`, `pipeline`, `pipeline:type` and lifecycle tags; normalize operational status; preserve line geometry and click-only details.
- Event correction: EONET previously averaged every geometry vertex to create one marker. Polygon/multipolygon markers now use a geometry-derived interior point; Point events retain their source coordinates; original geometry remains available. Tests cover concave polygons, holes, multipolygons, dateline crossing and lines.
- Continued earlier 1.3 work: optional unknown nationality; import merge preserving existing identities, provenance and newer verified positions; distinct IDs for historical formation dates; vessel/formation cross-navigation; naval source update-frequency disclosure; Empire capital date and boundary-snapshot warnings.
- Validation added: Python tests for all global cache-layer loader paths, pipeline selectors/status/line geometry, event geometry, naval imports and Empire package; Node checks for layer activation, cache preservation, pipeline rendering/click, shared icon zoom and existing map regressions. Six-continent preflight now reports layer counts. Bounded infrastructure and Empire live smoke checks are included in the validation workflow.
- An intermediate Actions run failed because the regression tests had been committed before their implementation files. Its Python log showed missing event-position helpers and the old pipeline selector/status behaviour. These are the precise failures being corrected; no passing result is claimed for that run.
- **Next:** commit the consolidated source/test/docs patch to this branch; inspect Actions logs; correct and rerun failures; verify Windows build, ZIP/installer, launch/health, checksum and artefacts. User browser testing remains pending. No release/merge/publication is approved.


## Update 6 (2027-01-02); supersedes the acquisition/event statements in Update 5

- Rechecked the exact branch source. Correction to Update 5: `MVP_INFRASTRUCTURE_ENABLED=true` and `GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=false` were already present. Bounded viewport acquisition for explicitly enabled layers was active; the earlier claim that `GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=true` disabled it was inaccurate.
- The actual cumulative global regional acquisition blocker was the 9 GB total-selection limit in the direct Geofabrik acquisition path and its UI precheck. This has now been removed. The 9 GB per-packet ceiling remains; the whole-globe planner splits larger parent extracts into smaller children. Maximum 50 selected extracts per batch, non-overlap, fresh size measurement, explicit confirmation, sequential imports and three-times-largest-packet plus 5 GiB disk headroom remain.
- Disk preflight now requires three times the largest sequential packet plus 5 GiB processing headroom, rather than summing all selected packet bytes as though every PBF were stored simultaneously; the requirement is rechecked before each packet. SQLite/index growth is still unmeasured and disclosed. No download was started.
- Pipeline diagnosis: bulk PBF imports previously kept OSM tags only inside `properties.tags`, while the map line colour/detail logic reads top-level properties. The importer now retains nested tags and flattens source tags, with a normalized `asset_status` field. Construction/lifecycle status is mapped; unknown remains neutral.
- Terrestrial event positioning retains the existing geometry-derived representative-point implementation. Event cluster radius is tightened to 28 px; orbital clustering remains at 48 px. The live audit now reports exact repeated positions and densest 2-degree cells to determine whether the West African concentration is source-data-driven or an aggregation artifact.
- Corrected stale 1.2.3.4 assertions in `context_1231_regressions.mjs`; backward-compatible profile import of 1.2.3.4 remains allowed.
- Last known Actions evidence before this correction: run 53245579279 failed at Node regression; Python 197/197 and syntax steps passed, but browser/live and Windows dependent jobs were skipped. Do not call this build validated.
- Next: commit all prepared blobs to `context-1.3-dev`, inspect the resulting diff, allow the branch-filtered validation and Windows workflows to complete, fix/retest any failures, verify artifacts/ZIP/checksum, then produce the Version 2 review. User testing remains pending; no release or protected merge is approved.


## Update 7 (2027-01-02); latest validation findings and corrections

- Consolidated source/test/docs commit `ef482d57272373c77b3002bb01e80569f0844cb3` is on `context-1.3-dev`.
- Actions run `53248555634`: syntax checks passed; Python suite 202/203. The sole failure was the lifecycle-only fixture `construction:man_made=pipeline`; the layer classifier now explicitly adds a pipeline feature for lifecycle-tagged records when commodity is energy-bearing or unknown. Explicit water/sewage-only content is still excluded.
- Actions run `53246928463`: Python and Node tests passed; Chromium acceptance failed on IndexedDB cache restoration. The app previously reused an in-memory cache snapshot for up to five seconds even when the browser test seeded IndexedDB directly. Enabled-layer cache reads now force a fresh read and reuse it for the subsequent refresh; browser test asserts at least six seeded infrastructure rows.
- The event cluster change is a presentation correction only. The live EONET density report is still required to determine whether the West African grouping is source-driven or caused by representative positions.
- Latest corrections are prepared but not yet committed/validated. Next: commit to the same branch, run Actions, diagnose/retest Python and Node, verify Chromium, live provider checks, Windows build/installer/portable ZIP, checksums and artefacts. No user acceptance, protected merge or release approval.


## Update 8 (2027-01-02): review and full validation run; supersedes earlier "pending" statements

- `4adeaac` passed Linux and Windows jobs in Actions run 53256001344. Some live-provider checks failed (non-blocking step).
- Evidence, fixes and remaining gaps: `Docs/Development/CONTEXT_1.3_VALIDATION_REPORT.md`.
- Next actions, in order: (1) rerun live pipeline/seaport samples; (2) decide on naval data sourcing/import; (3) fold the two extra Empire entries in the Offline Data Manager into one; (4) run a full Empire acquisition; (5) user acceptance testing.
- Release, merge and deployment remain unapproved.
