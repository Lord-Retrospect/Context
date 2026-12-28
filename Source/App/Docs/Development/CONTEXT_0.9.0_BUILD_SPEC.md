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


## Supplemental brand and style-lifecycle requirements
11. Derive a transparent outline PNG from the supplied `context-logo-new.webp`, removing the black field while preserving the original artwork and anti-aliased outline.
12. Crop transparent margins so the visible mark uses the available display area; restore the sidebar and header logo to approximately the previous visual scale.
13. Derive the brand-black colour from the source logo's corner background and generate a shared CSS palette so the application base background and logo source use the same colour.
14. Preserve the user's selected map-label language across style changes; English remains the first-launch default. Reapply label expressions after every style load without waiting indefinitely for all remote tiles to become idle.
15. Add automated regression coverage for logo transparency, generated palette, displayed logo dimensions and label persistence across a map-style transition.
