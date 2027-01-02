## 1.3.1 development (2027-01-02, in progress; not a release)

- 2027-01-02 review: fixed energy/oil counters, interface zoom, large package deletion and counter refresh race; added browser and live checks.

- Approved 1.3.1 mandate and correction register established on a version-specific development branch.
- Initial implementation: fresh disk-space recheck before global OSM acquisition; explicit safe-stop API and UI; ownership-aware deletion of acquired SQLite dataset packages; current-year Empire default; approved Context logo replaces Map Controls collapse chevron; sidebar label restored to Data.
- Validation, remaining features and package build pending. No release approval.

# Context --- Consolidated Changelog

## 1.3 development (2027-01-01, unreleased)

- 2027-01-02 review: fixed invalid map zoom expressions that stopped flag, formation and badge layers being created; restored the on-screen 9 GB per-packet block; updated stale tests and stabilised browser acceptance.
- Fixed: polity-details chevron overlapping the Empire map zoom controls (app.js, styles.css).
- Changed: Cliopatria timeline failures return stale or structured unavailable responses with backoff, not 502 (empire_data.py, app.js). Upstream 404 cause still open.
- Fixed: Cliopatria timeline detail queries batched to keep URLs under 2,000 characters.
- Added: 39 icons cut from owner-supplied sheets (tools/extract_naval_icons.py, assets/icons/naval).
- Changed: spaceport marker uses the supplied art; entity logo is a badge, controller only.
- Added: Estimate Size in Offline Data Manager with deduplicated selected total (size_estimates.py).
- Expanded: Empire offline package to one indivisible dataset containing boundaries, polity index, offline briefs, date-qualified capitals and licence-verified heraldry; unavailable components remain explicit and provider byte totals/ETA are not invented.
- Added: Tests/test_context_130.py and 1.3 mandate, register and handover.

- Fixed: NASA EONET polygon and multipolygon markers use an interior representative point rather than an arithmetic mean of all vertices; original event geometry remains available (server.py).
- Fixed: pipeline acquisition recognises additional oil/gas commodity and lifecycle tags; operational, out-of-service/construction and unknown states are normalised; actual line geometries are selected for detail popups (server.py, app.js).
- Changed: infrastructure refresh restores SQLite and IndexedDB cache records before bounded viewport acquisition, and only explicitly enabled layers are queued; full-world acquisition remains a separately preflighted, approved operation (app.js).
- Added: six-continent global sample reports per-layer feature counts; infrastructure live smoke reports pipeline line geometry and status counts.
- Added: naval imports tolerate undocumented nationality, preserve existing identity/newer positions/provenance and prevent historical formation observations from overwriting each other; tracker navigation links vessel and formation records (naval_assets.py, app.js).
- Added: naval source register records update frequency and explicit limitations; importer UI states that HTTPS provenance fields do not independently certify source truth and that raw CSV/GeoParquet ingestion is not supported.
- Fixed: Empire capital records without validity dates are not treated as active; selected-year boundary snapshot availability and provider warnings are exposed in the details panel.
- Added: regression coverage for every approved infrastructure cache layer, pipeline query/status/line geometry, concave and dateline event geometries, multipolygons, naval import merges and Empire boundary/capital handling.
- Changed: shared icon-size and cluster-size expressions are asserted across terrestrial, aircraft, orbital, naval and infrastructure markers.

This is an evidence-limited chronology. Earlier releases are not to be
invented; complete history is to be reconciled against the user's
consolidated historical archive.

## 0.0.1--0.4.0

Project history confirmed by user, but detailed release deltas have not
yet been reconstructed from original source archives and first long
conversation. Pending historical archive review.

## 0.4.1

Prior project notes record: - Regional zoom-independent infrastructure
cache. - Draggable/resizable dashboard with map and synchronisation
first. - Domain Query save/reopen/delete replaced Caseboard. - Exchange
prices plus Blockstream recent Bitcoin blocks replaced mempool
overview. - Uganda/GDACS/NOAA alerts. - Exact user-supplied logo
preserved. - Removed LeoLabs link and mempool overview. - Local
compile/syntax/routes/save checks reportedly passed. - Live
infrastructure, MapLibre performance, weather/aircraft/block retrieval
unverified.

