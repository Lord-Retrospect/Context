# Context 1.2 — Implementation Brief

**Approval:** User authorised 1.2 development on 29 December 2026. The user explicitly clarified that completing the build does not authorise or include a large global data download. No full-world acquisition may start in this candidate.
**Branch:** `context-1.2-dev`
**Branch base:** `aea134301fa15d784bfcf44f81823dd1f777626a` (1.1.1 development baseline)
**Recorded implementation HEAD when this brief was written:** `69ea2d36ef6ae3a9c2f2cfec959f30b7133a9f40` (subsequent commits may advance it)
**Stable release remains:** Context 1.0 on `main`; no merge, release or deployment is authorised.
**User acceptance:** Pending.

## 1. Non-negotiable data acquisition boundary
- Context 1.2 must not contain or start a large global feature download.
- The daily preflight reports Taginfo per-tag counts, source freshness, available disk and current local global-cache DB size/record count/index type.
- The manual preflight additionally samples four small regions (Kampala, Rotterdam, Houston and Cape Canaveral), measures uncompressed Overpass JSON bytes per stored feature and SQLite/RTree growth, then displays low-confidence high-overlap/no-overlap scenario ranges for payload, final DB and required free disk.
- Taginfo counts are overlapping per-tag counts, not unique feature counts. The scenario range is not a mathematical bound; the sample payload is uncompressed JSON, not the eventual compressed global extract. Actual global download size and global dataset completeness remain unverified.
- The server-side acquisition start endpoint returns a conflict/blocked response. No UI action can bypass it.
- The daily automatic check refreshes Taginfo metadata only and reuses the last sample calibration; it does not repeat geometry samples or download the feature dataset.
- No full-world data is acquired or bundled. A later full acquisition requires separate implementation and explicit user approval.

## 2. Global local-cache architecture
Implemented in source:
- Persistent SQLite cache file: `context-global.sqlite3`.
- Tables: `global_features`, `global_sync_state`, `global_acquisition_runs`, and `global_cache_meta`.
- RTree spatial index where the SQLite runtime supports it; bounding-box B-tree fallback otherwise.
- Transactional upsert primitive preserves source IDs, layer, geometry, properties, source timestamps and bounds.
- Local viewport query endpoint reads only the SQLite cache.
- Infrastructure map movement, zooming, layer toggles and manual refresh are routed to local cache reads in 1.2 local-only mode.
- In-memory browser features are limited to the current viewport when local global-cache records are read; previously persisted browser/cache records are not deleted.
- No global feature records are acquired by this build.

Not yet proven:
- The final production schema and database/index overhead for a representative full dataset.
- Incremental source update implementation and rollback under a real bulk update.
- Global completeness and provider coverage.
- Data acquisition, resume and progress reporting for a future separately approved download.

## 3. Map Controls and infrastructure scope
Approved order:
1. Data Centres (standalone).
2. Conflict Records (standalone).
3. Energy Infrastructure: Renewable; Non-renewable; Energy Transfer/Support.
4. Terrestrial Events (existing taxonomy retained).
5. Orbital Objects: Space Stations; Spacecraft; Satellites (all existing satellite subgroups retained).
6. Ports: Air; Sea; Land; Space.

Retained infrastructure includes Data Centres; solar, wind, hydro, bioenergy and geothermal; oil, gas, coal and nuclear; pipelines, refineries, substations, LNG terminals and storage facilities; airports/airfields, seaports/harbours, land border crossings and spaceports.

Removed from scope: submarine cable routes, cable landing points, Internet Exchange Points, telecom towers/mobile infrastructure and power transmission lines.

Implemented source improvements:
- Broader OSM tag variants for the approved retained layers.
- Lifecycle and capability metadata preservation.
- Closed-way polygon and relation multipolygon geometry conversion.
- Relation route members remain line geometry.
- Local cache layer allowlist matches the approved infrastructure layer keys.

Validation still required:
- Live Overpass responses for all selectors.
- Real-world coverage across sample regions and geometry types.
- Licence and attribution review for every supplemental dataset.
- Confirmation that no external geographic requests occur on map movement.

## 4. Spaceports
- Ports/Space is a direct child and identifies spaceports, not individual launchpads or supporting buildings as separate ports.
- Spaceport details expose controlling/operating entity tags, launch complexes, landing/re-entry facilities, training facilities, mission control, other capabilities, lifecycle status and source metadata where present.
- A dedicated resolver uses Wikidata P154 official-logo claims and Wikimedia Commons image metadata.
- Only reusable CC0/Public Domain/CC BY/CC BY-SA logo files are accepted; non-commercial, no-derivatives, proprietary or unverified licences are excluded.
- A verified controlling-entity logo is preferred for the map marker; operating-entity logo is fallback. Otherwise a neutral grey marker remains.
- Resolver results are cached locally.
- Live Commons CORS, image loading and source availability remain to be tested.

