# Context 0.8.6 — Build specification

Baseline: Context 0.8.5 development branch head `3726e2202a66d81622ff4a1222d9ed4bf7c45808`; branch: `context-0.8.6-dev`. Existing icons are provisional until the replacement icon pack is supplied. Do not block this build waiting for that upload.

## Scope and invariants

### Global Activity dashboard
- Make Global Activity the dominant dashboard panel, occupying at least 80% of the dashboard viewport at desktop widths. Put one consolidated horizontal header above the map with the drag handle, heading “Global Activity”, and “Interactive Geographic View” control/label.
- Place the map immediately below that header. Preserve drag, resize and reposition interactions.
- Use the new default only for new installations and explicit Reset Layout. Migrate only the known previous layout version; preserve existing user-customised layouts and unrelated saved preferences.
- Ensure responsive behaviour at narrow widths and call map resize after layout changes.

### Radius controls
- Keep exactly one address input (“Paste address”), one “Add address” action, radius selector/display and one “Clear” action.
- Remove coordinate export input, GeoJSON/KML export controls and duplicate clear actions from this interface.
- Support adding multiple address circles. Clear removes radius circles only; preserve unrelated map features and user data.

### Map icon loading diagnostics
- Investigate the existing individual-icon fallback warning at app.js around line 524. Do not suppress it.
- Trace SVG/data-URI parsing, image load/decode, canvas conversion, MapLibre style readiness, image registration, duplicate IDs, asynchronous races, dimensions/bounds and browser differences.
- Preserve fallback markers. Diagnostics must identify category/icon, asset, stage and error; do not loop retries unless a real readiness/recovery event occurs.
- Normalise terrestrial SVG viewBoxes, visual bounds, padding, centre, anchor, stroke weight, apparent size and zoom scaling without distortion. Keep the asset mapping easy to replace when the supplied artwork arrives.

### Military aircraft and clustering
- Five subtype identities: Cargo / Transport, Bomber, Fighter, Drone, Other / Special Mission.
- Give each subtype its own individual marker identity; do not map all subtype IDs to atlas index 2.
- Military subtypes may cluster together as the explicit exception. The military cluster always uses the general military icon, independent of first/most-common member. At unclustered zoom, render the correct subtype icon.
- Preserve accurate member counts, selection and source records.

### Terrestrial event clustering
- Preserve exactly 14 categories: Earthquakes, Floods, Drought, Manmade events, Tsunamis, Volcanoes, Wildfires, Landslides, Water Colour anomalies, Dust and Haze, Severe Storms, Sea and Lake Ice, Temperature Extremes, Snow.
- Cluster only records of the same specific category/type. Keep unrelated event categories, weather alerts and conflict records separate unless they are explicitly the same category.
- Cluster icon reflects its category. Test count integrity, zoom transitions, click/selection and record integrity.

### Aerospace
- Preserve six `SATELLITE_TYPE_ROWS` in this exact order and colours: Navigation (purple), Communications (blue), Military / Defence (red), Other / Unclassified (grey), Science / Technology (gold), Weather / Earth Observation (green).
- Individual and cluster icons must reflect the subtype. Space Stations, Spacecraft and Satellites remain distinct top-level orbital types; stations and spacecraft each need individual and cluster icons.
- Inspect feed ingestion, classification and TLE position updates. Do not claim provider coverage beyond verified source output.

### Infrastructure — acquisition remains disabled
- Keep `MVP_INFRASTRUCTURE_ENABLED` false. Preserve deferred cache records and the exact message: “Deferred infrastructure cache records preserved; acquisition remains disabled.” Do not fetch or add infrastructure data in 0.8.6.
- Approved future taxonomy:
  - Energy: Power stations, Solar farms, Wind farms, Hydroelectric facilities, Electrical substations, Oil/gas pipelines, Refineries, LNG terminals, selected major oil/gas storage terminals.
  - Transport: Seaports, Major harbours, Airports, Airfields, Land border crossings. Assess airport/airfield basemap redundancy. Inland freight/container terminals deferred.
  - Communications: Submarine cables, Cable landing stations, Internet exchange points, Data centres, selected telecom towers. Terrestrial fibre deferred pending source/licensing. BGP/AS are not physical assets.
- Exclude roads, railways, generic bridges, fuel stations, electricity transmission lines and BGP/AS as physical assets. Future order is provisional: Transport → Energy → Communications.
- Before any later layer implementation, document feature count, geometry, vertices, download size, cache, geographic coverage, update cadence, licensing, basemap redundancy and performance. Each layer requires its own checkpoint.

### Preservation
- Preserve IndexedDB, localStorage, SQLite, saved layouts, preferences, geographic caches, NASA imagery, terrain, bathymetry/depth/elevation and deferred infrastructure records.
- Respect provider cache rules, expiry, attribution and versioning. No cache clearing or database reset as a troubleshooting shortcut. Any migration must be non-destructive, documented and tested.
- Exclude local user data/database directories from the release ZIP.

## Validation
- Python tests, JavaScript syntax and focused/static/application tests.
- Edge and Chromium browser acceptance for default layout, header/map occupancy, responsiveness, drag/resize, radius workflow, icons, clustering, satellite/space objects and existing map functionality.
- Separate deterministic application tests from provider connection checks, live records, unavailable/no-data results and cached records.
- Required-file/assets checks, ZIP integrity and SHA-256.
- User acceptance remains pending until the candidate is installed and tested by the user.

## Release handover
Deliver `Context-0.8.6.zip`, SHA-256, branch and commit, detailed change report, provisional icon register/mappings, cluster rules and military exception, test results (Edge and Chromium), provider results, ZIP integrity, known issues, infrastructure roadmap, data-preservation/migration report, and explicit notice that replacement icons have not yet been integrated.
