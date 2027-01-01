
# CONTEXT 1.2.3.4
## Consolidated Development, Correction, Testing and Windows Build Mandate

### 1. PURPOSE

Continue development of the existing Context application from the accepted 1.2.3.3 baseline.

This is a focused corrective and enhancement iteration. Do not restart the project, replace its architecture, discard existing functionality or recreate components that already work.

The objective is to implement the outstanding amendments, investigate reported defects, improve data-loading transparency and reliability, validate the application and produce a Windows build for user testing.

This is a development build, not an approved final release.

### 2. SOURCE OF TRUTH AND BASELINE

Repository:

`Lord-Retrospect/Context`

Latest previously verified development branch:

`context-1.2.3.3-dev`

Latest previously verified commit:

`e16fa87d5bb9ead1fc73326be40edccc40f37cf6`

Intended next development branch:

`context-1.2.3.4-dev`

Before making any changes:

1. Inspect the current repository and verify access.
2. Verify whether `context-1.2.3.4-dev` already exists.
3. If it exists, inspect its current HEAD and continue from it.
4. If it does not exist, create it from the verified 1.2.3.3 development baseline.
5. Confirm the actual source commit, branch, working-tree state and application version.
6. Inspect the latest commits, branches, pull requests, workflows, workflow runs and available build artefacts.
7. Review the existing design documentation, current-state report, changelog, implementation briefs, release manifest, handover and previous validation evidence.
8. Inspect the relevant source code and existing tests before changing anything.

Do not assume the previously reported commit or branch remains the latest. Verify the live repository state.

Preserve all accepted 1.2.3.3 changes.

Do not work directly on protected `main`.

### 3. DEVELOPMENT AND RELEASE CONTROLS

Use connected GitHub as the source of truth.

Use GitHub Actions for the established automated build and validation workflow.

Requirements:

- Use standard GitHub-hosted runners.
- Do not introduce paid runners, subscriptions, paid APIs or chargeable services.
- Do not expose credentials, tokens, private data or secrets.
- Preserve existing application data, databases, caches and configuration.
- Do not perform destructive migrations, database resets or cache deletion.
- Make focused, reviewable changes.
- Update existing tests and documentation rather than creating unnecessary duplicates.
- Review changes and diffs before committing.
- Commit and push related changes to the development branch when authorised.
- Inspect the relevant GitHub Actions runs, logs, results and artefacts.
- Correct failures and rerun necessary checks.

Do not merge into protected branches, publish a release, deploy or designate this build as a final release without explicit approval.

The expected deliverable is a Windows build for user acceptance testing.

### 4. VERSION IDENTITY

The application version must be exactly:

`1.2.3.4`

Check all version references, including:

- Browser title.
- Application branding.
- Sidebar and footer.
- Loading screens.
- Backend metadata.
- `VERSION.txt`.
- Tauri configuration and package metadata.
- Installer properties.
- Portable archive.
- Build manifests.
- Release and validation documentation.

Correct the previous version identity discrepancy where the Tauri package reportedly used `1.2.3` while the internal application version was `1.2.3.3`.

All user-visible and distributable version references must consistently identify 1.2.3.4.

### 5. SITUATION MAP — DATASET SELECTOR

The current dataset selector expands into a long vertical list and pushes other dashboard content downwards.

Correct this layout.

Requirements:

- Keep the selector within the existing Sync Now / Local Data Cache window.
- Present datasets as compact selectable tiles.
- Use a responsive grid rather than separate full-width stacked rows.
- Use visual states consistent with the existing grey, yellow and green stage indicators.
- Preserve selection state.
- Use bounded dimensions and internal scrolling where necessary.
- Avoid unnecessary displacement of other dashboard components.
- Ensure the selector remains usable at different window sizes.

The objective is a compact dataset-selection interface, not a redesign of the entire dashboard.

### 6. OFFLINE DATA MANAGER

Investigate why some dataset categories are selectable while others are not.

