# Context 0.8.6 — build report

**Build branch:** `context-0.8.6-dev`  
**Baseline source commit:** `3726e2202a66d81622ff4a1222d9ed4bf7c45808`  
**Status:** Implementation in progress; automated validation and user acceptance pending.  
**Icon artwork:** Existing 0.8.5 artwork is provisional. The replacement icon pack has not yet been supplied or integrated.

## Source inspection findings

- The 0.8.5 dashboard layout migration used version `045`, a 9/12 map span, 3/12 map-controls span and a 640px map height. The migration reset saved order and visibility settings whenever the stored layout version differed.
- The radius interface had one address input plus a separate coordinate-export input and GeoJSON/KML controls. It also exposed a Clear Circles action and a separate Clear action for the coordinate field.
- The approved atlas maps five military subtype identities to the same atlas index (2). Separate subtype SVG path definitions already existed, but the atlas registration path did not use them for individual military markers.
- Icon registration had different error handling across atlas, terrestrial and orbital icons. The map renderer logged the fallback warning without consistently exposing asset and failure stage.
- Event and aerospace cluster groups already existed, including a dedicated general military cluster group and distinct satellite subtype groups. Their behaviour and count integrity still require browser verification.
- The six satellite subtype rows and their existing colour palette already match the approved order and colours.
- Infrastructure acquisition is explicitly disabled. Existing deferred-cache preservation is retained; no infrastructure source or layer acquisition is part of this build.

## 0.8.6 implementation changes

- Added 0.8.6 build specification and acceptance register.
- Updated application version identity in the HTML, server, version file, README and Windows launcher.
- Changed the new-install/reset dashboard default to map span 10/12 and controls span 2/12. New default map height is 80% of the viewport. Horizontal resizing remains constrained to a map width of 10–11 columns so the map retains at least 80% of the desktop dashboard width.
- Changed dashboard layout migration to preserve an existing saved order and widget configuration while advancing the layout-version marker. New defaults are applied only when no saved layout exists; Reset Layout applies the new defaults.
- Retained the consolidated Global Activity header and changed its heading to “Global Activity”.
- Removed coordinate-export and GeoJSON/KML controls from the radius interface. There is one address input, one Add Address action and one Clear action. Clear continues to remove radius circles only.
- Added a shared SVG marker registration path with diagnostics for SVG load/decode, invalid dimensions, map-style readiness and MapLibre image registration. Fallback markers remain available.
- Routed military subtype markers through their existing distinct SVG path definitions and unique marker IDs. The military cluster continues to use the general military atlas icon.
- Normalised the military SVG canvas bounds and renamed the displayed event category to “Water Colour anomalies”.
- Added 0.8.6 Python, JavaScript and browser acceptance tests, and a dedicated Edge/Chromium validation workflow.

## Provisional icon register

See `CONTEXT_0.8.6_ICON_REGISTER.md`. Existing artwork is retained without replacement. No stock, generated or substitute images have been introduced.

## Infrastructure roadmap

See `CONTEXT_0.8.6_INFRASTRUCTURE_ROADMAP.md`. It is planning documentation only. Acquisition remains disabled and no infrastructure data has been requested or added.

## Preservation and migration

- No IndexedDB deletion, localStorage clearing, SQLite reset or browser-cache clearing has been introduced.
- Existing dashboard layout data is preserved when present; the migration only advances the version marker.
- Existing geographical and imagery cache mechanisms are not intentionally cleared or replaced.
- The release workflow excludes the local application data directory and database files from the package.
- Migration and browser persistence still require automated and manual acceptance evidence.

## Validation status

| Check | Status |
|---|---|
| JavaScript syntax and focused tests | Pending GitHub Actions |
| Python compilation and regression suite | Pending GitHub Actions |
| Microsoft Edge browser acceptance | Pending GitHub Actions |
| Chromium browser acceptance | Pending GitHub Actions |
| Provider smoke checks | Pending GitHub Actions; results must be separated by provider, live/cached/no-data state |
| Required package files and assets | Pending GitHub Actions |
| ZIP integrity and SHA-256 | Pending GitHub Actions |
| User acceptance | Pending user installation and testing |

Do not treat this report as evidence of a completed or accepted release until the workflow results and packaged artifact are verified.
