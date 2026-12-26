# Context 0.8.2 — Build specification

## Objective
Build the next focused Situation Map release on the accepted 0.8.1 validation-candidate baseline. Preserve accepted functionality, user data and caches.

## Approved changes

### Non-Terrestrial Assets Finder
- Rename the existing Space Station Finder panel to **Non-Terrestrial Assets Finder**.
- Provide Space Station Finder and Aircraft Finder modes.
- Preserve the CelesTrak station catalogue, selector, refresh and map-navigation behaviour.
- Filter currently available in-memory aircraft records by registration/tail-number prefix, case-insensitively. Each additional character refines the prefix match.
- Show only known matching registrations; unknown prefixes return no matches.
- Selecting a result enables its aircraft class, navigates to its coordinates and identifies it using the existing selected-asset detail.
- Provide refresh using the existing viewport-aware aircraft loader. This is not a global historical registration database.

### Global Activity Map full screen
- Add a full-screen control to the existing Global Activity Map panel.
- Use the browser Fullscreen API on the existing panel; do not instantiate another map or navigate to another page.
- Preserve pan, zoom, selection, layer controls and map state.
- Escape exits through native browser behaviour; provide a visible exit control.
- Resize the existing MapLibre instance on fullscreenchange and restore the dashboard layout on exit.

### Map-resource resilience
- Add at most one bounded retry for transient network failures and retryable HTTP statuses (408, 429, 500, 502, 503, 504) in the persistent raster tile protocol.
- Respect request aborts; use short bounded delays; no infinite retries or unbounded concurrency.
- Record provider/source/tile context when exposed by MapLibre and distinguish likely network failures from HTTP/data errors.
- Retain successful cache entries. Do not clear caches, overwrite valid data with failed/empty responses or extend cache lifetimes.
- GEBCO and Terrarium errors remain distinct; no unrelated provider fallback.

## Preservation
- Preserve approved icon atlas and all 0.8.1 layers, tracking, pinning, clustering, NASA date-domain logic and Blue Marble fallback.
- Preserve SQLite, IndexedDB database 'context-local-cache-v1' and store 'datasets', localStorage, origin http://127.0.0.1:8787, Edge profile and geographic/raster caches.
- Keep deferred infrastructure acquisition disabled. No full-world synchronisation.
- Do not merge to main or create the 1.0 branch before explicit user acceptance.

## Validation
- Retain 0.8.0 and 0.8.1 regressions.
- Add Python source-contract checks and Playwright tests for K, KN, KN1, no-match, selection, fullscreen and Escape.
- Run Edge and Chromium browser acceptance, JS syntax, Python compilation and suite, satellite OMM/SGP4, best-effort provider checks, required-file and ZIP-integrity checks.
- Separate automated validation, provider availability and user acceptance.

Status: specification for 0.8.2 development; user acceptance pending.
