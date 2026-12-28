# Context 1.0 — Local OSINT application

## Windows launch
1. Stop any running Context server before upgrading.
2. Extract the complete `Context_1.0` folder to a new directory.
3. Copy your existing installation's `data` directory into the new folder. Do not overwrite your existing SQLite database or other user data with package contents.
4. Run `START.bat`.
5. Keep the terminal open while using Context.
6. Stop the local server with Ctrl+C.

The application uses `http://127.0.0.1:8787`. Keep the same Edge browser profile and origin. Preserve browser storage, localStorage, IndexedDB, map preferences and saved layouts.

## Active map layers
1. Conflict Records
2. Terrestrial Events
3. Aerospace

Terrestrial Events contains category-specific event layers. Aerospace contains aircraft and tracked orbital objects, with aircraft and orbital subtypes available in the layer controls.

## Map icon rules
- Individual markers use the approved atlas icon without a surrounding circle.
- Single-category clusters use the matching approved icon inside an unfilled circular outline in the icon colour, with the live count displayed inside the circle.
- Mixed-category clusters are not represented by a single-category icon.
- Hot and cold temperature extremes use separate icons and separate cluster sources.
- Unmapped terrestrial event categories are omitted from the map marker layer and recorded in diagnostics rather than assigned a generic event icon.
- The icon atlas holds the 56 user-approved flat icons (transparent background) at 640 × 1536 pixels, 5 columns × 12 rows, 128 px per cell. The same atlas supplies map markers, cluster icons, the legend and layer controls.
- Cluster rings use the icon colour and have a transparent centre; the icon sits above the live count.
- Aircraft icons rotate with heading; the unknown-aircraft UFO, satellites and spacecraft stay upright.

## Deferred infrastructure
Energy, communications and transport infrastructure acquisition, map layers, import controls and active workflows are excluded from 1.0. Existing infrastructure cache records and imported dataset files are preserved; the application does not delete them or automatically acquire new infrastructure data. Infrastructure API endpoints return HTTP 410 while these workflows are inactive.

## Data preservation
Existing SQLite data, browser profile, localStorage, IndexedDB, saved layouts, map preferences, geographic caches, NASA imagery, terrain, bathymetry/depth/elevation and legacy deferred infrastructure records must be preserved. Do not clear site data or reset the database during an upgrade. Existing imported infrastructure files remain on disk.

## Version identity
The application title, sidebar, footer, server health endpoint and package metadata identify this build as version 1.0.
