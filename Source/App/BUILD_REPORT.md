# Context 0.6.2 — Build report

<badge>Automated validation passed · candidate for user testing</badge>

## Build identity
- Version: **0.6.2**.
- Working branch: `context-0.6.2-dev`.
- Candidate source commit: `74998f220bd14bc830f0658441d79c9036832eb8`.
- Base: `context-0.6.1-dev` at `7c055c9225453d246d043e4b40c656037b276732`.
- Browser tab: `Context 0.6.2 — OSINT`.
- Sidebar label: `CONTEXT 0.6.2`.
- Local server user-agent/version metadata and `START.bat` window title identify 0.6.2.
- `main` remains unchanged at `50d3e2cc4c34691d92fc90d216ce58025b609e6d`.

## Automated verification
The final validation run completed successfully:
- JavaScript syntax: passed.
- Python syntax: passed.
- 0.6.2 application identity gate: passed.
- Satellite OMM/SGP4 propagation test: passed.
- Microsoft Edge browser dashboard/map acceptance: passed.
- Chromium browser dashboard/map acceptance: passed.
- Runtime group visibility tests: passed in both browsers, including mixed-state group hide/show and preservation of individual child preferences.
- Runtime style transition tests: passed in both browsers, including rapid 3D/Bright/Dark changes and preservation of map centre, zoom and bearing.
- Python regression suite: **37 tests passed**.
- ZIP required-file and integrity checks: passed.
- Candidate artifact upload: passed.

## Candidate package
- Archive: `Context_0.6.2-validation-candidate.zip`.
- Inner candidate archive size: **637,150 bytes**.
- Inner candidate SHA-256: `458f69dcaf54cdddcf10769802cc3169b38a8657986b8bd25dd749c231e6ce62`.
- GitHub Actions artifact: `Context-0.6.2-validation-candidate`.
- Artifact ID: `17800321924`.
- Validation run: `https://github.com/Lord-Retrospect/Context/actions/runs/51663239954`.
- GitHub artifact digest (outer uploaded artifact): `sha256:4484a0a038266f03bf9c06a4894d519d1d1500cc3025f2e574284023401f9dc9`.

## Live-provider smoke results
- 10 checks passed.
- 4 World Bank indicator checks were reported as archived by their provider.
- The archived indicators are existing data-source status findings outside the Situation Map scope. No changes were made to the feature-complete non-map pages.

## Scope and limitations
- This is a **validation candidate**, not a release. Do not merge to `main` until user testing and acceptance.
- Situation Map changes are implemented and automated browser tests pass.
- Automated browser tests use deterministic fixtures. They do not establish that every live OpenFreeMap style/font/sprite endpoint, NASA GIBS, GEBCO or terrain tile is currently available in the user's environment.
- The new event-cluster aggregate summary, Sync Now's full resource preparation, live aircraft refresh/backoff and real provider cache reuse still require confirmation in the installed app.
- The CI environment cannot inspect the user's existing Edge profile or IndexedDB. No user cache was cleared or migrated by this build. The existing origin `http://127.0.0.1:8787`, profile and geographic cache must be retained during installation/testing.
- Infrastructure acquisition and controls remain deferred.

## Handoff
Install the candidate alongside the existing local app using the established local workflow, retaining the same browser profile and origin. Test the outstanding map/provider/cache behaviours and report any console errors or visual regressions before accepting 0.6.2.
