# Current state — Context 1.2 development

**Current application candidate:** Context 1.2 (not released; user acceptance pending).
**Development branch:** `context-1.2-dev`.
**Branch base:** `aea134301fa15d784bfcf44f81823dd1f777626a` (1.1.1 development baseline).
**Recorded HEAD before this status refresh:** `c79571d50c1ee3a9f47ef7dc964c9dd8622ec8f6`; this status update will advance the branch again.
**Stable baseline:** Context 1.0, `main`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.
**Large global download:** explicitly not authorised and not included. No global feature acquisition has started.
**Release authority:** no merge, publication, deployment or final-release approval.

## Context 1.2 progress
- User approved 1.2 development on 29 December 2026 and explicitly stated that a completed build must not include or imply approval for a large download.
- Persistent SQLite global-cache schema, source sync/acquisition state tables, RTree spatial index with B-tree fallback, transactional upsert and local bounding-box read endpoint have been added.
- Infrastructure viewport requests are routed to local cache reads in 1.2 local-only mode. In-memory features are bounded to the current viewport; persisted cache records are not deleted.
- Daily preflight reports Taginfo per-tag counts, available disk and local cache/index status. Manual preflight additionally measures four small regional samples and produces explicitly low-confidence high-overlap/no-overlap payload, database and free-disk scenarios.
- The sample payload is uncompressed Overpass JSON, not the eventual compressed global extract; tag counts overlap and are not unique asset counts. Actual global download size and completeness remain unverified.
- Daily automatic refresh is Taginfo metadata-only and reuses the last sample calibration; it does not repeat geometry sampling or start bulk acquisition. The global acquisition endpoint remains fail-closed.
- Map Controls hierarchy and infrastructure tag/geometry improvements have been implemented in source.
- Empire workspace uses dated OpenHistoricalMap boundaries filtered by the documented empire/union admin_level=1 tier and explicit imperial/subordinate border_type values. Wikidata capital/ruler/government/P94 claims are date-qualified; P94 images require Commons licence/attribution verification; Wikipedia lead extracts are attributed CC BY-SA 4.0. P150 is labelled administrative containment, not confirmed vassalage. The heraldry pattern currently applies to the selected boundary only; historical coverage and classification remain incomplete.
- Spaceport details and Commons licence-verified owner/operator logo resolution are implemented in source; live image/CORS and marker behaviour still require browser validation.
- Windows workflow now packages installer and portable browser ZIP and includes a portable launch/health/data-path/shutdown test.
- Cluster styling source changes are implemented (category-coloured single-category outline, centred single icon, mixed-category icon grid); browser validation is pending. Aircraft provider restrictions, budget persistence and loading/progress still require focused validation.
- Product/runtime version remains `1.2`; Tauri/Cargo semver metadata is `1.2.0`; the installed application window title is `Context`.
- No 1.2 artefacts or completed tests are claimed.

## CI status
- Validation run `52509341961`: failed at module-mode JavaScript syntax check due duplicate `source` declaration; fixed in `bab911ce321f920ec59b47b53b15efbe18dc9de0`. Python compile passed; Node/browser tests skipped.
- Windows run `52509341878`: server resource staging and both server executables passed; Tauri failed because version `1.2` was not semver and Rust cache looked at repository root. Fixed with `1.2.0` and workspace path. No installer/portable ZIP produced.
- Corrected-source runs: validation `52510288597` and Windows desktop `52510288736` were pending at the last check.
- Recheck their latest status, jobs and logs before claiming any test result.

## Current governing documents
- `Docs/Development/CONTEXT_1.2_IMPLEMENTATION_BRIEF.md`
- `Docs/Development/CONTEXT_1.2_CORRECTION_REGISTER.md`
- `Docs/Development/CONTEXT_1.2_ACCEPTANCE_CRITERIA.md`
- `Docs/Development/CONTEXT_1.2_VALIDATION_REPORT.md` (initial pending report)

The 1.1/1.1.1 status material below is retained as historical context and is superseded by this 1.2 section.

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
