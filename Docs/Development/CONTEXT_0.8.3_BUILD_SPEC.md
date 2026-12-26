# Context 0.8.3 — Build specification

Base: accepted Context 0.8.2 commit `c61c0d8d9c0eba6a8302365dc624d1365192ab3f`.

Development branch: `context-0.8.3-dev`.

## Scope
1. Correct the aircraft class label to Private.
2. Move selected-asset detail and actions from a hidden readout into a visible map inspector.
3. Expose pin, unpin, tracking and clear-pin actions for aircraft and orbital objects.
4. Separate station complexes/modules, transport spacecraft and functional satellite categories.
5. Retrieve targeted CelesTrak GP/OMM specialist groups, merge by NORAD ID and retain the most specific group classification.
6. Keep the approved station and satellite icons. Apply subordinate category accents to the common satellite silhouette and use a capsule-form spacecraft marker.
7. Add independent orbital category filters and category-specific cluster sources.
8. Add a selected-object inspector with source-aware descriptions and links.
9. Change fresh-install defaults to Standard, Flat, Terrain shading and Native/local labels while preserving saved preferences.
10. Add regression checks and build a portable validation candidate without local user data.

## Data sources
- CelesTrak current GP/OMM group catalogue: https://celestrak.org/NORAD/elements/
- CelesTrak GP data format documentation: https://celestrak.org/NORAD/documentation/gp-data-formats.php
- NASA Ames DUPLEX in-space test: https://www.nasa.gov/centers-and-facilities/ames/nasas-two-in-one-satellite-propulsion-demo-begins-in-space-test/
- CU Aerospace DUPLEX mission information: https://www.cuaerospace.com/news/press-release-awards-events/details/cu-aerospace-duplex-satellite-headed-to-the-iss-on-spacex-ng-23-mission

## Preservation constraints
- Do not delete, recreate or migrate the existing IndexedDB cache database.
- Do not clear localStorage, browser caches, pins, map preferences or user data.
- Keep local SQLite data outside the portable release archive.
- Keep the existing browser origin and app local-first architecture.
- Do not change main; prepare the validation candidate from the dedicated development branch only.

## Known limits
- CelesTrak GP data is not an all-history registry and does not provide a guaranteed live docking manifest.
- Functional category inference must remain conservative. Unknown or ambiguous records stay unclassified.
- Public catalogue membership is not proof of active status or operational capability.
