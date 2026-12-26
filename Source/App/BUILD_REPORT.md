# Context 0.8.4 — Build report

Status: implementation candidate; automated CI and user acceptance pending.

## Changes
- Corrected MapLibre atlas and generated orbital icon registration to pass explicit dimensions and pixel data.
- Removed the global approved-icon gate that could prevent all marker rendering. Icon preparation now falls back per marker kind.
- Applied the approved detailed capsule treatment to spacecraft only; existing approved non-spacecraft artwork is retained.
- Orbital parent SELECT ALL / DESELECT ALL now updates and persists all orbital subtype switches.
- Native/local is the fresh-profile map label default; saved language selections are not overwritten.
- Added right-click Copy Longitude, Latitude.
- Replaced Add at Centre with an address input for radius-circle placement.
- Added longitude, latitude coordinate input, Clear and a GeoJSON/KML export dropdown/action. The export creates a point feature.
- Added CelesTrak failure diagnostics and tightened stale-cache retention. The existing client Promise.allSettled loader isolates individual specialist catalogue failures.

## External dependency
Address lookup uses Nominatim and requires internet access. Provider availability and usage policy apply.

## Preservation
No cache clearing, IndexedDB deletion, SQLite deletion or preference/pin reset is introduced. Portable package excludes local data.

## Deferred follow-on
Unify individual and cluster iconography with the spacecraft capsule's detailed style. The existing approved icons remain for all other categories in this release.

Automated validation must pass before this candidate is considered ready for user testing.
