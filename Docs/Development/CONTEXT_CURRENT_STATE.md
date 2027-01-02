# Current state — Context 1.3 development (2027-01-02)

## Current checkpoint

**Application:** Context 1.3 (unreleased validation candidate; not a release).  
**Repository:** `Lord-Retrospect/Context`.  
**Development branch:** `context-1.3-dev`.  
**Baseline:** 1.3 work continues from the existing 1.2.3.4-derived branch; the original source history and accepted implementation are retained.  
**Implementation commit:** To be recorded after the consolidated Build 1.3 patch is committed.  
**Validation:** Pending the next GitHub Actions run. An earlier intermediate run failed because newly added regression tests were pushed before their implementation; its failures are being addressed in the consolidated patch and must not be treated as a final validation result.  
**User acceptance:** Pending.  
**Release approval:** Not granted.

### Current Build 1.3 implementation scope

- Preserve the existing Estimate Size and preflight behaviour: no request-body downloads for estimates, no fabricated zero sizes, shared URLs counted once, cached bytes and available disk shown, and extraction/import growth disclosed as unknown when providers do not publish a reliable figure.
- Keep Empire as one indivisible offline package. Completeness requires boundaries, polity index, briefs, date-qualified capitals and licence-verified heraldry. Undated capital records are not treated as current; missing boundary years are explicitly disclosed.
- Preserve naval source provenance and historical positioning. Unknown nationality is valid without a flag. Imports merge provenance and retain newer verified positions; different historical formation dates require distinct identifiers. Vessel and formation records navigate between one another.
- Restore bounded viewport acquisition for explicitly enabled infrastructure layers. Restore existing SQLite and browser caches first; disabled layers are skipped; each tile remains geographically bounded; no implicit full-world acquisition is introduced.
- Expand oil/gas pipeline source-tag recognition and lifecycle handling. Render actual line geometries; show green only for explicitly operational assets, orange for explicitly inactive/damaged/under-construction assets and neutral grey for unknown status. Details appear on selection.
- Replace vertex-averaged terrestrial event markers with geometry-derived representative points. Point observations retain source coordinates; polygon/multipolygon markers must lie inside the source geometry; original geometry remains available for rendering.
- Reconcile icon zoom across terrestrial, aircraft, orbital, naval and infrastructure layers using the shared individual and cluster scale expressions.

### Validation plan

1. Python compile and full unittest discovery, including new infrastructure, event geometry, naval import and Empire package tests.
2. Node regression suite, including 1.3 layer acquisition, line rendering/click, shared icon zoom and existing 1.2.3.1/1.2.3.4 regressions.
3. Chromium browser acceptance and visual map checks at multiple zoom levels.
4. Bounded live-provider checks: NASA EONET, six-continent OpenStreetMap sample with per-layer counts, regional infrastructure/pipeline samples, naval source availability, Empire timeline/boundary/terrain checks.
5. Windows desktop build, launch/health, archive integrity, checksum and preservation checks.
6. Record all workflow run IDs, artefact locations, checksums and untested requirements. User testing remains separate from automated validation.

**Important limitations:** A successful live sample does not prove complete global coverage. Unknown pipeline status is not classified as operational. Provider outages, missing tags, and absent local cache records remain visible as data limitations. Raw CSV/GeoParquet naval ingestion is not part of this build; normalized JSON import is supported. No full-world infrastructure or Empire acquisition is initiated by validation.

---


## Current: Context 1.3 in progress (2027-01-01)
Branch `context-1.3-dev`. Early stage, not a candidate. See `Docs/Handovers/CONTEXT_1.3_HANDOVER.md` and `CONTEXT_1.3_CORRECTION_REGISTER.md`. The sections below are historical.

**Application:** Context 1.2.3.1 corrective candidate; not released.  
**Branch:** `context-1.2.3.1-dev`.  
**Source baseline:** Context 1.2.3 development baseline `b40656e58c28b542e629f95a24bf50425de86871`.  
**User approval:** All 13 corrections in the 1.2.3.1 diagnostic report are approved; version-label and Sync Now additions are also approved.  
**Current implementation:** Sync Now has an item-level status checklist; Local Data Cache links directly to Offline Data Manager; the Data navigation label is now Offline Data. Version identity is being aligned across the app, local server, launcher and Tauri desktop wrapper.  
**Validation:** The 1.2.3.1 Actions workflows must complete successfully before these changes are treated as validated.  
**Offline acquisition:** The selected regional PBF payload ceiling is 9,000,000,000 bytes. The nine top-level Geofabrik catalogue extracts were previously measured at about 91.0 GB combined; this is not the permitted selected-download size. Temporary index and final SQLite/RTree growth remain unmeasured. No full PBF acquisition has been run in CI.  
**Staged patch status:** The four `.b85` files under `.github/patches` decode only to an incomplete XZ stream ending inside an `app.js` unified diff. The stream was not applied. Corrective work is being made against the checked-in source directly.  
**User acceptance:** Pending.  
**Release approval:** Not granted.

