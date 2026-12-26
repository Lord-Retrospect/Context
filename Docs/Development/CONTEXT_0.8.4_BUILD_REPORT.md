# Context 0.8.4 — Build report

Status: automated validation passed; user runtime acceptance pending.

## Delivered
- Fixed MapLibre custom icon registration to provide explicit dimensions and pixel data.
- Removed the global approved-icon gate that could block all markers; individual icon failures now fall back without stopping unrelated marker rendering.
- Applied the approved detailed capsule treatment to spacecraft only. Existing approved non-spacecraft icons remain unchanged.
- Orbital parent SELECT ALL / DESELECT ALL now updates and persists all orbital subtype switches.
- Native/local is the fresh-profile map-label default; explicit saved language choices are retained.
- Added right-click Copy Longitude, Latitude.
- Replaced Add at Centre with address-based radius placement.
- Added longitude, latitude input, Clear and a GeoJSON/KML export dropdown/action. The export creates a point feature with correct coordinate ordering.
- Added CelesTrak failure diagnostics and strengthened stale-cache retention. The existing Promise.allSettled loader isolates specialist-group failures.

## Spacecraft icon implementation note
The approved concept artwork was not available as a source asset in the repository. The production marker is therefore a Canvas vector redraw of the approved capsule design and visual treatment, not a pixel-identical embedding of the generated proposal. The other established icon assets are unchanged. Iconography unification remains deferred.

## External dependency
Address lookup uses Nominatim and requires internet access. Provider availability and usage policy apply.

## Preservation
No cache clearing, IndexedDB deletion, SQLite deletion or preference/pin reset is introduced. The portable package excludes local data.

## Automated validation — passed
- Microsoft Edge browser acceptance: passed.
- Chromium map display and cache acceptance: passed.
- JavaScript syntax and Python compilation: passed.
- Python regression suite: 94 tests passed.
- Focused 0.8.4 correction checks: 9 tests passed.
- Satellite OMM parsing and SGP4 propagation: passed.
- Candidate archive integrity and required-file checks: passed.

## Deferred follow-on
Unify individual and cluster iconography with the detailed spacecraft capsule style. Existing approved icons remain in use for all other categories in 0.8.4.
