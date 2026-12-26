# Context 0.8.6 — OSINT

## Windows launch
1. Stop any running Context server before upgrading.
2. Extract the complete Context_0.8.6 folder to a new directory.
3. Copy your existing installation's data directory into the new folder. Do not overwrite your existing SQLite database or other user data with package contents.
4. Run START.bat.
5. Keep the terminal open while using Context.
6. Stop the local server with Ctrl+C.

The application continues to use http://127.0.0.1:8787. Keep the same Edge browser profile and origin.

## Historical 0.6.0 cache migration

The 0.8.6 candidate preserves existing IndexedDB infrastructure vector records, geographic tiles, raster imagery, map styles and local synchronisation history. Infrastructure display and acquisition are deferred in the core MVP, but cached records are retained for future activation. No IndexedDB records are deleted during the 0.8.6 startup path.

It does not clear the browser cache, reset IndexedDB, delete map tiles, remove NASA GIBS satellite imagery, terrain tiles, GEBCO bathymetry/elevation, or delete core event, aircraft or satellite data. It does not clear localStorage as a whole, the SQLite database, the data directory, or saved widget/layout preferences.

Do not manually clear site data and do not run a full-world synchronisation during this upgrade. If the selective migration reports an error, retain the existing browser profile and contact the build maintainer with the browser console and local server log.

## 0.8.6 map controls

The Situation Map layer menu is organised as:

1. **Conflict Records** — standalone selectable layer.
2. **Terrestrial Events** — parent checkbox with 14 event-type layers: Snow, Floods, Drought, Manmade events, Tsunamis, Volcanoes, Wildfires, Landslides, Earthquakes, Water Colour anomalies, Dust and Haze, Severe Storms, Sea and Lake Ice, and Temperature Extremes.
3. **Aerospace** — Aircraft and Tracked Orbital Objects, with their respective nested classifications.

Parent checkboxes select or deselect their descendants. Partial selection is shown with an indeterminate checkbox. The old separate Select All / Deselect All buttons are not used.

Weather alerts are grouped by event type. The information panel identifies the issuing source. Icebergs are grouped under Sea and Lake Ice. The menu uses the existing approved icons where available and vector icons for the additional event categories.

Aircraft classes include Commercial, Private, Military and Unknown. Military exposes Cargo / Transport, Bomber, Fighter, Drone and Other / Special Mission. Tracked Orbital Objects exposes Space Stations, Spacecraft and Satellites. Satellite subcategories are ordered: Navigation, Communications, Military / Defence, Other / Unclassified, Science / Technology, Weather / Earth Observation.

## 0.6 core MVP scope

The core MVP retains the Situation Map, map visibility controls, Space Station Finder, Point Weather, currency, commodities, statistics and other previously accepted application views. Infrastructure controls remain outside the core MVP interface; infrastructure acquisition remains disabled. Existing infrastructure implementation and cached records are retained for later incremental reintroduction after core MVP acceptance.

## Validation status

This is a 0.8.6 validation candidate. Edge, Chromium, 114 Python regression tests, focused JavaScript checks, provider smoke checks and ZIP integrity validation passed. See the included `Docs/Development/CONTEXT_0.8.6_BUILD_REPORT.md` and acceptance register for exact results, provider qualifications and remaining user acceptance.

## Radius-circle controls

The radius-circle controls contain one address-search input labelled `Paste address`. Multiple address circles can be added. One Clear action removes radius circles only. Coordinate and GeoJSON/KML export controls are not part of this interface.

## Data and cache preservation

- Preserve the existing data directory and SQLite database.
- Preserve the browser origin and Edge profile.
- Preserve unrelated geographic and raster caches.
- Do not run a full geographic synchronisation merely to install the update.

Application version: 0.8.6. The browser tab title and sidebar version label both display 0.8.6.