---

## Historical 1.2.2 validation record

## Context 1.2.2 historical development record

**Application:** Context 1.2.2 development/validation candidate; not released.  
**Branch:** context-1.2.2-dev.  
**Application source commit:** 04274dddf445f42d54c37ec298d3f1e2f12fcdbf.  
**Corrective baseline:** 93df38eb6211ab11311bce658d9c39acfdc09f7d (Context 1.2.1).  
**Linux validation:** run 52655091995 passed; 82 Python tests, Node regressions, Chromium, Edge and bounded live-provider checks.  
**Windows desktop:** run 52655091891 passed; installer, portable launch, 1.2.1 in-place upgrade, data/profile preservation, clean install and uninstall.  
**User acceptance:** pending.  
**Bulk PBF acquisition:** capability implemented; no PBF downloaded or imported.  
**Release approval:** not granted.

## Current implementation

- Workspace name is **Empire**, positioned between Statistics and Events.
- Live Chromium Empire smoke retrieves actual OHM vector tiles and renders **three distinct date-qualified boundary polygons** before and after repeated timeline scrubbing. Four raw tile render instances are deduplicated by OSM ID; the browser reports no page errors.
- Geofabrik catalogue lists nine top-level, non-overlapping regional extracts. A successful live check in run 52653416006 measured 91,003,218,609 bytes (about 91.0 GB / 84.75 GiB) of compressed PBF payload. The final repeat in run 52655091995 was unavailable; remeasure immediately before acquisition.
- Bulk acquisition requires explicit selection and confirmation; includes disk preflight, resumable transfer, optional provider MD5, local SHA-256, PyOsmium streaming import, bounded SQLite/RTree writes, regional ownership, progress and pause/resume.
- Failed and paused imports update regional sync-state records instead of leaving them marked as processing.
- PyOsmium and bulk-acquisition modules are included in Windows packaging.
- Windows upgrade workflow installs the retained 1.2.1 baseline before testing the 1.2.2 in-place upgrade.
- Application, profile, server, browser and Tauri version identity is 1.2.2.
- Source-specific persistent caches and non-bulk live sources are documented in CONTEXT_1.2.2_OFFLINE_DATASET_READINESS.md.

## Verified limitations

- The 91.0 GB figure is PBF payload only. Temporary sparse location-index and final SQLite/RTree growth remain unmeasured until a representative regional import is benchmarked.
- No regional or full-world PBF was downloaded or imported in CI. No PBF is bundled in the installer or validation archive.
- Geofabrik size measurement has passed, but provider availability was intermittent; the local catalogue must be remeasured before a transfer.
- The bulk manager covers approved OSM infrastructure only. It is not a universal offline downloader; see the source readiness register.
- Live browser validation verifies the application's browser path for OHM tiles. A direct Python tile request receives HTTP 403 from the hosted runner, while Chromium successfully retrieves and renders the tiles.
- User acceptance remains pending. No merge, publication, deployment or final release is authorised.

## Current candidate artefacts

- Linux validation run: 52655091995, artifact 18200998981.
- Windows desktop run: 52655091891, artifact 18201945639.
- Validation candidate ZIP SHA-256: b8230d6b0e17414eea414684bdd9c05f6cefbfe31a8ddb376241f9fed0c04535.
- Windows installer SHA-256: c57b1be6f37e1cba0552db7f008ce129ee021b63ac71dcff821a0c4d28900e78.
- Windows portable ZIP SHA-256: f7180fd1df990a140be85baafb87c8c0d3f9b7d1d6d2aba997922b101761426d.
- Windows x64 package SHA-256: afc8d002e456c1c619664cde9cdc64aad10515d8e0916f19e1a520e1b358f3a7.

## Governing 1.2.2 documents

- Docs/Development/CONTEXT_1.2.2_IMPLEMENTATION_BRIEF.md
- Docs/Development/CONTEXT_1.2.2_CORRECTION_REGISTER.md
- Docs/Development/CONTEXT_1.2.2_ACCEPTANCE_CRITERIA.md
- Docs/Development/CONTEXT_1.2.2_OFFLINE_DATASET_READINESS.md
- Docs/Releases/CONTEXT_1.2.2_CANDIDATE_MANIFEST.txt

---

# Current state — Context 1.2.1 corrective development