## 0.4.2

Built from 0.4.1. - Shared map navigation for Domain Query nameserver
locations and Space Station Finder. - Typed Point Weather search using
Open-Meteo geocoding and map-centre forecasts. - Map Centre coordinates,
zoom and reverse place context. - Permanently visible Map Controls,
collapsible groups and map/control side-by-side layout. - Layout
migration retained other saved widget settings. - Currency market-pair
selector, Coinbase ticker, historical price/volume chart, intervals,
recent trades and bid/ask order book. - All-time historical candle
retrieval paginated and bounded to 20 API windows. - Sync diagnostics
separated geographic infrastructure cache from event feeds. - Preserved
existing Space and Air, Global News, Country Profiles, Market Statistics
and Commodity features. - Local Python/JS/HTML/route checks reportedly
passed; live providers and full browser tests unverified.

## 0.4.3

Built from 0.4.2. - Fixed repeated Domain Query map navigation using
immutable target coordinates, cancellation of superseded navigation, map
resize and independent destination application. - Removed Selected
Location dashboard window while retaining internal context fields. -
Currency chart gained TIME and PRICE axes, currency label, adaptive time
ticks, gridlines and separate volume. - Infrastructure retrieval
expanded to all geographic 18° × 12° tiles intersecting visible map
bounds. - Bounded parallel workers, IndexedDB tile cache, merge for
rendering and cross-zoom reuse. - Sync reports visible viewport coverage
per layer. - Public Overpass limits/timeouts and uneven geographic
coverage remained. - Local structural checks reportedly passed; live
provider throughput and full Edge tests unverified.

## 0.4.4

-   Used as the source baseline for 0.4.5.
-   Source ZIP SHA-256 recorded by 0.4.5 report:
    `c30d143d87b15a9e6020aa5ad3a9e97e3921afbeb94e096e3608030a9e3eb075`.
-   Full 0.4.4 feature delta pending archive/source inspection.

## 0.4.5

Built from the user's existing 0.4.4 ZIP. - Navigation reordered to
eight pages: Situation Map, World Statistics, Country Profiles, Domain
Query, Commodities, Currency, News, Data. - Renamed Global News to News
and Data Sources to Data. - Map groups reordered; first launch collapses
groups while preserving layer selection. - Situation Map dashboard
reorganised: sync top, map/control side-by-side, operational tools
below, reports lower. - Selective infrastructure retry of
missing/failed/expired records; valid cache retained and skipped. -
Valid GeoJSON FeatureCollection required before cache replacement;
failed refresh preserves old record. - Persistent raster cache for NASA
GIBS, Mapzen Terrain Tiles and GEBCO 2026 in existing IndexedDB store. -
Added provider/version/MIME/size/source/stored/expiry metadata and cache
diagnostics. - EIA bulk-download ETA when content length is known. -
World Bank single-indicator retrieval and WDI source 2 fallback. - Build
report says Python/JS/HTML/navigation/local HTTP/mock fallback/ZIP
checks passed. - User later reported sync remained impractically slow
and several defects remained.

## 0.5 --- authorised, not yet built

Planned changes: - Navigation consolidation and Statistics page merge. -
Statistics country-selection binding and World Bank indicator fixes. -
Situation Map movable/resizable windows. - Fix `infraMoveTimer` runtime
exception. - Optimise selective geographic sync without clearing or
re-downloading valid cache. - Improve provider-specific
retry/backoff/cooldown and diagnostics. - Maintain raster cache and data
preservation. - Commodity ETA on every applicable progress bar. - Fix
Currency FX HTTP 400 and investigate WebSocket BFCache lifecycle. -
Preserve all accepted existing functionality.

## 1.1 — development candidate (not yet released)

