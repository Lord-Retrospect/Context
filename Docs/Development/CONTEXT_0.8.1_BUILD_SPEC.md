# Context 0.8.1 — Approved corrective build specification

## Objective
Apply the next focused Situation Map correction release on top of 0.8.0. Preserve all existing 0.8.0 functionality and user data.

## Approved changes

### NASA GIBS satellite imagery
1. Use NASA WMTS DescribeDomains to retrieve the available time periods for VIIRS Corrected Reflectance.
2. Select and test dates advertised by NASA rather than guessing the previous seven calendar days.
3. Probe a tile corresponding to the current map centre.
4. If a requested VIIRS tile returns HTTP 404, attempt the matching Blue Marble tile at a supported zoom.
5. Return fallback imagery to MapLibre and retain bounded diagnostic records identifying the original and fallback tile URLs.
6. Preserve NASA attribution, existing cache data and provider cache rules.
7. Distinguish date-domain gaps, individual tile gaps, and general provider/network errors.

### Approved icon indicators
Use the exact existing `Source/App/assets/context-map-icons.png` artwork:
- Commercial, private/general, military and unknown aircraft classes.
- Satellites and space stations.
- Earthquakes, natural events, conflict records and global weather events.

Place each icon beside its matching label in the expanded Map Configuration controls. Do not redraw, recolour or substitute the approved artwork.

### Responsiveness
- Coalesce multiple render requests within a browser animation frame.
- Resolve marker artwork once per distinct icon category per render.
- Avoid serialising unchanged pinned-object snapshots to localStorage.
- Remove the separate animated pitch transition when switching flat/globe projection.
- Preserve camera position, feature selection, pins, cluster data, filters and cache state.

## Preservation
Do not remove or replace any accepted 0.8.0 functionality. Preserve existing browser origin, IndexedDB and localStorage, SQLite data, geographic and raster caches, all map layers and approved artwork. Keep deferred infrastructure acquisition disabled. Do not clear caches, run a full-world sync, merge to main or create the 1.0 MVP branch.

## Validation
- Static source checks and Python regression suite.
- JavaScript syntax validation.
- Microsoft Edge and Chromium browser acceptance.
- Live NASA DescribeDomains and representative tile checks where provider connectivity permits.
- User visual verification of icons, satellite coverage, map responsiveness and preservation of existing functions.

Automated checks are not equivalent to user acceptance. The 0.8.1 candidate must be tested by the user before the later full application acceptance audit.
