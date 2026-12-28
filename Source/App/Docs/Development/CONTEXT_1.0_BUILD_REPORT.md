# Context 1.0 — build and validation report

## Baseline
- Input archive: `Context-0.9.1(1).zip`
- Declared baseline version: 0.9.1
- Baseline archive entries: 53
- Baseline archive integrity: passed (`ZipFile.testzip()` returned no corrupt member)
- Baseline archive SHA-256: `b530ef8f6886897bb7acf16ddb50bc3c2a7ba32350bbff2c4903c61e464f9c4f`
- The baseline was extracted and modified internally. No GitHub or GitHub Actions operations were performed.

## Implemented changes
- Updated application, launcher, server health identity and package metadata to version 1.0.
- Retained the approved 120 × 288 px map icon atlas and its 56-cell register; no generated or substitute artwork was introduced.
- Added atlas dimension, register-count and non-empty-cell validation before icon registration.
- The map renderer crops transparent margins from each approved 24 × 24 cell, enlarges the original pixels using nearest-neighbour sampling into a 48 × 48 image, and registers it at pixel ratio 1. This makes the image 48 CSS pixels rather than the 24 CSS pixels produced by pixel ratio 2. The source atlas remains unchanged.
- Normalised terrestrial SVGs and generated orbital marker canvases now use a matching 48 × 48 CSS-pixel base size.
- Increased cluster circle radii to 32 / 36 / 40 / 44 px by point count, so the enlarged category artwork fits inside the outline. Increased cluster count text to 11–15 px across zoom levels.
- Changed terrestrial marker mapping to canonical category identifiers.
- Removed the generic `natural-event` icon fallback. Unmapped terrestrial event categories are omitted from map markers and counted in `window.__contextUnmappedTerrestrialEvents`.
- Canonicalised Severe Storms to `event-severe-storms`, retaining the approved `weather` atlas cell.
- Split hot and cold temperature markers and clusters into separate category icons and GeoJSON cluster sources. The layer control shows both approved temperature icons.
- Mapped unclassified orbital objects and spacecraft to `satellite-unknown`; removed the semantically incorrect spacecraft-as-space-station mapping.
- Retained the approved cluster icon scale stops of 0.96 / 1.06 / 1.16 / 1.26 / 1.36 and individual marker scale stops of 0.72 / 0.88 / 1.08 / 1.32 / 1.55; the corrected 48 CSS-pixel base size now makes those scale factors operate on a genuinely larger displayed image.
- Removed active ports, energy and communications infrastructure controls, import UI, diagnostics and client-side import actions. Infrastructure acquisition is disabled.
- Disabled infrastructure GET and import POST endpoints with HTTP 410 responses.
- Forced legacy infrastructure layer toggles off while preserving existing cache/import files. Startup no longer requests or reloads those imports. No database, localStorage, IndexedDB or cache deletion was added.
- Updated user documentation, data-source register, changelog and acceptance tests.
- Added an icon proof sheet using the exact approved atlas artwork. Cluster illustrations are design mocks, not browser-rendered screenshots.

## Automated validation
- Python acceptance suite: **18 tests passed; 0 failures; 0 errors**.
- JavaScript clustering/classification assertions: passed.
- Terrestrial classification tests: **27 cases passed**, including high-temperature, low-temperature and ambiguous-temperature cases.
- Satellite OMM parsing and SGP4 propagation test: passed using the packaged local `vendor/satellite-js.js`.
- `node --check app.js` and Node test-script syntax checks: passed.
- `python -m py_compile` for server and acceptance tests: passed.
- HTML structural check: 206 IDs; no duplicate IDs.
- Atlas inspection: 120 × 288 px; all 56 registered cells contain visible artwork.

## Server smoke tests
Using the packaged server with the system Python runtime:
- `/api/health`: HTTP 200; returned version `1.0`.
- `GET /api/infrastructure-imports`: HTTP 410, disabled response.
- `GET /api/infrastructure?layer=ports-airports`: HTTP 410, disabled response.
- `POST /api/infrastructure-import`: HTTP 410, disabled response.
- No infrastructure data acquisition was performed.

## Browser and visual validation limitations
- A Chromium/Playwright browser acceptance attempt was blocked by the environment's browser policy: `net::ERR_BLOCKED_BY_ADMINISTRATOR` when navigating to the local loopback server.
- Consequently, live MapLibre rendering, screenshot comparison and actual zoom-level legibility have **not** been verified in this environment.
- The 0.8.5 legibility standard remains the acceptance reference. Larger cluster scaling and visible-bound artwork rendering are implemented, but equivalence to 0.8.5 is not claimed until compared in a permitted browser environment.
- The updated contact sheet shows the approved atlas artwork enlarged to the corrected 48 CSS-pixel base size and illustrative cluster constructions; it is not evidence of runtime rendering.
- Live public-provider availability was not tested. No live-provider success is claimed.

