# Context 0.6 — build and validation report

## Build identity

- Version: 0.6
- Repository: Lord-Retrospect/Context
- Development branch: context-0.6-dev
- Starting point: validated 0.5.1 corrective candidate, including the persistent map visibility footer.
- Implementation source commit: ba5a994c41e537f1ad2b82508cce86cc7eefc39b
- Report-only update commit: b20a7f4ea61bdde70da0353e309df64b38e6966d
- Validation: the 0.6 acceptance workflow completed successfully on both the implementation commit and the report-only update.
- main remains unchanged; no merge or release publication is authorised.
- Package: Context_0.6-validation-candidate.zip (user-test candidate, not a final accepted release).

## Implemented scope

- Application/server identity is 0.6.
- Accepted navigation order and existing application pages are carried forward.
- Consolidated Statistics, chart hover/crosshair, axis readability, World/country switching and geography brief are carried forward.
- Currency and Commodities are retained as user-accepted feature complete.
- Situation Map visibility controls remain in the persistent footer, independent of Data Synchronization.
- Situation Map layer controls show only Events and Aircraft & Space.
- Event layers: earthquakes, natural events, conflict records and global weather events.
- Aircraft & Space layers: aircraft and tracked orbital objects; Space Station Finder remains available.
- Point Weather and Weather Search remain available.
- All infrastructure groups and individual infrastructure selectors are removed from the 0.6 map controls.
- Infrastructure acquisition remains disabled through startup, movement, manual refresh, scheduler and direct acquisition entry points.
- Infrastructure implementation and the existing priority research remain in source for later incremental reintroduction.

## Selective cache migration

The first 0.6 map startup runs a one-time migration against IndexedDB context-local-cache-v1 / datasets.

- Removes only records whose key is infra:<known-infrastructure-layer>:<tile> for the 15 known deferred infrastructure layers.
- Resets only saved infrastructure layer selections to off.
- Removes infrastructure-specific retry/failure diagnostics and obsolete infrastructure sync timestamps.
- Removes any matching infrastructure map sources, layers and custom glyph images if present.
- Leaves unrelated map tile records, core datasets, SQLite, the application data directory, browser origin/profile, saved map layout and other preferences untouched.
- Does not clear all IndexedDB, localStorage, browser site data or the browser cache.
- Does not run a full-world geographic synchronisation.

Automated browser fixture evidence confirms the seeded infrastructure vector record is removed, the seeded NASA raster record remains, the saved infrastructure selection becomes false, and an unrelated event-layer preference remains unchanged. This is an isolated fixture test; it does not inspect the user's actual Edge profile or physical cache.

## Automated validation

**Workflow 51570718060 completed successfully.**

| Check | Result |
|---|---|
| JavaScript syntax | Passed |
| Python syntax | Passed |
| Satellite OMM/SGP4 propagation | Passed |
| Microsoft Edge browser acceptance | Passed |
| Chromium browser acceptance | Passed |
| Browser page errors | None reported in either browser run |
| Browser API request fixture | 28 requests; no infrastructure API request |
| Map camera movement regression | Passed |
| Unit/regression suite | 29 tests passed |
| ZIP integrity | Passed |
| Required package files | Passed |
| User data/runtime debris exclusion | Passed |

The browser acceptance suite uses controlled API fixtures. It validates UI behaviour, map interactions, the cache migration logic and request isolation; it does not establish that every live public feed has current records at the user's location.

## Live-provider checks

The workflow ran 13 small live availability/schema checks without accessing user data or performing a geographic sync.

**9 passed:**
- World Bank energy use per capita for World and Uganda.
- World Bank population for World and Uganda.
- Derived total energy use using same-year per-capita energy and population.
- Our World in Data CO2 emissions per capita.
- Frankfurter currency catalogue and USD reference rates (including UGX).
- CelesTrak station OMM CSV: 17 rows returned, all 17 passed OMM-field validation.

**4 archived/unavailable:**
- World Bank CO2 emissions per capita indicator for World and Uganda.
- World Bank total energy use indicator for World and Uganda.

The World Bank API explicitly reported those four indicators as not found or archived. The application uses the separate OWID CO2 source and derives total energy from the available energy-per-capita and population series; those corresponding smoke checks passed.

**Not live-verified by this workflow:** USGS earthquakes, NASA EONET natural events, UCDP conflict records, Uganda/GDACS/NOAA weather alerts, ADS-B aircraft positions, and the visual satellite catalogue. These features were covered by browser fixtures or code-path regression tests, not by live-provider checks. CelesTrak station catalogue availability was live-verified; the visual satellite catalogue was not.

## 0.6 acceptance status

| Requirement | Evidence/status |
|---|---|
| 0.6-01 — Only Events and Aircraft & Space controls | Automated browser test passed |
| 0.6-02 — No infrastructure acquisition requests | Automated browser fixture passed; live network isolation not separately packet-captured |
| 0.6-03 — Selective infrastructure cache removal | Automated IndexedDB fixture passed |
| 0.6-04 — Raster cache preservation | Seeded NASA raster record preserved in browser fixture |
| 0.6-05 — Other non-infrastructure cache preservation | Raster fixture passed; full existing user cache not inspected |
| 0.6-06 — Infrastructure selections off; core preference retained | Automated browser fixture passed |
| 0.6-07 — No residual infrastructure map sources/layers | Cleanup implemented; no dedicated runtime source enumeration test yet |
| 0.6-08 — Persistent map visibility footer | Automated Edge and Chromium tests passed |
| 0.6-09 — All core feeds live | Not verified; several providers were not part of live smoke checks |
| 0.6-10 — Station and visual satellite catalogue separation | Fixture tests passed; station catalogue live check passed; visual catalogue live check pending |
| 0.6-11 — Point Weather | Browser fixture passed; live weather lookup pending |
| 0.6-12 — User data/profile preservation | Upgrade safeguards implemented; actual user profile/cache preservation awaits user installation test |
| 0.6-13 — Package integrity and SHA-256 | Passed |
| 0.6-14 — Evidence report | Completed |

## Candidate archive

- Archive: Context_0.6-validation-candidate.zip
- Archive size and SHA-256 are recorded in the companion Context_0.6-validation-candidate.sha256 sidecar and the successful packaging workflow output; use that sidecar to verify the downloaded archive.
- ZIP integrity: passed.
- Required-file checks: passed.
- Candidate excludes the local data directory, SQLite files and runtime debris.
- GitHub Actions artifact: Context-0.6-validation-candidate, run 51570718060.

## Installation and preservation instructions

1. Stop any running Context server.
2. Extract the new Context_0.6 folder separately; do not overwrite the 0.5.1 folder.
3. Copy the existing data directory into the new folder without overwriting the existing database.
4. Run START.bat and keep the local server running.
5. Continue using http://127.0.0.1:8787 and the same Edge profile.
6. Do not manually clear site data or the browser cache. The one-time selective migration handles known infrastructure records.
7. Do not initiate a full-world sync during initial testing.

## Release state

**Ready for user testing as a 0.6 validation candidate, with the limitations above.** This is not a final accepted release. Live map feed verification and the user's installation/acceptance remain pending. Do not merge into main until the user accepts the build.