**Application:** Context 1.2.1 corrective candidate; not released.  
**Baseline:** Context 1.2 candidate, `context-1.2-dev`, commit `89d882cbb2e1f318fd9e709b1d8675b981d58540`.  
**Development branch:** `context-1.2.1-dev`.  
**Stable release baseline:** Context 1.0, `main`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.  
**User acceptance:** Pending.  
**Large global download:** Not authorised, not included and not started.  
**Release approval:** Not granted.

## User-reported 1.2 defects and corrective work

The user reported that Empire timeline overlays did not remain visible, infrastructure features disappeared after zoom/pan, ports data was incomplete, aircraft queries showed zero over Florida, NASA EONET failed TLS certificate validation, OpenFreeMap glyph requests returned 404, and OHM static raster terrain requests returned 404.

The 1.2.1 correction branch currently includes:
- Empire navigation moved to between Statistics and Events.
- Infrastructure loader rehydrates existing `infra:` IndexedDB tile-cache records and merges them with SQLite local-global-cache results.
- Infrastructure feature merging no longer discards previously cached records when the viewport changes. Enabling a layer immediately schedules a local cache read, without requiring a pan/zoom. MapLibre performs viewport clipping at render time.
- Cache diagnostics distinguish existing browser tile-cache features from SQLite global-cache record counts and database size.
- NASA EONET successful responses are persisted to disk. A verified TLS/provider failure serves the last successful payload as stale, clearly marked; with no saved data it reports unavailable. Certificate and hostname verification remain enabled.
- OpenFreeMap glyph requests are mapped to supported Noto Sans Regular/Bold stacks.
- Empire timeline status reports the number of rendered date-qualified boundary polygons for the selected year/current view; OHM boundary vector tiles are persisted in the IndexedDB tile cache and reused across timeline filtering/restarts.
- Empire Terrain Shading uses the same cached Mapzen Terrarium DEM hillshade source as the main map instead of OHM static raster tiles.
- Aircraft query diagnostics distinguish raw provider results, military/unknown eligible records and commercial/private records intentionally excluded from the general query.
- A Florida 250 NM ADS-B.lol live smoke test has been added.
- No full-world dataset is downloaded or bundled. No viewport-based geographic acquisition is enabled.

## Data-coverage limitation

The 1.2.1 corrections restore records already present in the user's browser IndexedDB cache and read any existing records in the SQLite global cache. They do not populate missing global data. The 1.2 global SQLite database was intentionally left empty pending separate download approval. Layers without cached records will remain empty until an explicitly approved acquisition populates them. Cache diagnostics now distinguish these cases.

## Validation status

The first 1.2.1 validation run `52579786144` failed only in three inherited tests that still asserted the 1.2 version string. Those stale assertions were updated to 1.2.1 and a new validation/Windows build pair is running on the latest branch commit. No claim of full validation is made until those runs complete.

## Governing corrective documents

- `Docs/Development/CONTEXT_1.2.1_CORRECTION_REGISTER.md`
- `Docs/Development/CONTEXT_1.2_VALIDATION_REPORT.md` (previous 1.2 candidate evidence)
- `Docs/Development/CONTEXT_1.2_IMPLEMENTATION_BRIEF.md`
- `Docs/Development/CONTEXT_1.2_ACCEPTANCE_CRITERIA.md`

---

# Current state — Context 1.2 development

**Application:** Context 1.2 development candidate; not released.  
**Application source commit used for the verified build:** `a3124c8bba89e8d36b297250e1a4c059e8747fa9`.  
**Development branch:** `context-1.2-dev`.  
**Stable baseline:** Context 1.0, `main`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.  
**Automated validation:** Passed, run `52557594866`.  
**Windows installer/portable build:** Passed, run `52557594918`.  
**User acceptance:** Pending.  
**Large global download:** Not authorised, not included, and not started.  
**Release authority:** No merge, publication, deployment or final-release approval.

## Context 1.2 delivered scope

- Map Controls hierarchy and approved infrastructure layer scope implemented.
- Global persistent SQLite cache schema, RTree spatial index with fallback, transactional upsert and local bounding-box query path implemented.
- Infrastructure viewport movement, zooming and toggles use local cache reads in 1.2 local-only mode.
- Metadata preflight and four-region sample measurement implemented. The full-world acquisition endpoint remains fail-closed.
- Empire workspace and 1991-default timeline implemented with dated OHM boundary filtering, linked Wikidata metadata and Commons reuse checks.
- Spaceport records expose capability and operator/controller metadata; verified official logo resolution uses Wikidata/Commons and falls back when a logo cannot be verified.
- Composite clustering refinements implemented: category-coloured single-category outline, centred single icon and mixed-category icon grid.
- Aircraft query remains user-initiated, with provider radius capped at 250 NM and persistent app-level request-budget logic.
- Windows installer and portable browser package produced; no global dataset is bundled.