This is not necessarily a frontend-only issue. The backend currently distinguishes acquisition modes such as `snapshot`, `bundle`, `viewport` and `live`. Some datasets lack independent acquisition adapters or are represented by shared physical packages.

Trace the complete acquisition capability of each category.

Implement the following where technically supported:

- Individual selection controls for every genuinely downloadable category.
- Select All.
- Select None / Clear Selection.
- Select All Not Local.
- Cancel Pending.
- Download Data.

Replace confusing wording such as `Download All Global Data` with `Download Data`.

Display per-category information:

- Estimated download size.
- Estimated storage requirement.
- Current local/cache status.
- Whether the dataset is available offline.
- Whether it is live-only.
- Whether local data is complete, partial or absent.
- Whether acquisition is pending or active.

Provide a preflight summary containing:

- Selected logical categories.
- Unique physical download packets.
- Compressed download size.
- Estimated final storage requirement.
- Estimated temporary storage requirement.
- Available disk space.
- Reused physical packets.
- Unknown or unavailable estimates.

Do not double-count shared physical packets.

Preserve the existing maximum 9 GB packet-operation ceiling unless source inspection demonstrates a compelling technical reason to change it.

The page-specific dataset selectors and Offline Data Manager must share consistent acquisition state. Starting acquisition in one interface must update the other and prevent duplicate downloads.

Do not label a locally cached dataset as streaming.

Do not represent live-only data as locally available.

Do not expose continent-selection controls. Acquisition remains global in scope.

### 7. GLOBAL INFRASTRUCTURE DATA — COVERAGE AND COMPLETENESS

A major outstanding issue is that several infrastructure categories appear to contain records primarily from Africa or only sparse records elsewhere.

Affected categories include:

- Energy infrastructure.
- Airports and airfields.
- Seaports and major harbours.
- Land border crossings.
- Spaceports.

The application must not imply global coverage merely because an acquisition operation completed.

Trace each layer through the entire data pipeline:

1. Source/provider.
2. Acquisition planning.
3. Packet selection.
4. Download and checksum.
5. Import and parsing.
6. Tag classification.
7. Database persistence.
8. Deduplication.
9. Viewport query.
10. Frontend filtering.
11. MapLibre rendering.

Inspect the existing implementations, particularly:

- `bulk_acquisition.py`
- `global_data.py`
- `global_master.py`
- `server.py`
- `page-datasets.mjs`
- Related frontend map-layer and filtering modules.

Investigate:

- Missing Geofabrik extracts.
- Parent/child packet handling.
- Incorrectly marked complete packets.
- Incomplete or interrupted downloads.
- Import transaction failures.
- Node, way and relation classification.
- Geometry handling.
- Tag-register omissions.
- Database deduplication.
- Viewport query filters.
- Frontend layer visibility and filtering.
- Duplicate or missing supplemental records.

The existing Geofabrik/OpenStreetMap implementation uses shared PBF packages. A single physical PBF may contain multiple logical categories. Preserve that relationship and account for it correctly.

The application must not download the entire world merely to run CI validation.

Validate global coverage using source-backed representative records from:

- Africa.
- Asia.
- Europe.
- North America.
- South America.
- Oceania.

Use continent-level counts internally to identify gaps. Do not add continent-selection UI.

Record the source, date, acquisition status, imported record counts and validation method.

Do not invent infrastructure records or claim completeness without evidence.

### 8. INFRASTRUCTURE CLASSIFICATION

Preserve the existing agreed classification hierarchy.

**Energy infrastructure**

Renewable energy:
- Solar.
- Wind.
- Hydro.

Non-renewable energy:
- Oil.
- Gas.
- Coal.
- Nuclear.

Energy transfer and supporting infrastructure:
- Pipelines.
- Refineries.
- Substations.
- LNG terminals.
- Storage facilities.

Storage facilities should identify the stored resource type where the underlying source supports it.

**Transport infrastructure**