## 5. Empire workspace
Implemented in source:
- Workspace and interactive year slider, default 1991, technical lower bound 3000 BCE.
- OpenHistoricalMap administrative boundary vector tiles are filtered by recorded start/end dates, including the documented empire/union tier (`admin_level=1`) and explicit imperial/subordinate `border_type` values.
- Standard map style with a modern terrain reference raster overlay.
- Selecting a boundary queries its OHM OSM element and linked Wikidata record.
- Capital, head of state, government and coat of arms are displayed only when relevant Wikidata statements are date-qualified for the selected year.
- P94 heraldry is displayed only after Commons reuse-licence and attribution verification. Unverified or restricted images are withheld.
- A short English Wikipedia lead extract is shown when available, with CC BY-SA 4.0 and Wikipedia-contributor attribution.
- Wikidata P150 subordinate administrative-entity claims are labelled as administrative containment, not confirmed vassalage; date qualifiers may be absent.
- Feature-specific non-commercial, proprietary or unverified licences block metadata/heraldry reuse.
- Missing data remains blank; no historical fact is inferred.

Known limitations:
- The map filter follows OHM's documented empire/union and `border_type` conventions; it is not a complete curated catalogue of every empire. Some subordinate boundary types can also describe polities outside an empire, and historical coverage is incomplete.
- The heraldry pattern is applied to the selected boundary; other visible boundaries retain neutral shading.
- The 3000 BCE lower bound is a UI/technical limit, not proof that all earlier records are unavailable.
- Missing end dates remain uncertain; a boundary with no recorded end date may be displayed after its recorded start date but is not asserted to be continuously active.

## 6. Aircraft
Existing dedicated on-demand aircraft workflow is retained. The 1.2 candidate must revalidate:
- 250 nautical-mile hover preview without a network request.
- Explicit user-triggered query only.
- Military and unknown results in the general query; commercial/private excluded.
- Commercial/private only through explicit Asset Finder registration/tail-number lookup.
- 400 request/day app-level budget persists across restarts.
- Visible loading, progress, success/failure and rate-limit feedback.
No aircraft query is triggered by global cache sync or map movement.

## 7. Clustering and map presentation
Required acceptance:
- Single-category cluster outline matches the category icon colour.
- Mixed-category cluster uses neutral outline and component icons in a grid, not stacked/overlaid.
- Counts remain legible; selection exposes every underlying record.
- Zoom separates distinct features progressively.
- No numeric-only dead-end clusters.
- Existing approved icon assets must be reused exactly.
Implemented in source: single-category composite cluster outlines now use the category colour; single-category icons are centred; mixed-category icons use a 4-column grid; Terrestrial Events include man-made event categories while Conflict Records remain separate; Orbital Objects retain space-station, spacecraft and satellite subgroup icons. Browser validation remains pending.

## 8. Distribution
Required outputs:
1. Windows installer supporting clean install and in-place upgrade while preserving app identity, local database, settings, browser profile and cache.
2. Portable browser ZIP containing `START.bat`, bundled console-enabled server executable and application resources. It must not require separately installed Python.
- Installed desktop mode must hide its server console and stop only its own server process.
- The Tauri/Cargo package metadata uses semver `1.2.0`; the product/runtime version remains `1.2`, and the main window title is `Context` without a version suffix.
- Portable mode keeps its console visible and opens the browser after health is ready.
- The Windows workflow has been extended to package and launch-test both formats.
- No 1.2 package is validated until the Windows workflow completes and the artefacts are inspected.

## 9. CI and validation
Workflows:
- `.github/workflows/validate-12.yml`
- `.github/workflows/desktop-12.yml`

New tests include:
- Persistent global-cache schema, spatial query, deduplication and allowlist.
- OSM closed-way, multipolygon, holes, multiple outer rings and relation line geometry.
- Empire date-qualified claims, BCE dates, licence exclusion and cache.
- Spaceport logo licence filtering, cache and owner/operator resolution.
- Node UI assertions for hierarchy, preflight, Empire and packaging.
- Bounded live OpenHistoricalMap metadata and Overpass count-only smoke test.

Validation status at time of writing:
- Run `52509341961` — validation failed after Python compilation passed; module-mode JS check found a duplicate `source` declaration. Fixed in `bab911ce321f920ec59b47b53b15efbe18dc9de0`.
- Run `52509341878` — Windows server staging and both server executables passed; Tauri failed on invalid `1.2` semver and Rust cache workspace path. Fixed by setting Tauri/Cargo version to `1.2.0` and configuring the Cargo workspace.
- A new run against corrected source is required. Earlier malformed-YAML run `52505962413` remains historical.
- No completed test results or 1.2 artefacts are claimed.
- User acceptance is pending.

## 10. Release authority
No merge to `main`, publication, deployment or final release is authorised. User must test the resulting candidate and approve any later full-world data acquisition separately.