## Verified validation results

- Python syntax compilation, JavaScript syntax checks, Python unit/regression tests and Node regression tests passed.
- Chromium and Microsoft Edge browser acceptance passed, including the Empire map/timeline interaction using controlled tile fixtures.
- 53 approved atlas icons registered; event, orbital and conflict cluster fixtures passed at zoom levels 2, 6, 10 and 14.
- Windows upgrade, app-data/SQLite/WebView2 preservation, portable launch/shutdown, clean install, launch and uninstall checks passed.
- Live OSM/Overpass bounded query returned 266 records across six tested categories.
- Live ADS-B.lol 250 NM query returned 508 aircraft; an exact registration query returned one live observation.
- NASA and ESA logo metadata returned verified public-domain assets with attribution.
- OHM Overpass returned 121 candidate relations, but TileJSON and terrain endpoints returned HTTP 403 from the hosted runner. The Empire UI passed with fixtures; live tile delivery remains unverified.
- A separate bounded preflight run measured 885 features across four sample regions, approximately 1.06 MiB of JSON responses and 1.21 MiB of temporary SQLite/RTree data. Confidence is low; this is not a global-size estimate.

## Verified build artifacts

- Windows Actions run: `52557594918`; artifact `Context-1.2-Windows-desktop-231`, ID `18161310281`.
- Outer artifact size: 75,159,132 bytes.
- Outer artifact SHA-256: `0c4aacb46383f1994dd88eb4a49c13601ea08d8be8fa59df922c86d1355a8192`.
- Installer SHA-256: `c95825a46d6596e2ee4f9c41c320cd57f403ce399424e9bef6b1dd2ac5ab0be9`.
- Portable ZIP SHA-256: `694e8e44e57d3f927ed2da081fae761cfb570b7ea4861cc089e897dc78c629f5`.
- Combined Windows ZIP SHA-256: `48abade3e4945ec2430ac71bb67c6bc5004a3a801fb8816a86a676b41bc5f902`.
- Outer ZIP and nested ZIPs were independently checked; all three contained SHA-256 values matched.

## Current limitations and next step

- Actual global download size, final database/index size and worldwide completeness remain unverified. The user will review the preflight and decide whether a large download is authorised later.
- OpenHistoricalMap tile/terrain delivery must be tested from the user's network; the hosted runner's 403 is not conclusive about user-side access.
- User must install and test the Windows installer and portable package. Record feedback and correct defects before any release decision.
- Do not merge, publish, deploy or mark the build user-accepted without explicit approval.

## Governing documents

- `Docs/Development/CONTEXT_1.2_IMPLEMENTATION_BRIEF.md`
- `Docs/Development/CONTEXT_1.2_CORRECTION_REGISTER.md`
- `Docs/Development/CONTEXT_1.2_ACCEPTANCE_CRITERIA.md`
- `Docs/Development/CONTEXT_1.2_VALIDATION_REPORT.md`

---

# Context — Current State and Source Baseline

**As of:** 29 December 2026  
**Current development version:** Context 1.1.1  
**Current development branch:** `context-1.1.1-dev`  
**Release status:** Development/validation candidate only; not user-tested or approved for release.

## Verified 1.0 baseline

- Repository: `Lord-Retrospect/Context` (public).
- Stable release: `v1.0`, published 28 December 2026.
- Baseline commit: `6e665c8bdd101ac531bac97af608b988169f37f1`.
- Baseline archive: `Source/Releases/Context-1.0.zip`.
- Archive size: 6,971,576 bytes.
- SHA-256: `fed0b50a6d3d54ad93195bb062ace952679b995c1b327c8937e078cecb909172`.
- Development branch `context-1.1-dev` was created from the 1.0 baseline. `main` has not been changed by 1.1 work.
- The verified source was extracted into `Source/App` through GitHub Actions; the source inventory is `Docs/Development/CONTEXT_1.1_BASELINE_INVENTORY.txt`.

## 1.1 work completed in source