- Airports, including airfields.
- Seaports, including major harbours.
- Land border crossings.

Do not add transmission lines.

Do not silently remove or simplify existing agreed classifications.

All sources must be free/open and have their access terms and licensing checked. No paid APIs, subscriptions or API-key dependencies.

### 9. SPACEPORTS — RESTORE AND VALIDATE

The user has observed that spaceports have disappeared from the map.

Existing code reportedly contains both OpenStreetMap-based spaceport/launch-site acquisition and a Wikidata global supplement.

Trace both paths.

Investigate:

- Wikidata query construction.
- Query failures and timeouts.
- Cache validity and expiration.
- Stale-cache handling.
- Empty responses overwriting valid cached data.
- Database persistence.
- Classification into `ports-spaceports`.
- Viewport retrieval.
- Frontend layer registration.
- Visibility and filtering.
- Marker rendering and clustering.

Test known examples where the source supports records:

- Cape Canaveral.
- Vandenberg.
- Kourou.
- Baikonur.
- Satish Dhawan.
- Jiuquan.
- Tanegashima.
- Woomera.

These are validation targets, not permission to fabricate missing records.

Where operator logos are used:

- Verify the operator rather than assuming the owner or controlling organisation is the operator.
- Verify image provenance and licence.
- Use a generic rocket fallback where no suitable verified logo exists.

Preserve existing map interaction and pinning behaviour.

### 10. EMPIRE TIMELINE — EXTEND TO 2026

The current source reportedly hardcodes 1991 as the final year in at least:

- The HTML timeline slider maximum.
- The `dominant_segments()` default final year.

Extend the historical timeline to 2026.

Do not simply extend the 1991 historical segment into later years.

Investigate suitable post-1991 historical and contemporary sources. Use actual evidence and represent unavailable periods as explicit gaps.

Existing sources include OpenHistoricalMap and Cliopatria. Verify their current capabilities, data coverage and access terms.

Test these years:

- 666 BCE.
- 91 BCE.
- 1066.
- 1500.
- 1800.
- 1914.
- 1980.
- 1991.
- 2000.
- 2010.
- 2020.
- 2026.

Also test:

- Rapid timeline scrubbing.
- Forward and backward movement across 1991.
- Missing source data.
- Partial source availability.
- Repeated year selection.
- Cache behaviour.

The dominant-polity timeline colour bar must:

- Be visible.
- Align above the slider.
- Represent the largest documented territorial area among the represented source polities for each interval.
- Display polity names and periods on hover.
- Show gaps where the source evidence is absent.

This is a dataset-derived comparison among represented polities, not a claim of universal political dominance.

Do not invent historical territorial snapshots.

### 11. EMPIRE TERRITORY HOVER LABELS

When the user moves the pointer over an empire's territory on the Historical World Map, display a concise tooltip with the short, recognisable name of the historical polity.

Examples:

- Roman Empire.
- British Empire.
- Abbasid Empire.
- Kingdom of England.

Requirements:

- Identify the actual historical polity represented by the hovered territory.
- Display the name without requiring a click.
- Keep the tooltip compact and legible.
- Position it close to the pointer or relevant territory.
- Do not expose internal identifiers, source metadata or lengthy historical descriptions.
- Support multiple simultaneously visible historical territories.
- Do not interfere with territory selection, capital markers or map navigation.

### 12. EMPIRE CAPITAL MARKERS AND HERALDRY

The existing application reportedly contains `addEmpireCapitalMarker()` and attempts to display emblems on capital markers.

The user has observed that capital markers can eventually appear after leaving the Empire page open. Some appear initially as stars.

The user has also observed heraldry over London for the Kingdom of England in 1342.

This demonstrates that at least one historical heraldry case can work. Preserve that behaviour.

Investigate why capital markers and heraldry are inconsistent or delayed.

Trace:

1. Polity identity.
2. Selected historical year.
3. Historical capital identification.
4. Date-qualified capital position.
5. Coordinates.
6. Emblem identification.
7. Date qualification of the emblem.
8. Source and licence verification.
9. Image retrieval.
10. Cache behaviour.
11. Marker construction.
12. Map rendering.

Requirements:

- Display the historically appropriate capital for the selected year.
- Do not assume that the present-day capital was always the historical capital.
- Display the verified historical emblem when available.
- Do not substitute a modern national flag for a historical emblem.
- Use a visible generic polity/capital marker when a verified emblem is unavailable.
- Ensure the capital marker remains visible independently of whether heraldry exists.
- Ensure markers are clickable and visible above territory polygons.
- Support multiple visible capitals.
- Preserve correct behaviour across zoom levels, map movement, year changes and cache reloads.
- Handle missing or failed images gracefully.

The user has specifically reported that the ordinary capital tooltip currently exposes excessive diagnostic text, including messages resembling:

`Current, Wiki, City, Coordinate, Historical Position, Noted, Independently Dated, No Verified Dated Emblem`

This must be simplified.

The ordinary capital-marker tooltip must display only the capital's name.

Example:

`London`

Remove source descriptions, coordinates, verification labels and messages such as `No verified dated emblem` from the ordinary hover tooltip.

Retain provenance and diagnostic information internally or in an appropriate diagnostic view.

A missing verified emblem is not an error that should be displayed to ordinary map users.

### 13. EMPIRE DETAILS PANEL

The current collapsed/expanded details-panel layout reportedly changes the workspace grid and shrinks the map.

Correct this behaviour.

Requirements:

- The details panel must overlay the map when expanded.
- It must not move, resize or shrink the underlying map.
- Anchor it to an appropriate map edge.
- Use a translucent dark background with a suitable border and shadow.
- Apply bounded height and internal scrolling.
- When collapsed, leave only a compact toggle or rail.
- Do not reserve a permanent grid column.
- Preserve selection and existing details functionality.
- Maintain keyboard accessibility and appropriate `aria-expanded` state.
- Preserve map interaction outside the panel.

### 14. MAP DATA-LOADING INDICATORS

Add a visible data-loading indicator in the top-left corner of both:

1. Situation Map.
2. Historical World Map.

The preferred design is a compact circular indicator that progressively fills green as the tracked loading operation advances.

The indicator must make it apparent when a user should wait because information is still being acquired or processed.

Required states:

- Loading.
- Progressing.
- Complete.
- Partially complete.
- Failed or unavailable.

Implementation requirements:

- Progress must be based on actual tracked work.
- Do not use arbitrary animations as a substitute for measured progress.
- Do not fabricate percentages.
- Where an upstream provider does not report progress, use an indeterminate indicator.
- Track data acquisition and processing separately where possible.
- Account for map-layer preparation and rendering where feasible.
- A completely green circle must mean all tracked tasks for that operation completed successfully.
- A failed provider must not silently count as a successful task.
- Handle concurrent requests.
- Handle retries and timeouts.
- Handle viewport changes and historical-year changes without misleading progress resets.
- Avoid unnecessary repeated loading cycles.
- Keep the indicator compact and prevent obstruction of map controls.
- Provide a clear indication of partial data availability or failure.
- Preserve map usability while loading.

The user should be able to distinguish between an application that has finished loading and one that is still retrieving historical or geographic data.

### 15. SUPPLIED BROWSER-CONSOLE ERRORS

The user has supplied the following actual Edge developer-console observations.

Investigate them individually and trace each request through the frontend, local API route, backend handler and upstream provider.

**A. Cliopatria timeline**

`/api/empire/cliopatria-timeline`

Observed:
- Local request returned 502 Bad Gateway.
- Frontend reported upstream HTTP 404 Not Found.
- `loadEmpireTimelineBar` reported `Dominant-polity timeline unavailable`.

Investigate whether the upstream resource, endpoint, query, fallback or response handling is incorrect.

