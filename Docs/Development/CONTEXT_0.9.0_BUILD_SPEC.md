# Context 0.9.0 — build specification

## Scope
Correct only the Situation Map layer-control presentation, map icon legibility and the infrastructure rendering failure diagnosed from the user's 0.8.9 browser console.

## Requirements
1. Use MapLibre-valid geometry filters for Point/MultiPoint, LineString/MultiLineString and Polygon/MultiPolygon.
2. Register infrastructure point, line and fill layers without validation errors.
3. Preserve line geometry for pipelines and submarine cables.
4. Render approved catalogue icons beside every Ports, Energy and Comms leaf-layer checkbox.
5. Restore a single-column, left-aligned hierarchy with a wide popover, readable labels, no horizontal overflow and vertical scrolling only where required.
6. Render layer icons at a legible 30 CSS px in controls; align sprite offsets to the atlas cell size.
7. Increase individual and cluster map icon sizes progressively with zoom.
8. Preserve cache, imports, browser profile, localStorage, IndexedDB, SQLite and user records.
9. Keep bounded viewport Overpass sync and local imports; do not introduce paid APIs.
10. Do not change Events or Conflict Monitoring, which the user reported as acceptable.

## Out of scope
Satellite API 502s, basemap provider timeouts, Nominatim availability and browser-extension message-channel errors are separate issues and are not included in this corrective scope.

## Validation
Edge and Chromium browser acceptance; Python regression; JavaScript syntax; MapLibre layer-registration fixture; package integrity; extracted-package launch and health endpoint; optional live-provider smoke checks. User acceptance remains pending.