- Recorded the recovered mandate, acceptance criteria, source assessment and correction register.
- Added requested energy, communications and transport layer hierarchy.
- Added OurAirports public-domain airport/airfield supplementation to OSM.
- Added OSM ODbL and source provenance metadata; removed PeeringDB and ADS-B.fi integrations; removed the unverified ADS-B.lol registration endpoint.
- Added pipeline/cable popup metadata, explicit facility-link evidence and status styling.
- Extended terrestrial event composites to split into geographic clusters at closer zoom.
- Improved F-5 and KC-135/K35R/K35E aircraft classification, metadata confidence and explicit operating-country flags.
- Restricted tail-number search claims to live aircraft records for current visible map bounds; no global registry is integrated.
- Updated dropdown ordering and map attribution.
- Added local profile export/import for browser-to-desktop migration.
- Added Tauri 2 desktop shell, Python sidecar, stable loopback origin, single-instance guard, token-authenticated graceful shutdown, process cleanup, diagnostics and NSIS packaging configuration.
- Added Actions workflows for Linux/browser validation and Windows desktop build/lifecycle checks.

## Verified Actions and artefacts

- Source retrieval run `52387225118`: success; verified-source artifact `18086634185`.
- Source bootstrap run `52387673886`: success; source extracted into `Source/App`.
- Linux/browser validation run `52454805342`: success; Python, JavaScript, Node, Chromium and Edge checks passed; source ZIP 139 files, 6,977,692 bytes; ZIP SHA-256 `757622b34488e3bfc7947eae67f26abb702ad193036fe6fc106c11027fd44e3d`; artifact `18115589276`.
- Latest Overpass run `52454805342`: HTTP 200, 266 mapped elements in representative test boxes; OurAirports returned 52 London-area records. Run `52451798507` had a transient hosted-runner network failure; later runs recovered.
- Windows desktop run `52451265184`: success; Tauri/Rust and sidecar build, NSIS installer, install/launch/health/shortcut, graceful shutdown, saved-port conflict protection, unrelated process preservation and uninstall passed; artifact `18114414738`.
- Windows installer, executable and package ZIP checksums matched the downloaded artifact's `SHA256SUMS.txt`; inner ZIP integrity passed.
- Source and Windows artifacts, exact hashes and run IDs are recorded in `Docs/Releases/CONTEXT_1.1_CANDIDATE_MANIFEST.txt`.
- User acceptance has not started. This is a development/validation candidate only.

## Outstanding source and validation limitations

- No global tail-number registry is integrated. Tail search is limited to current visible-map aircraft records returned by ADS-B.lol; receiver coverage and provider request limits can produce partial results.
- ADS-B.lol live retrieval was not exercised in the current Actions validation run.
- OSM infrastructure coverage is uneven. In selected test boxes, submarine cables, cable landing stations and IXPs returned zero matching features. This does not prove those assets do not exist.
- Overpass succeeded in earlier smoke tests but was unreachable from a later hosted runner. Live endpoint availability is intermittent.
- GEM and IEA GIS remain unintegrated candidates pending dataset-specific licence and coverage verification. GEM solar tracker has mixed licence rows; CC BY-NC records are excluded from redistribution.
- Browser-to-desktop profile export/import has source-level regression coverage only. The user's existing Edge profile and binary IndexedDB cache have not been migrated/tested.
- Hosted Windows lifecycle checks do not replace installation and acceptance testing on the user's PC.

## Release control

No merge to `main`, GitHub Release publication, deployment or final-release designation is authorised without explicit user approval.

## Historical 0.4.5 state (superseded)

The following material is retained as historical context for the early project baseline. It does not describe the current 1.1 development state.

**As of:** 23 December 2026\
**Current release:** 0.4.5\
**Next release:** 0.5 (authorised scope; not yet built)

## Source baseline

  --------------------------------------------------------------------------------------------------------
  Item                                Recorded value
  ----------------------------------- --------------------------------------------------------------------
  Archive                             `Context_0.4.5.zip`

  Project Library path                `/Context App/Context_0.4.5.zip`

  Library file ID                     `libfile_82830990306881918b0189caf9cce769`

  Library version                     2

  Recorded size                       589,139 bytes

  Sidecar                             `Context_0.4.5.sha256.txt`

  Sidecar digest                      `3974c619b5bc30d90cdbe50fc2aa25ea8769ac408615cca6bd0408462263dd15`

  Digest status                       Recorded in sidecar; not independently recomputed from archive bytes
                                      in this conversation

  0.4.5 source archive                `Context_0.4.4.zip`

  0.4.4 source digest in 0.4.5 report `c30d143d87b15a9e6020aa5ad3a9e97e3921afbeb94e096e3608030a9e3eb075`
  --------------------------------------------------------------------------------------------------------

**Important:** The user confirms they have independently backed up all
source archives on their computer. The 0.4.5 archive exists in the
Project Library, but the available Files materialisation route returned:
`This Project file does not have an authorized raw-byte materialization path.`
This is an access-path failure, not evidence that the archive is
missing. Do not ask the user to upload the archive again merely to retry
this same route. The user plans to upload a single ZIP containing
historical builds and the latest release when the upload allowance
permits.