Ensure the timeline provides a meaningful unavailable or partial-data state rather than silently failing.

**B. Wikidata details**

`/api/empire/wikidata-details?qid=Q15180&year=1927`

Observed:
- 502 Bad Gateway.

Investigate the Wikidata request, historical-year lookup, response parsing, caching, timeout and fallback behaviour.

**C. Historical polity styles**

`/api/empire/polity-styles`

Observed:
- Multiple 502 Bad Gateway responses.
- `applyEmpirePolityStyles` reported upstream HTTP 429 Too Many Requests.
- Requests included large QID lists for different historical years.

Investigate:

- Query size.
- Request batching.
- Concurrency.
- Rate limits.
- Caching.
- Retry and backoff behaviour.
- Duplicate requests.
- Historical-year request scheduling.
- Whether one failure prevents unrelated polity styles from loading.

Do not repeatedly send requests that exceed provider rate limits.

**D. Empire details**

`/api/empire/details?osm_id=2962560&year=1729&name=Portuguese%20Empire`

Observed:
- 502 Bad Gateway.

`/api/empire/details?osm_id=2988786&year=1932&name=United%20States%20Empire`

Observed:
- 502 Bad Gateway.

Trace the details endpoint, underlying data sources, request construction, response handling and fallback behaviour.

**E. Browser extension message**

`content.js:136 Check filename: b:\users\leten\downloads\3dc293d3-5ec1-4207-b083-0410260ecea5, ext = .`

This may originate from a browser extension or injected content script rather than Context.

Test using clean Chromium and Edge profiles with extensions disabled before attributing this message to the application.

Do not modify unrelated extension behaviour.

### 16. API RESILIENCE AND ERROR HANDLING

The 429 responses suggest possible upstream rate-limit pressure, while the 502 responses indicate failures reaching the local frontend. These messages alone do not establish the underlying root causes.

[Inference] Excessive concurrency, insufficient batching, caching or retry controls may contribute. Verify this against backend logs and controlled reproduction.

Investigate and implement appropriate measures:

- Request batching.
- Concurrency limits.
- Provider-specific rate-limit handling.
- Exponential backoff with bounded retries where appropriate.
- Timeouts.
- Cache reuse.
- Cache validity and expiration.
- Stale-but-valid cache fallback where appropriate.
- Response validation.
- Empty-response handling.
- Error classification.
- Partial-result handling.
- Recovery after temporary provider failure.

Important:

- Never overwrite valid cached data with an empty response or failed request.
- Distinguish genuinely missing historical information from a temporary provider failure.
- Do not let one unavailable provider unnecessarily prevent unrelated map features from working.
- Do not present failed or incomplete data as complete.
- Do not retry indefinitely.
- Respect provider terms, limits and attribution requirements.
- Keep free/open data requirements intact.

Add regression tests for:

- HTTP 404.
- HTTP 429.
- HTTP 502.
- Network timeouts.
- Malformed responses.
- Empty responses.
- Partial responses.
- Cache preservation.
- Cache recovery.
- Subsequent successful requests.
- Multiple concurrent historical-year requests.

Document which failures were reproduced, which were fixed, which were simulated and which remain dependent on live provider availability.

### 17. DEVELOPER-CONSOLE AND BROWSER VALIDATION

Reproduce the supplied failures where possible.

Use clean Chromium and Edge profiles with browser extensions disabled.

Check:

- Initial application load.
- Situation Map loading.
- Historical World Map loading.
- Historical-year changes.
- Rapid timeline scrubbing.
- Capital marker retrieval.
- Historical emblem retrieval.
- Territory hover.
- Capital tooltip.
- Empire details panel expansion and collapse.
- Multiple simultaneous historical territories.
- Upstream provider failure and recovery.
- Cache reuse.
- Map resizing and viewport movement.

Review console output and backend logs.

Classify each error as:

- Context frontend defect.
- Context backend defect.
- Upstream provider failure.
- Network failure.
- Browser extension or unrelated browser issue.
- Unresolved.