## Packaging and acceptance
- Candidate archive: `Context-1.0-icon-legibility-fix.zip`, containing the `Context_1.0/` root folder.
- Archive entries: 59.
- ZIP integrity: passed; no corrupt member detected.
- Clean extraction: passed.
- Extracted-package server launch: passed using system Python 3; `/api/health` returned HTTP 200 and version `1.0`.
- Extracted-package infrastructure endpoint checks: both GET checks and the import POST check returned HTTP 410 as intended.
- No `data/`, SQLite database, `__pycache__` or `.pyc` files are included in the package.
- Archive SHA-256 is recorded in the adjacent `Context-1.0-icon-legibility-fix.zip.sha256` sidecar.
- Browser visual comparison at zoom 1–3, 4–8, 9–12 and 13–16 remains pending.
- Independent user acceptance testing remains pending.
- This is a validation candidate, not an approved final release.


## Icon legibility correction iteration
- Corrected the atlas image registration from `pixelRatio:2` to `pixelRatio:1` for 48 × 48 output images. The former caused MapLibre to display the 48-pixel image at 24 CSS pixels.
- Increased terrestrial SVG and orbital icon base dimensions to 48 × 48 CSS pixels.
- Increased fallback marker canvas to 48 × 48 CSS pixels.
- Increased cluster circle radii and count-label sizes to fit the larger icons.
- Browser rendering is still pending; the source-level pixel-ratio and size correction is verified, but visual acceptance is not claimed.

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


## Icon artwork replacement — 28 December 2026

### Scope and implementation
- Replaced the defective 120 × 288 low-resolution raster atlas with a new 600 × 1440 atlas containing all 56 registered categories in the existing, authoritative cell order (5 columns × 12 rows; 120 × 120 pixels per cell).
- The replacement artwork uses a unified outlined pictogram system with category accents. Aircraft, military aircraft classes, orbital object classes, terrestrial event types, energy assets, ports and communications assets have distinct pictograms. Individual map markers remain unframed.
- Updated atlas registration to validate 600 × 1440 dimensions and crop 120 × 120 cells. The renderer downsamples the high-resolution artwork into 48 × 48 MapLibre images with smoothing enabled.
- Corrected the layer-control sprite coordinates to match the existing 150 × 360 CSS sprite scale (30-pixel cells), while the compact map legend retains its 90 × 216 scale (18-pixel cells).
- Replaced the incorrect map-legend cell indices with explicit category-to-icon mappings.
- Added matching icon images to group-level Aerospace, Aircraft, Tracked Orbital Objects and Terrestrial Events controls, and assigned distinct icons to military aircraft and satellite subtypes.
- Updated terrestrial aliases so the marker renderer resolves the same atlas assets used by the controls and clusters.
- Updated the master icon catalogue, release manifest and atlas-dimension acceptance test.

### Baseline and preservation
- Input: `Context-1.0-console-resilience-correction(1).zip`.
- Input SHA-256: `7986fd8cc3833265fda445e96d16de335f8e31821552f9b3a5cbdecacd4a5d99`.
- The existing console-resilience changes and application version 1.0 were retained. No GitHub or GitHub Actions operations were performed.

### Validation status
- Source syntax, Python tests, server health, archive integrity, clean extraction and packaged launch are recorded in the candidate build report after execution.
- Browser-rendered MapLibre icon appearance and user acceptance remain pending; a generated atlas preview is not treated as proof of browser rendering.


### Executed validation for icon replacement candidate
- Python acceptance suite: **22 tests passed, 0 failed** after adding a 56-cell non-empty atlas check and category/control mapping assertions.
- JavaScript syntax check: passed.
- Node regression checks for the malformed MapLibre filter and partial CelesTrak failures: passed.
- Existing clustering/classification assertions: passed.
- Terrestrial classification: 27 cases passed across 14 canonical categories.
- Satellite OMM parsing and SGP4 propagation: passed.
- PNG validation: 600 × 1440 RGBA atlas; 56 of 56 registered cells contain non-empty artwork; PNG chunk CRCs are valid.
- Python compilation: passed.
- Local server smoke: `/api/health` returned HTTP 200 and version 1.0; infrastructure GET returned HTTP 410 as designed; application root returned HTTP 200.
- Browser acceptance was attempted but blocked by the execution environment with `net::ERR_BLOCKED_BY_ADMINISTRATOR`; actual MapLibre browser rendering and zoom-level visual acceptance therefore remain unverified.
- Live public-provider checks were not performed.
- The local server smoke created a temporary SQLite database in the extracted working copy; that test data and Python bytecode caches were excluded from the candidate archive.