## Runtime and persistence

-   Windows local app launched by `START.bat`.
-   Local origin: `http://127.0.0.1:8787`.
-   Local SQLite database under `data`.
-   Geographic IndexedDB cache and layout preferences are
    browser-profile/origin scoped.
-   Preserve existing `data`, SQLite, IndexedDB and localStorage.
-   Keep same Edge profile and origin.
-   Never clear site data or force full resync as a routine upgrade
    action.

## Confirmed 0.5 scope

### Navigation

Exact order: 1. Situation Map 2. Domain Query 3. Commodities 4. Currency
5. Statistics 6. News 7. Data

Merge Country Profiles into Statistics. Rename World Statistics to
Statistics. Update all numbering, headings, labels and breadcrumbs.

### Statistics defects

-   CO₂ emissions per capita not loading.
-   Energy use and energy use per capita always show "No published
    value".
-   Previous World Bank error: indicator ID 120 invalid parameter value.
-   Graph remained on Afghanistan despite selecting another country or
    World.
-   0.4.5 mocked fallback test passed but live behaviour remains
    unresolved.
-   Bind all metrics/graphs to selected country; World selection must
    work.
-   Add graph hover details and meaningful axis labels/units.

### Situation Map layout

Preserve accepted default: - Sync top. - Map and controls
side-by-side. - Operational tools row below. - Space Station Finder and
Point Weather at opposite ends. - Four counters between them:
earthquakes, natural events, conflict records, global weather alerts. -
Detailed reports lower. - All relevant widgets/counters/report windows
movable and resizable. - Preserve custom dimensions/positions where
persistence exists. - Conflict report currently resizes; other three
detailed reports do not.

### Map layer controls

Group order: Events; Aircraft & Space; Transport Infrastructure; Energy
Infrastructure; Comms Infrastructure. Collapsed by default. Collapsing
does not change layer selections. Rename Energy and Internet & Telecoms
Infrastructure as specified. No separate Space & Air page.

### Runtime exception

`infraMoveTimer is not defined` in `app.js:421` during map
camera/resize/ResizeObserver activity. Inspect intended timer lifecycle;
root-cause fix and pan/zoom/resize/window regression tests required.

### Geographic sync

-   Keep valid cache; retry only failed/incomplete/missing/expired work.
-   Separate raster tiles, vector infrastructure, event feeds and
    dynamic positions.
-   Provider-aware bounded concurrency/backoff/cooldown.
-   Handle 429/502/503/504, Retry-After and response-size errors.
-   Split large queries only when indicated by response/size conditions.
-   Persist successful subdivisions separately.
-   Preserve valid old cache when refresh fails.
-   Better HTTP/content-type/body-length/response-excerpt diagnostics.
-   Better promise rejection context.
-   Accurate throughput-based ETA; no fabricated time.
-   No routine full-world resync.
-   User found 0.4.5 sync still impractical; prior displayed estimate
    approximately two hours.

### Commodities

Add ETA to all meaningful download progress bars; if no reliable
total/throughput, show measuring/unknown.

### Currency

Fix `/api/fx-currencies` HTTP 400 by inspecting request and response
body. Investigate exchange WebSocket lifecycle when page enters BFCache.
Preserve market terminal features.

### Other pages

Domain Query, Commodities, Currency, News and Data must be
regression-tested. Previously accepted functionality must not be
removed.

## Latest build report verification boundary

Reported PASS: - Python syntax compilation. - JavaScript module
syntax. - HTML parse and 182 unique IDs. - Eight-entry navigation
audit. - Local HTTP smoke tests for `/`, `/api/health`,
`/api/sources`. - Mocked World Bank fallback control flow. - ZIP
integrity.

Not verified: - Live World Bank indicator response. - Live NASA GIBS,
GEBCO and Mapzen raster responses/CORS/cache reuse. - Actual IndexedDB
preservation after upgrade. - Live Overpass retry results. - Full
Windows/Edge visual and interaction testing. - Live commodity ETA
accuracy. - Existing SQLite records after installation.

## Stop conditions

Do not start implementation if: - Actual source bytes are unavailable. -
The source archive identity/checksum is uncertain and cannot be checked
against bytes. - A proposed change would clear or replace user
cache/data. - A live provider failure is being mistaken for a valid
empty result. - A proposed "fix" merely suppresses an exception without
understanding the lifecycle.


## Context 1.1.1 — current iteration