Do not suppress errors merely to produce a clean console. Correct underlying causes and retain useful diagnostics.

### 18. TESTING AND ACCEPTANCE CRITERIA

All changes must be tested against the actual requirements, not merely whether the application compiles.

**Automated tests**

Run the relevant existing Python and JavaScript test suites. Add regression tests for the changes.

**Data and infrastructure tests**

- Verify acquisition planning.
- Verify shared physical packet accounting.
- Verify import and persistence.
- Verify representative global coverage.
- Verify classification.
- Verify deduplication.
- Verify viewport retrieval.
- Verify missing and incomplete data handling.
- Verify spaceport acquisition and rendering.

**Empire tests**

- Verify timeline years through 2026.
- Verify historical gaps.
- Verify dominant-polity bar behaviour.
- Verify hover labels.
- Verify capital markers.
- Verify dated heraldry.
- Verify generic marker fallback.
- Verify capital tooltip simplification.
- Verify details panel overlay behaviour.
- Verify loading indicators.

**Provider tests**

- Test the relevant live providers where access permits.
- Distinguish live-provider results from mocks.
- Do not claim that mocked responses prove live-provider functionality.

**Browser tests**

Use Chromium and Edge where possible.

**Windows application tests**

Where the environment permits, validate:

- Installer creation.
- Portable package creation.
- Application startup.
- Local server lifecycle.
- Map loading.
- Database/cache persistence.
- Shutdown and restart.
- Version identity.

Do not claim tests were performed if the environment did not permit them.

Maintain a test register with:

- Requirement.
- Test performed.
- Test environment.
- Result.
- Evidence.
- Remaining limitations.

### 19. REQUIRED DOCUMENTATION

Update the existing documentation rather than creating redundant documents.

At minimum, update relevant sections of:

- `Docs/Development/CONTEXT_CURRENT_STATE.md`
- `Docs/Development/CONTEXT_CHANGELOG.md`
- `Docs/Development/CONTEXT_0.5_IMPLEMENTATION_BRIEF.md` only if still relevant to current documentation conventions; otherwise use the existing appropriate version-specific document.
- `Docs/Releases/CONTEXT_RELEASE_MANIFEST.txt`
- `Docs/Releases/GENERATED_FILES_SHA256.txt`
- `Docs/Handovers/CONTEXT_THREAD_HANDOVER.md`

Record:

- Application version.
- Branch and exact source commit.
- Changes implemented.
- Defects discovered.
- Defects corrected.
- Tests and actual results.
- Live-provider validation.
- Browser validation.
- Windows build validation.
- GitHub Actions run IDs and statuses.
- Artefact locations.
- SHA-256 checksums.
- Known limitations.
- User acceptance status.
- Next steps.

Do not duplicate or overwrite historical evidence.

### 20. WINDOWS BUILD AND ARTEFACT REQUIREMENTS

Produce a Windows build candidate for user testing.

Preserve the established packaging conventions.

Required outputs:

- Windows installer.
- Portable ZIP, where supported by the existing packaging process.
- Versioned source snapshot.
- SHA-256 checksum.
- Validation report.
- Relevant test evidence.

Use the established GitHub Actions workflow to build and package the application.

After the workflow completes:

1. Inspect its status and logs.
2. Retrieve the actual artefacts.
3. Verify the exact files exist.
4. Verify ZIP integrity.
5. Verify archive contents.
6. Verify the version metadata.
7. Verify SHA-256 checksums.
8. Test extraction and application startup where the environment permits.
9. Record any validation limitations.

Do not treat a successful workflow or artefact upload as proof that the application works.

Do not reuse unverified sandbox paths or previous build links.

### 21. CORRECTION REGISTER

Maintain a correction register covering at least:

1. Compact Situation Map dataset selector.
2. Offline Data Manager category selection.
3. Shared acquisition state.
4. Download preflight and storage estimates.
5. Global infrastructure coverage.
6. Infrastructure classification and import.
7. Spaceport disappearance.
8. Empire timeline extension to 2026.
9. Dominant-polity timeline availability.
10. Empire territory hover labels.
11. Capital-marker visibility.
12. Historical heraldry consistency.
13. Capital tooltip simplification.
14. Empire details-panel overlay.
15. Situation Map loading indicator.
16. Historical World Map loading indicator.
17. Cliopatria 404/502 failure.
18. Wikidata details 502 failure.
19. Polity styles 429/502 failures.
20. Empire details 502 failures.
21. API caching, batching, retries and resilience.
22. Browser-console diagnostic classification.
23. Version identity consistency.
24. Windows packaging and validation.

For each item, record:

- Existing behaviour.
- Expected behaviour.
- Root cause, if established.
- Proposed correction.
- Files affected.
- Dependencies.
- Tests.
- Actual result.
- Remaining limitations.

Do not mark an item complete merely because code was changed.

### 22. IMPLEMENTATION ORDER

Use a controlled sequence:

**Phase 1 — Baseline and diagnosis**
- Verify repository, branch and commit.
- Inspect documentation and workflows.
- Inspect relevant source and tests.
- Establish correction register.
- Reproduce and classify reported failures.

**Phase 2 — Acquisition and data correctness**
- Correct Offline Data Manager.
- Correct dataset selection.
- Correct shared acquisition state.
- Investigate infrastructure coverage.
- Correct spaceport acquisition and rendering.

**Phase 3 — Historical map**
- Extend timeline to 2026.
- Correct timeline data handling.
- Correct historical polity styling.
- Add territory hover labels.
- Correct capital markers and heraldry.
- Simplify capital tooltips.
- Correct details-panel overlay.

**Phase 4 — Loading and resilience**
- Add both map loading indicators.
- Implement accurate progress tracking.
- Correct provider batching, rate limiting and caching.
- Correct error and partial-data states.

**Phase 5 — Validation**
- Run automated tests.
- Run browser tests.
- Run live-provider tests where possible.
- Validate data coverage.
- Validate Windows lifecycle where possible.
- Correct failures and retest.

**Phase 6 — Build and documentation**
- Build the Windows candidate.
- Verify installer and portable ZIP.
- Generate checksums.
- Produce validation report.
- Update documentation and handover.
- Report outstanding user-acceptance tests.

This order may be adjusted where dependencies require it, but changes must remain focused and traceable.

### 23. FINAL REPORT

At completion, provide a clear report containing:

1. Verified source baseline.
2. Development branch and commit.
3. Changes implemented.
4. Corrections not implemented and reasons.
5. Tests actually executed.
6. Test results.
7. Live-provider results.
8. Browser results.
9. Global infrastructure coverage evidence.
10. Known limitations and unresolved failures.
11. GitHub Actions run IDs and results.
12. Windows installer and portable ZIP links.
13. SHA-256 checksums.
14. Validation report.
15. User-testing instructions.
16. Confirmation that no protected merge, publication, deployment or final release occurred.

Explicitly distinguish:
- Implemented.
- Automated-tested.
- Live-provider-tested.
- Browser-tested.
- Internally validated.
- Awaiting user testing.
- Blocked or unverified.

### 24. FINAL AUTHORITY AND SCOPE

Implement the requested 1.2.3.4 amendments while preserving existing accepted functionality.

Do not silently expand the scope.

Do not remove existing features simply because their data sources are temporarily unavailable.

Do not claim global completeness without evidence.

Do not invent data, historical boundaries, emblems, provider results or test outcomes.

Do not weaken tests or validation requirements to obtain a green build.

Do not merge into protected branches, publish, deploy or declare a final release without explicit approval.

The deliverable is a tested and documented **Context 1.2.3.4 Windows development build candidate**, ready for user acceptance testing.

User acceptance remains pending until the user has tested the build.