- Recovered and recorded the full 1.1 mandate, acceptance criteria, source assessment and correction register.
- Restored the verified Context 1.0 release source into `Source/App` on the dedicated `context-1.1-dev` branch.
- Added the requested energy, communications and transport infrastructure hierarchy, with OSM source/licence metadata and public-domain OurAirports airport/airfield supplementation.
- Removed the PeeringDB and ADS-B.fi integrations where the published terms do not support assuming unrestricted commercial use. Removed the unverified ADS-B.lol registration endpoint; tail-number search is explicitly limited to live aircraft records returned for the current visible map bounds.
- Added cable/pipeline source metadata fields, storage resource type handling, source-provided facility-connection labels and pipeline status styling.
- Extended terrestrial event composites to split into independently selectable geographic clusters at closer zoom while excluding conflict records.
- Improved aircraft classification for F-5 and KC-135/K35R/K35E type codes, source-confidence states and explicit operating-country flags.
- Updated dropdown ordering and map attribution; retained sync payload-size and remaining-time estimates.
- Added browser/desktop profile export and import for Context localStorage settings and JSON-compatible IndexedDB records.
- Added Tauri 2 Windows desktop shell source, packaged Python sidecar, stable per-user loopback origin, single-instance handling, authenticated graceful shutdown, process-group cleanup, diagnostics, NSIS installer hooks and WebView2 configuration.
- Added Linux validation and Windows desktop build/lifecycle Actions workflows, plus regression tests and candidate packaging.
- **Validation:** GitHub Actions run `52451798507` passed Python, JavaScript, Node, Chromium and Edge checks and produced the 139-file source validation ZIP. The latest Overpass run `52454805342` returned HTTP 200 and 266 elements in representative test boxes; OurAirports returned 52 records including Heathrow. An earlier run `52451798507` had a transient hosted-runner network failure.
- **Windows desktop:** Actions run `52451265184` passed Tauri/Rust build, NSIS installer, launch, health, shortcut, graceful shutdown, stable-port conflict, unrelated-service preservation and uninstall checks.
- **Artefacts:** Linux validation artifact `18115229998`; Windows desktop artifact `18114414738`. Checksums and package evidence are in `Docs/Releases/CONTEXT_1.1_CANDIDATE_MANIFEST.txt`.
- **User acceptance:** pending. Context 1.1 remains a development/validation candidate, not a release. No merge, publication or deployment is authorised.


## 1.1.1 — corrective development candidate (29 December 2026)
- Applied the user's final communications and transport layer decisions: Comms Infrastructure/Data Centres only; Ports/Air/Sea/Land.
- Removed the selected communications layers from the active UI/acquisition path.
- Moved aircraft out of persistent Map Controls and introduced a dedicated explicit 250 NM query control; general map results filter to military and unknown aircraft, while civil lookup is explicit through Asset Finder.
- Updated app/server/Tauri version metadata to 1.1.1 and added release-build Windows subsystem configuration.
- Added branch-specific 1.1.1 Actions workflows and updated the infrastructure/aircraft regression assertions.
- This is an in-progress development candidate. Full UI, clustering, cache, diagnostics, upgrade, browser/provider and packaging validation remain outstanding; user acceptance and release approval are pending.


## 1.1.1 implementation record (29 December 2026)
- Source commit `34a5e3075d444fb7cba3e7b5b358d5c6e3bb54ce` reapplies the 1.1.1 layer taxonomy, explicit aircraft query flow and 1.1.1 version metadata on the current branch tree.
- Workflow/test commit `8fe6d2fed23d08d6088bbdf21f5e7d72db7b614a` adds branch-specific Linux validation and Windows packaging workflows.
- Run `52466759357` is the current validation attempt. The earlier run `52466237382` failed at the infrastructure layer-order test; this was traced to an incorrect base-tree selection and corrected before the current run.


## Context 1.1.1 validation candidate — 29 December 2026
- Final validated source snapshot for this candidate: `context-1.1.1-dev`, commit `011d1b3f707f7a5fecafc60265d40c750307c0d7`.
- Corrected approved icon atlas registration to 53 retained entries following the user's removal of submarine cables, cable landing points and telecom towers; removed communications categories are not registered. Communications is labelled **Comms Infrastructure** with Data Centres only. Transport is labelled **Ports** with Air, Sea and Land subgroups.
- Fixed the desktop test harness assertions and made the Edge composite-cluster browser test wait for actual cluster source readiness instead of relying on a fixed delay.
- Validation run `52479407076` passed: 34 Python tests, JS syntax, Node classification/clustering/source regressions, Chromium and Edge browser acceptance, live OSM/OurAirports and ADS-B.lol smoke tests, source ZIP integrity and SHA-256.
- Windows desktop run `52479407086` passed: release build, NSIS installer, seeded 1.1-to-1.1.1 in-place upgrade, app-data/WebView2/SQLite marker preservation, executable path reuse, 1.1.1 health, owned-server shutdown, stable-port conflict/unrelated-process preservation and uninstall shortcut removal.
- Validation artifact: `18125924725`; Windows desktop artifact: `18126769722`. Checksums and exact download references are in `CONTEXT_1.1.1_VALIDATION_REPORT.md` and `CONTEXT_RELEASE_MANIFEST.txt`.
- This is a **user-testing candidate**, not a final release. Detailed UI/cache interaction gaps listed in the acceptance criteria remain to be exercised by the user or subsequent focused validation. User acceptance and release approval remain pending.


