# Context 0.8.4 — Build specification
Baseline: `context-0.8.4-dev`, based on 0.8.3 commit `f7b9f803f9580c4330bb9b28df229e0e7e4d696e`.

## Approved scope
- Fix MapLibre image registration by supplying explicit dimensions and pixel data. A single marker-icon failure must fall back without blocking unrelated map layers.
- Use the newly approved detailed capsule marker for spacecraft only. Retain the previously approved aircraft, station and satellite category artwork.
- Make orbital parent SELECT ALL / DESELECT ALL update and persist every orbital subtype.
- Preserve Native/local language as the fresh-profile default and preserve explicit saved language selections.
- Add right-click map coordinate copy in longitude, latitude order.
- Replace Radius Circle Creator's Add at Centre action with address-based placement.
- Provide longitude, latitude input, Clear and one GeoJSON/KML export dropdown/action. GeoJSON uses [longitude, latitude]; KML uses longitude,latitude,altitude.
- Log CelesTrak group failures while retaining valid persistent stale catalogue data and isolating specialist group failures.

Forward geocoding uses the public Nominatim service and therefore requires internet access and is subject to provider availability and usage policy. Failed lookups must not create circles.

## Preservation
No IndexedDB deletion, browser storage clearing, SQLite deletion, cache reset, preference reset or pinned-object deletion is part of this release. Portable packages exclude local user data.

## Deferred follow-on
Unify the other individual and cluster iconography with the detailed spacecraft capsule style. Existing non-spacecraft icons remain in place for 0.8.4.
