# Context 0.6.3 — Build report

<badge>Automated validation passed · candidate for user testing</badge>

## Build identity
- Version: **0.6.3**.
- Branch: `context-0.6.3-dev`.
- Code commit validated: `60074565655fb0ac5bb09b5d2211fce75dc57d82`.
- Validation run: [GitHub Actions run 51719593139](https://github.com/Lord-Retrospect/Context/actions/runs/51719593139).
- Browser tab: `Context 0.6.3 — OSINT`.
- Sidebar label: `CONTEXT 0.6.3`.
- Server user-agent and startup window title identify 0.6.3.
- `main` remains unchanged at `50d3e2cc4c34691d92fc90d216ce58025b609e6d`.

## Automated verification
- JavaScript and Python syntax: passed.
- Version identity gate: passed.
- Satellite OMM/SGP4 propagation: passed.
- Microsoft Edge browser acceptance: passed.
- Chromium browser acceptance: passed.
- Delayed-style startup test: passed; MapLibre is instantiated before the delayed style response returns.
- Style switching and map camera preservation: passed in both browser suites.
- Horizontal Visible Dashboard Windows layout: passed in both browser suites.
- Group and individual visibility persistence: passed in both browser suites.
- Python regression suite: **41 tests passed**.
- Live public-provider smoke checks: **10 passed; 4 World Bank indicator checks archived by the provider**.
- Candidate archive required-file and ZIP integrity checks: passed.

## Diagnosis and corrective changes
- The 0.6.2 startup path awaited a separate OpenFreeMap style fetch before constructing MapLibre. A pending style request could leave the map instance unset; style selection then returned early and Sync Now silently skipped map-resource preparation.
- Sync Now previously displayed a generic completion notice even when the map-resource stage had been skipped, and it had no progress element.
- The 0.6.3 map is constructed immediately with the selected style URL. OpenFreeMap Style, Source, Tile, Glyphs and Sprite requests are routed through the persistent cache protocol, with JSON decoded according to MapLibre's request type.
- Map-resource requests used by the cache preparation routines have bounded timeouts. Map initialisation and resource errors are surfaced explicitly.
- Sync Now now has a progress bar, stage and percentage reporting, and explicit skipped/failed results when the base map is not ready.
- Operational Tools and Event Reports controls now lay out horizontally and wrap.

## Live-provider caveat
The automated browser tests use deterministic provider fixtures. They verify application behaviour and the custom protocol contract, but do not establish that every OpenFreeMap, NASA GIBS, GEBCO or terrain endpoint is reachable from the user's PC. Actual live style, glyph, vector-tile and raster-overlay rendering remains part of user acceptance.

The four archived World Bank checks concern the CO₂ and total-energy indicator identifiers. They are unrelated to the Situation Map changes; alternative energy-per-capita and other provider checks passed.

## Data and cache preservation
- No IndexedDB database or object-store replacement.
- No cache clearing or full-world synchronisation.
- Preserve `context-local-cache-v1` / `datasets`, existing Edge profile, local data directory and SQLite database.
- Keep origin `http://127.0.0.1:8787`.
- Infrastructure controls and acquisition remain deferred.
- The CI environment did not access or modify the user's browser profile or cache.

## Handoff
This is a **validation candidate, not a release**. Install using the established local workflow, keep the same Edge profile and origin, and test live map styles, layers, Sync Now and cache preservation. Do not merge to `main` until user acceptance.