## Context 1.2 — development candidate (29 December 2026)

**Not a release.** User approved development but explicitly did not approve a large global download. No global feature download is included or started.

- Added persistent SQLite global-cache schema, RTree spatial index (with fallback), transactional upsert and local viewport query endpoint.
- Routed infrastructure map viewport reads to local cache only; preserved existing browser cache by merging features.
- Added metadata-only Taginfo preflight and daily metadata refresh; byte estimates for a future filtered geometry download and final database remain unknown.
- Corrected and expanded approved infrastructure tag coverage; added closed-way and relation multipolygon geometry conversion.
- Added Empire timeline/map with dated OpenHistoricalMap boundaries, terrain reference overlay, date-qualified Wikidata metadata and feature licence gate. Empire-only classification remains incomplete.
- Added Ports/Space capability fields and a Wikidata/Commons licence-verified spaceport owner/operator logo resolver with neutral fallback.
- Extended Windows packaging workflow for installer and self-contained portable browser ZIP.
- Added global-cache, geometry, Empire and spaceport unit/static tests; Actions validation pending.
- User acceptance pending; no merge, publication, deployment or final release authorised.


## 1.2.1 — corrective development candidate (29 December 2026)

- Moved the Empire workspace navigation entry to between Statistics and Events.
- Rehydrated previously stored infrastructure tile records from the browser IndexedDB cache when rendering the local-only map; layer enable now triggers an immediate local cache read, these records merge with SQLite results, and cached features are retained when they move outside the current viewport.
- Added separate browser-cache and SQLite global-cache record counts/bytes to cache diagnostics. The global SQLite database remains empty until separately approved acquisition; no large download or viewport acquisition is included.
- Added persistent NASA EONET response caching with explicit stale-data fallback when a verified TLS refresh fails. TLS certificate and hostname verification remain enabled.
- Rewrote OpenFreeMap glyph font-stack requests to supported Noto Sans Regular/Bold stacks.
- Added Empire timeline rendered-boundary counts for the selected year/current viewport, persisted OHM boundary vector tiles in the IndexedDB tile cache, and replaced the Empire static raster reference with the same cached Mapzen Terrarium DEM hillshade used by the main map.
- Aircraft query status now distinguishes raw ADS-B provider records from eligible military/unknown results and civilian/private records intentionally excluded by the general query. Added a live Florida 250 NM provider smoke check.
- Added regression tests for persistent EONET caching/TLS verification, cache restoration and retention, page order, glyph handling, aircraft filtering diagnostics and Empire terrain/timeline status.
- **Validation:** Initial run 52579786144 failed three inherited version assertions that still expected 1.2; all three were corrected to 1.2.1. A new validation and Windows desktop build pair is running; results remain pending.
- **User acceptance:** pending. No global bulk download, protected merge, publication, deployment or release is authorised.

## 1.2.1 correction (2026-12-30, commit ef3e4df)

- Line and area infrastructure now renders.
- Glyph rewrite, numeric event timestamps and `max-age` parsing fixed.
- Empty vector tiles no longer raise map errors.
- Browser acceptance test framing and terrain fixture fixed; coverage extended.


## 1.2.3.1 — corrective development (30 December 2026)