- Active development branch: `context-1.1.1-dev`.
- Context 1.1.1 is a development/validation candidate only; no merge to `main`, publication, deployment or final-release approval has been granted.
- Latest source implementation commit: `34a5e3075d444fb7cba3e7b5b358d5c6e3bb54ce`.
- Latest test/workflow commit: `8fe6d2fed23d08d6088bbdf21f5e7d72db7b614a`.
- Documentation/status commit: `f7c461e09c0a011e48c8804f10d5c150a2b64b34`.
- User-approved layer taxonomy: Comms Infrastructure contains Data Centres only. Remove submarine cables, cable landing stations, IXPs and telecom towers/mobile infrastructure. Rename Transport Infrastructure to Ports with Air (airports/airfields), Sea (seaports/harbours) and Land (border crossings).
- Aircraft are removed from persistent Map Controls. A dedicated map control issues one explicit 250 NM query; general map results are restricted to military and unknown classifications. Civil aircraft lookup remains an explicit Asset Finder action.
- Initial desktop workflow run: `52466126803` (queued/in progress at last inspection); validation workflow status has not yet been confirmed.
- Outstanding: full implementation of the remaining 1.1.1 UI, clustering, local-first cache, diagnostics, upgrade testing, browser/provider validation, Windows build verification and candidate artefact checksums.
- User acceptance remains pending.


## Current state — Context 1.1.1 candidate (29 December 2026)

- **Status:** validated development candidate ready for user acceptance testing; not a final release.
- **Stable baseline:** Context 1.0 on `main`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.
- **Development source snapshot tested:** `context-1.1.1-dev`, commit `011d1b3f707f7a5fecafc60265d40c750307c0d7`.
- **Validation Actions:** run `52479407076`, conclusion success.
- **Windows desktop Actions:** run `52479407086`, conclusion success.
- **Validation artifact:** `18125924725`, source ZIP SHA-256 `bce9883174e84c63c59c4e91db7d7b72fed2ac94c8fb8da10576db3510d39164`.
- **Windows desktop artifact:** `18126769722`; artifact ZIP SHA-256 `6cf6aa8a9f149f9cad8c667a98937db788a725d0b5db65c085d07dd5460d1f5f`.
- Python 34/34, JS syntax, Node regression assertions, Chromium, Edge, live OSM/OurAirports, ADS-B.lol smoke, ZIP integrity and SHA checks passed.
- Windows installer and lifecycle validation passed, including seeded 1.1-to-1.1.1 upgrade preservation and uninstallation shortcut removal.
- The approved icon register now loads 53 retained icons in both browsers. Browser tests verified natural-event (24 records), orbital (24 records) and conflict (12 records) composite cluster data, including 24 underlying event and orbital records.
- User-approved layer taxonomy: Comms Infrastructure contains Data Centres only. Remove submarine cable routes, cable landing points, IXPs and telecom towers. Ports contains Air (airports/airfields), Sea (seaports/harbours) and Land (land border crossings). Retain supported Energy layers.
- **Not yet user-tested:** installation and use on the user's own Windows machine. Some acceptance items remain unverified end-to-end; see the 1.1.1 acceptance criteria and validation report.
- No merge to `main`, GitHub Release, deployment or final-release designation is authorised.


## Distribution runtime requirement and installer improvement (30 December 2026)

### Context 1.0 portable ZIP — user-facing requirement

- The Context 1.0 portable ZIP requires a compatible Python 3 runtime to be installed on the Windows computer before launch, unless the package itself is later verified to bundle a runtime.
- The current release instructions must tell users to install Python first, then extract the ZIP and launch Context with `START.bat`.
- Python must be installed from the official Python distribution for Windows. During installation, users should enable the Python PATH option if the startup script invokes Python by command name.
- A browser (Microsoft Edge or Google Chrome) is also required to display the local application.
- Do not imply that Node.js, Git or developer tools are required unless the package's actual runtime manifest proves otherwise.
- **Release-page update outstanding:** the GitHub v1.0 release description needs this portable-runtime prerequisite and startup sequence. The connected GitHub capability available in this session supports reading release metadata but does not expose a release-edit operation; no release-page change has been made here.

### Future Windows installer requirement

For a future installer-based distribution, implement a prerequisite detection and installation stage:

1. Detect whether a supported Python 3 runtime is installed and identify its version and architecture.
2. Determine the minimum compatible Python version from Context's declared runtime requirements; do not assume that simply having any Python version is sufficient.
3. If a compatible version is present, continue without reinstalling it.
4. If Python is missing or below the required minimum, offer/install a compatible supported Python runtime as part of the installation flow, then continue Context installation.
5. Do not downgrade a newer compatible Python installation. Handle multiple Python installations and interpreter discovery deterministically.
6. Use a trusted official Python distribution or a deliberately bundled redistributable runtime; verify installer authenticity/integrity before execution.
7. Make network failure, user cancellation, insufficient permissions and installation failure explicit; do not report Context installation as successful if a required runtime prerequisite failed.
8. Preserve existing Python installations and user data. Do not silently change unrelated system configuration.
9. Test clean installation (Python absent), supported Python already present, older Python requiring update, newer compatible Python, multiple interpreters, offline/failure paths, and upgrade/uninstall behaviour.

### Future portable ZIP requirement

- The portable package's installation/readme notes must clearly state that Python is required.
- State both paths: install a compatible Python runtime before using the portable ZIP, or install Python as a separate prerequisite before launching Context.
- The portable package must not imply that it installs Python automatically unless that behaviour is actually implemented and validated.

**Status:** documented requirement; not implemented or validated. Applies to future installer/portable packaging work and must not be represented as a feature of Context 1.0.


## Context 1.3 continuation — acquisition and map-layer corrections (2 January 2027)

- Repository: `Lord-Retrospect/Context`; development branch: `context-1.3-dev`; source-of-truth remains GitHub.
- Checkpoint before this amendment: `ac9916c64512184c46e618a1b852c903404a8e3a`. The branch advanced after `c8fff555` with related 1.3 browser-title, version-regression and icon-count test corrections; these were retained and incorporated into the updated baseline. Changes described here are being committed as a focused follow-up on the same branch.
- Corrected the inherited Node version regression: the 1.3 regression file still asserted 1.2.3.4 in its app identity, profile filename and output text. The legacy 1.2.3.4 profile-import compatibility entry is intentionally retained.
- Global regional acquisition: removed the cumulative 9 GB selected-payload limit from the UI and direct Geofabrik acquisition path. Retained a 9 GB per-packet processing ceiling, hierarchy descent to smaller extracts, maximum 50 selected extracts per batch, non-overlap, fresh size measurement, explicit confirmation, and three-times-largest-packet plus 5 GiB disk headroom. Disk checks now use the three times the largest sequential packet plus 5 GiB headroom rather than cumulative network bytes. No global download was started.
- Pipeline bulk importer: source tags are now available both flattened and nested; normalized `asset_status` is provided for the line renderer. Lifecycle and operational states are mapped to the existing green/orange/neutral style expression. Unknown resource/status information is not invented.
- Terrestrial events: the existing geometry-derived positioning is retained; terrestrial cluster radius is tightened to 28 px while orbital clustering remains at 48 px. The live EONET smoke report now checks Point/MultiPoint source coordinates, polygon/multipolygon containment, and reports repeated exact coordinates plus densest 2-degree cells.
- Previous Actions evidence: run `53245579279` at commit `c8fff555b3b2be8b1b888d42fd260d82163d3c62` failed in Node regressions. Python: 197 tests passed; Python compilation and JavaScript syntax passed. Browser and live-provider steps were skipped after Node failure; dependent Windows desktop job was skipped. This is not a passing build.
- Current status: source/test/documentation changes prepared; the consolidated commit and subsequent Actions run are still required. Browser visuals, live provider coverage, Windows package lifecycle, ZIP/checksum and user acceptance remain unverified.


## Context 1.3 validation correction — 2 January 2027

- Commit `ef482d57272373c77b3002bb01e80569f0844cb3` pushed to `context-1.3-dev`.
- Actions run `53248555634` (Linux job `164900236677`): Python syntax compilation passed; JavaScript syntax validation passed; Python suite ran 203 tests with 202 passed and one failed. Failure: `test_pipeline_lifecycle_status_is_normalized_for_map_colour` did not classify a lifecycle-only `construction:man_made=pipeline` feature into the energy-pipeline layer. Node, browser and live-provider checks were not reached; Windows job skipped.
- Earlier Actions run `53246928463` on `ac9916c64512184c46e618a1b852c903404a8e3a`: Python and Node regression stages passed; Chromium browser acceptance failed while waiting for seeded IndexedDB infrastructure cache features. The diagnostics showed the layer enabled but no browser cache rows in the stale in-memory snapshot.
- Corrections now prepared: lifecycle-only energy pipeline tags explicitly add the pipeline layer when energy commodity is documented or unknown, while explicit non-energy contents are filtered; browser cache restoration now performs a fresh IndexedDB read for each enabled-layer refresh and reuses that snapshot for the following bounded refresh. Browser acceptance now asserts the six seeded cache rows are visible.
- These corrections are not yet validated. The next source commit must be followed by a fresh Actions run. No live-provider results are claimed from runs that stopped before the live step.
