# Context 0.5.1 — corrective build report (work in progress)

## Build identity and repository state

- Repository: `Lord-Retrospect/Context`
- Development branch: `context-0.5.1-dev`
- The corrective branch is isolated from `main`; no release merge or release artifact has been created.
- Application version references are set to 0.5.1 in the inspected source files.
- Preserve the existing `data` directory, SQLite database, Edge profile, origin `http://127.0.0.1:8787`, IndexedDB database/store `context-local-cache-v1/datasets`, raster tiles and saved layer selections. No cache reset or forced full-world sync is part of this build.

## Corrective work present in source

### Navigation and Statistics
- Navigation source order is Situation Map, Domain Query, Commodities, Currency, Statistics, News, Data.
- Country Profiles is no longer a separate navigation page; Statistics is the consolidated page.
- World Bank requests explicitly select WDI source 2.
- A valid empty WDI response is now kept as an empty series instead of being retried as an unqualified request.
- Partial World Bank responses are not stored as fresh server-cache entries; a later request can retry failed indicators.
- CO₂, total energy use and energy use per capita indicator identifiers and units remain in the indicator registry.
- These are source-level changes. Live World and country observations, chart selection and the previous API error have not yet been verified against the running application.

### Situation Map and orbital data
- Exact navigation and layer-group order are present in source.
- The obsolete Space & Air navigation page is absent from the inspected HTML.
- The map movement timer is declared in shared scope.
- A fallback image is added for the MapLibre `circle-11` missing-style-image event.
- CelesTrak station and visual-object groups use separate persistent cache files and a versioned OMM cache schema.
- **Orbital defect found and corrected:** the earlier parser retained only a subset of CSV fields and the client attempted a non-existent `satellite.js` CSV parser before passing incomplete objects to `json2satrec`. The parser now converts the OMM numeric fields to numbers, the client uses `json2satrec`, and legacy incomplete cache entries are not treated as valid OMM data.
- A Python regression test and a Node test using pinned `satellite.js@7.2.0` have been added. They have not yet been executed in a confirmed Actions run or target browser.

### Geographic synchronisation
- Source code limits automatic sync to enabled infrastructure layers and uses one two-worker browser queue.
- Server code includes per-provider semaphores, cooldowns, Retry-After handling, bounded backoff and selective subdivision.
- Valid empty FeatureCollections are distinguished from malformed or incomplete responses; oversized responses are not silently truncated and cached as complete.
- The browser now preserves the server's error object and Retry-After value when an infrastructure request returns an unavailable result.
- Successful Overpass responses now expose provider-declared bytes separately from received bytes and processed GeoJSON size.
- The per-layer size table now has a separate declared-response column; the table values align with their headings.
- The sync panel reports cached payload estimates, received upstream bytes, processed GeoJSON bytes, feature counts and tile progress.
- **No controlled sync benchmark has been run.** No measured layer-size ranking, byte total, cache-hit rate, throughput, elapsed time or evidence of a minutes-long sync is available. Do not start a full-world sync to obtain these measurements.

### Other pages and presentation
- Currency FX response validation and the existing pagehide/pageshow socket lifecycle code remain in place.
- Local MapLibre CSS and its licence are included in the source tree.
- Commodities ETA and other page functionality still require regression testing.
- Independent sub-window move/resize code is present but has not been exercised in Edge.

## Automated tests added

`Tests/test_context_051.py` covers:
- exact navigation order and duplicate HTML IDs;
- version identity and local MapLibre stylesheet presence;
- layer-group order, obsolete-page removal, map fallback and timer declarations;
- selected-layer sync scoping and byte telemetry relationships;
- station/visual catalogue separation and CelesTrak cache migration;
- currency socket lifecycle and Frankfurter route presence;
- World Bank valid-empty and fallback behaviour, plus partial-response cache behaviour;
- Overpass valid-empty, malformed and oversized responses;
- Frankfurter v2 currency schema and byte count;
- local health endpoint smoke test.

`Tests/test_satellite_omm.mjs` exercises OMM JSON parsing and SGP4 propagation using the pinned satellite.js version.

`.github/workflows/validate-051.yml` targets `context-0.5.1-dev`, runs syntax and regression checks, and creates a non-release validation candidate archive only after those checks pass. It does not write a release ZIP into `Source/Releases`.

**Execution status:** The test suite and workflow have been committed, but the GitHub Actions run lookup returned no run for the inspected development commits. Therefore none of these tests is recorded as PASS yet. The workflow execution path itself remains to be confirmed.

## Verification still outstanding

- Confirm GitHub Actions actually starts for `context-0.5.1-dev`; investigate repository Actions permissions or trigger configuration if it does not.
- Execute all Python, JavaScript and satellite.js tests and fix any failures.
- Run the live World Bank endpoints for World and at least one country; verify the three requested indicators and their actual source responses.
- Verify CelesTrak station catalogue, station finder population, visual catalogue retrieval only when enabled, SGP4 positions and map rendering.
- Run a controlled, limited viewport sync using selected layers only; collect per-layer requests, exact upstream bytes, declared bytes, processed GeoJSON bytes, cache payload estimates, feature counts, cache hits, retries, errors, throughput and elapsed time.
- Verify provider cooldown, Retry-After, bounded concurrency, in-flight deduplication, subdivision and cache preservation under failure.
- Verify raster imagery, terrain and GEBCO tile cache reuse without clearing existing browser data.
- Verify map pan/zoom/resize, all independent dashboard sub-window interactions, layer collapse/selection persistence and `circle-11` behaviour in Edge.
- Verify Frankfurter live currency catalogue/conversion, market socket BFCache behaviour, Commodities, Domain Query, News and Data pages.
- Confirm source licensing, attribution, quotas, rate limits and caching policies for every provider.
- Update the correction register only when evidence exists. It currently remains open; no requirement is marked passed solely because code is present.

## Release status

**Not a release. Do not install as a final 0.5.1 build. Do not merge into `main`.**

No `Context_0.5.1.zip` or release checksum has been created. The only intended package at this stage is a clearly labelled validation candidate produced by the dedicated workflow after its checks pass. Final release packaging remains blocked on automated test execution, live-provider checks and Windows/Edge acceptance.
