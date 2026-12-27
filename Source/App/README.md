# Context 0.8.8 — OSINT

## Windows launch
1. Stop any running Context server before upgrading.
2. Extract the complete Context_0.8.8 folder to a new directory.
3. Copy your existing installation's data directory into the new folder. Do not overwrite your existing SQLite database or other user data with package contents.
4. Run START.bat.
5. Keep the terminal open while using Context.
6. Stop the local server with Ctrl+C.

The application continues to use http://127.0.0.1:8787. Keep the same Edge browser profile and origin.

## 0.8.8 workspaces
Navigation order: Situation Map, Domain Query, Commodities, Currency, Statistics, Events, News, Data. Workspace numbering has been removed. Events contains earthquake, natural-event and weather-alert reports. Conflict reports, event markers and map layers remain in Situation Map.

## Infrastructure layers and offline imports
- **Ports:** Airports (airports and airfields), Seaports (seaports and major harbours), Land Border Crossings.
- **Energy Infrastructure:** Renewable Energy (Wind, Solar, Hydro, Bioenergy, Geothermal, Marine Energy); Non-renewable Energy (Oil, Gas, Coal, Nuclear); Energy Transfer Infrastructure (Pipelines, Refineries, Substations, LNG Terminals, Storage Facilities).
- **Comms Infrastructure:** Data Centers, Telecom Towers, Submarine Cables, Cable Landing Stations, Internet Exchange Points.

New infrastructure layers use locally imported public GeoJSON or CSV files. CSV imports require latitude/longitude columns or WKT Point/LineString geometry. Source name, licence and optional dataset date are recorded. Repeated regional imports merge into existing layer data using stable source IDs where available; previous imports are preserved. Imports are stored under `data/infrastructure-imports`, excluded from distributable ZIP files and preserved during upgrades.

The new infrastructure import path makes no third-party runtime infrastructure API requests. Existing unrelated Context connectors remain unchanged. Public downloads: [Global Energy Monitor](https://globalenergymonitor.org/download-data), [Geofabrik](https://download.geofabrik.de/) and [OurAirports](https://ourairports.com/data/). Check each dataset's licence and attribution before importing. Pipeline and submarine-cable routes require line geometry; point-only records are not converted into routes.

## Tracking and map language
The active tracked aircraft or orbital object is shown in the map header with a stop-tracking control. Reset View clears the active tracking target. English is the default map-label language; a saved language selection is retained.

## Accessibility and responsive layout
Layer-group summaries contain disclosure headings only. Parent checkboxes are separate controls outside `<summary>`. Panel headers use compact horizontal layouts where space permits; responsive layouts may wrap controls on narrow screens.

## Data preservation
Existing SQLite data, browser profile, localStorage, IndexedDB, saved layouts, map preferences, geographic caches, NASA imagery, terrain, bathymetry/depth/elevation and legacy deferred infrastructure records must be preserved. Do not clear site data or reset the database during an upgrade. Imported infrastructure files are local user data and must be copied forward with the installation's `data` directory.

## Validation
See `Docs/Development/CONTEXT_0.8.8_BUILD_REPORT.md` for branch, commit, CI results, package checksum, limitations and user-acceptance status.