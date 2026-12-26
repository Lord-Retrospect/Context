# Context 0.8.2 — Build report

Status: automated validation candidate; user acceptance pending.

## Implemented
- Renamed the existing Space Station Finder panel to Non-Terrestrial Assets Finder.
- Added Space Station Finder and Aircraft Finder modes.
- Added case-insensitive prefix autocomplete over currently available aircraft records, no-match state, refresh and map selection.
- Added full-screen mode to the existing Global Activity Map, visible exit control, native Escape handling and MapLibre resize on fullscreenchange.
- Added bounded retries for transient map tile connection failures and retryable HTTP responses, with structured resource diagnostics.

## Validation
CI results must be copied from the actual 0.8.2 run. Edge, Chromium, Python, JavaScript, satellite propagation, live provider and archive integrity results are reported separately. Provider smoke tests are best-effort.

## Preservation
- Existing SQLite database and local data directory are excluded from the candidate archive, not deleted.
- Existing origin, IndexedDB database 'context-local-cache-v1', store 'datasets', localStorage, geographic/raster caches and Edge profile remain unchanged.
- Deferred infrastructure acquisition remains disabled; no full-world sync is run.
- Approved icon atlas and 0.8.1 functionality retained.

## Limitations
- Aircraft suggestions cover only currently available in-memory viewport-feed records; not a global historical registry.
- The supplied console errors do not establish one root cause. Retries apply to the custom raster tile protocol; other map paths are separately diagnosed.
- Target-machine user acceptance remains outstanding.

This is a validation candidate, not a final release.
