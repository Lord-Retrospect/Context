# Context 0.8.8 — Build Report

**Status:** Validation candidate built; automated validation passed. Independent user acceptance is pending.

## Repository baseline
- Repository: `Lord-Retrospect/Context`
- Development branch: `context-0.8.8-dev`
- Parent release baseline: 0.8.7 development candidate
- Main branch remains unchanged.
- No merge, deployment or final release has been authorised.

## Implemented
- Re-enabled bounded, viewport-driven infrastructure acquisition and added server-side query mappings for the approved 23 Ports, Energy and Comms layer identifiers.
- Preserved local GeoJSON/CSV imports and existing cache data.
- Added initial map-language reapplication after style readiness.
- Updated map-control alignment and natural-height behaviour, with viewport-constrained scrolling.
- Consolidated the Events workspace into one stream with category and rolling time-window selectors.
- Added newest-first conflict sorting, location grouping and first-seen-aware notifications, with periodic refresh.
- Unified dark Context styling for selection detail dialogs.
- Added an independent orbital icon fallback if the existing icon atlas cannot be used.

## Automated validation evidence
- Edge browser acceptance: passed.
- Chromium browser acceptance: passed.
- JavaScript syntax and focused checks: passed.
- Python regression suite: **125 tests passed**.
- Live public-provider smoke checks: **38 passed, 4 archived/unavailable, 0 failed**.
- ZIP integrity check: passed.
- Extracted-package launch and health check: passed.
- Local infrastructure import, merge, storage-resource and line-only pipeline checks: passed.

The live-provider checks were small availability/schema checks only. They did not perform a global geographic infrastructure sync or inspect the user's cache. The four archived checks are World Bank indicators that the provider reports as deleted or archived; they are not counted as successful.

## Candidate package
The validation workflow produces `Context-0.8.8.zip` and a matching `.sha256` sidecar. The authoritative archive size and checksum are supplied alongside the downloadable artifact rather than embedded here, avoiding a self-referential archive digest.

## Known limitations and outstanding work
- The replacement logo and new icon catalogue were supplied in the conversation but their binary files have not been committed to the repository. Existing packaged assets are retained to avoid broken references. The logo/icon replacement is **not included** in this candidate.
- Infrastructure acquisition uses bounded visible-viewport Overpass queries. It is not a global inventory download. Coverage depends on OSM tagging and provider availability; specialist energy datasets can still be added through local import.
- The browser suite validates the workspace controls and initial state. It does not replace a visual review of every layout or a full live geographic sync test.
- User acceptance on the user's existing installation and data remains pending.

## Next stage
Test the candidate on the existing installation without clearing its caches or user data. Report any differences in infrastructure results, labels, panel layout, event filters, conflict notifications or selection details. Do not treat this validation candidate as a final release until the outstanding assets and user testing are addressed.