- Corrective scope approved: global Energy and Ports coverage, shared icon and cluster rendering, Offline Data Manager, Spaceports, Empire historical overlays/details, Map Controls chevron, MapLibre filter warnings and Nominatim reverse-geocoding.
- Initial implementation adds item-level Sync Now status and direct Offline Data Manager navigation; version identity is aligned across application and desktop metadata.
- Automated validation and the remaining corrective items are pending. This is not a release.

## 1.2.2 — corrective development candidate (30 December 2026)

- Corrected the workspace name to **Empire** and retained its navigation position between Statistics and Events.
- Added controlled Geofabrik regional OSM PBF acquisition for approved infrastructure layers: top-level extract catalogue, measured sizes, explicit selection/confirmation, disk preflight, resumable transfers, optional provider MD5, local SHA-256, PyOsmium streaming import and persistent SQLite/RTree storage.
- Added regional dataset ownership, safe post-import pruning, progress, pause/resume and explicit failed/paused sync-state records.
- Added an offline readiness register that distinguishes bulk OSM infrastructure from source-specific persistent caches, viewport tile caches and live feeds.
- Added live Empire browser validation against real OHM tiles; three distinct date-qualified boundary polygons rendered before and after repeated timeline scrubbing (four raw tile render instances deduplicated by OSM ID).
- Updated browser, profile, server, Tauri and installer identity to 1.2.2.
- Updated Windows lifecycle validation to install the retained 1.2.1 baseline and verify in-place preservation of application data, SQLite and WebView2 profile.
- Python syntax, 82 Python tests, Node regressions, Chromium and Edge browser acceptance passed. Bounded live OSM/OurAirports, EONET/TLS, OpenFreeMap glyph, OHM Overpass/terrain, Wikidata/Commons and ADS-B.lol checks passed.
- Windows installer and portable build passed; package contents, ZIP integrity and SHA-256 were independently verified.
- One successful Geofabrik catalogue check measured nine top-level extracts at 91,003,218,609 bytes (about 91.0 GB / 84.75 GiB). The final repeat in run 52655091995 was unavailable due intermittent provider access; remeasure before acquisition.
- No regional or full-world PBF was downloaded or imported. Sparse index and final SQLite/RTree growth remain unmeasured. The bulk manager does not yet cover every Context source.
- **User acceptance:** pending. No protected merge, publication, deployment or final release is authorised.


## Context 1.3 — correction iteration 2 (2 January 2027)

- Removed the arbitrary cumulative 9 GB limit from selected Geofabrik regional acquisition. Retained the 9 GB per-packet processing ceiling, 50-extract batch cap, measured sizes, explicit confirmation, non-overlap checks, disk preflight, sequential imports and resumability.
- Disk preflight now requires three times the largest sequential packet plus 5 GiB processing headroom rather than the cumulative network payload, and is rechecked before each packet. Final database/index growth remains explicitly unmeasured.
- Corrected bulk OSM pipeline imports to expose flattened source tags and normalized lifecycle/operational status to map rendering and selection details.
- Tightened terrestrial event cluster radius to 28 px to reduce misleading offshore cluster centroids; orbital cluster radius remains unchanged.
- Extended live EONET validation to audit source Point/MultiPoint coordinates, polygon containment, repeated exact positions and densest geographic cells.
- Corrected inherited 1.2.3.4 identity assertions in the 1.3 Node regression test while preserving backward-compatible profile import.
- Validation status at edit time: pending new GitHub Actions run. Prior run 53245579279 failed in Node regression after 197 Python tests passed; browser/live and Windows stages did not run. This iteration is not yet a validated candidate.


### 1.3 correction iteration 2 — validation findings (2 January 2027)

- Actions run 53248555634 passed Python compilation and JavaScript syntax, but the Python suite reported 202 passed / 1 failed of 203. The failing case exposed lifecycle-only pipeline tags that did not create an energy-pipeline layer feature; corrected by explicitly adding lifecycle-tagged energy/unknown pipelines and retaining non-energy filtering.
- Actions run 53246928463 passed Python and Node tests but Chromium acceptance failed on a stale in-memory IndexedDB cache snapshot after the test seeded legacy cache rows. The cache loader now reads a fresh IndexedDB snapshot and reuses it through the subsequent bounded refresh; browser acceptance checks the seeded rows.
- New validation commit and repeat Actions run pending. No passing Build 1.3 Version 2 candidate is claimed.
