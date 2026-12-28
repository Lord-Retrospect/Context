# Context 1.0 — build summary

**Status:** Internally built validation candidate. Automated source and regression checks passed; browser-rendered zoom comparison, live-provider verification and independent user acceptance remain outstanding.

- **Baseline:** User-supplied `Context-0.9.1(1).zip`, version 0.9.1.
- **Scope:** Approved icon atlas mapping and rendering, category-specific terrestrial markers, separate hot/cold clusters, orbital unknown mapping, removal of active infrastructure workflows, and exact 1.0 version identity.
- **Preservation:** Existing local data, SQLite database, browser storage, deferred infrastructure caches and imported infrastructure files are not deleted or reset.
- **Development:** Internal only. No GitHub or GitHub Actions operations were performed.

See `Docs/Development/CONTEXT_1.0_BUILD_REPORT.md` and `Docs/Development/CONTEXT_1.0_ACCEPTANCE_REGISTER.md` for implementation details, tests, limitations and acceptance status.

## Console diagnostic correction iteration — 28 December 2026

### CelesTrak specialist-group failures
- Optional satellite-group upstream failures no longer become HTTP 502 responses from `/api/satellites`; the endpoint returns a structured `status: unavailable` payload for that group. Unsupported group names remain HTTP 400.
- A failed group is placed in a five-minute in-process retry cooldown to avoid repeatedly requesting the same unavailable CelesTrak group during refresh loops. A successful later fetch clears the cooldown.
- Previously cached group data is returned with `status: stale` when refresh fails or the group is in cooldown. The browser merges successful groups independently and preserves already loaded orbital records when a refresh has no successful groups.
- The browser now treats structured `unavailable` responses as failed groups, rather than counting them as successful empty catalogues. Partial group failures remain visible in the status line and console warning.

### Map control and legend sprite diagnosis
- Correction to the earlier hypothesis: the layer-control icon positions use 30-pixel cell coordinates, and the later CSS override scales that atlas to 150 × 360 pixels; those two values are aligned. A general 30-pixel coordinate mismatch was therefore not established.
- A separate confirmed defect existed in the on-map legend and orbital type swatches: their CSS scaled the 12-row atlas to only 90 × 54 pixels while selecting cells across the full atlas. Those backgrounds are now scaled to 90 × 216 pixels so the 18-pixel cell positions address the full sheet.
- This is a temporary correction to the existing sprite display, not a replacement for the requested individually rebuilt SVG artwork.

### MapLibre interstate-shield filter
- The OpenFreeMap `highway-shield-us-interstate` layer is inspected during style normalisation. If its filter contains a null value, only that malformed filter is replaced with an expression that retains the US-interstate network condition, LineString geometry condition and numeric reference-length range 1–6.
- The normalised style is stored under cache schema key `v5`, so previously cached uncorrected style definitions are not reused as current. Other layer filters are unchanged.

### Validation
- Added Node regression checks for the null-filter correction, preservation of unrelated filters, style-cache version and partial satellite handling.
- Added Python tests for CelesTrak cooldown, stale persistent-cache preservation and structured HTTP 200 failure responses.
- Browser/MapLibre runtime verification remains pending in this environment.

### Icon reference and outstanding work
- Located the user's Library reference image: `/Context App/icons catalogue.webp` (864 × 1152). This is the requested visual source for the replacement icon artwork.
- The 0.9.1 raster atlas is not accepted as the artwork source for the replacement set. No new icon artwork has yet been integrated into the application in this correction iteration.
- The 56 individual SVG drafts and review sheet remain a separate approval gate; integration into map markers, clusters and controls must wait for user approval of those designs.

### Console-correction candidate package
- Candidate: `Context-1.0-console-resilience-correction.zip`; file count and byte size are verified from the archive.
- SHA-256: recorded in the adjacent `.sha256` sidecar.
- ZIP integrity and clean extraction: passed. Runtime `data/`, SQLite data, Python bytecode and `__pycache__` are excluded.
- Extracted package server smoke test: `/api/health` returned HTTP 200 and version `1.0`.
- Automated validation: 21 Python tests passed; 27 terrestrial classification cases passed; clustering/classification assertions passed; OMM/SGP4 test passed; new MapLibre style and partial-satellite regression test passed; JavaScript syntax and Python compilation passed.
- Browser rendering, actual MapLibre runtime behaviour and user acceptance remain unverified. This archive contains the console resilience corrections only; it does not resolve the user's reported icon-artwork defect.


## Icon replacement — 28 December 2026
- Replaced the defective icon atlas with a high-resolution 56-category pictogram set (600 × 1440 px; 120 × 120 px per cell).
- Updated MapLibre atlas registration, category aliases, legend mappings and layer-control sprites.
- Group and subtype toggles now display the same icon family used by map markers and clusters.
- Automated checks and browser limitations are documented in `Docs/Development/CONTEXT_1.0_BUILD_REPORT.md`.


## Validation completed for icon replacement candidate
- 22 Python acceptance tests passed.
- JavaScript syntax, Node regression, clustering, 27 terrestrial classification cases and satellite OMM/SGP4 tests passed.
- The replacement atlas passed 600 × 1440 dimension, PNG CRC and 56/56 non-empty cell checks.
- Local server health and application-root GET returned HTTP 200; disabled infrastructure GET returned HTTP 410.
- Browser rendering was attempted but blocked by `net::ERR_BLOCKED_BY_ADMINISTRATOR`; live visual acceptance remains pending.
