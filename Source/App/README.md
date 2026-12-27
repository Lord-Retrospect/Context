# Context 0.9.1 — OSINT

## Windows launch
1. Stop any running Context server before upgrading.
2. Extract the complete Context_0.9.1 folder to a new directory.
3. Copy your existing installation's data directory into the new folder. Do not overwrite your existing SQLite database or other user data with package contents.
4. Run START.bat.
5. Keep the terminal open while using Context.
6. Stop the local server with Ctrl+C.

The application continues to use http://127.0.0.1:8787. Keep the same Edge browser profile and origin. The transparent Context logo is generated from the supplied source artwork during the build; its sampled background colour is emitted into `assets/brand-palette.css` and used for the application base background.

## 0.9.1 workspaces
Navigation order: Situation Map, Domain Query, Commodities, Currency, Statistics, Events, News, Data. Workspace numbering has been removed. Events contains earthquake, natural-event and weather-alert reports. Conflict reports, event markers and map layers remain in Situation Map.

## Infrastructure layers and offline imports
- **Ports:** Airports (airports and airfields), Seaports (seaports and major harbours), Land Border Crossings.
- **Energy Infrastructure:** Renewable Energy (Wind, Solar, Hydro, Bioenergy, Geothermal); Non-renewable Energy (Oil, Gas, Coal, Nuclear); Energy Transfer Infrastructure (Gas Pipelines, Refineries, Substations, LNG Terminals, Storage Facilities).
- **Comms Infrastructure:** Data Centers, Telecom Towers, Submarine Cables, Cable Landing Stations, Internet Exchange Points.

Gas pipelines render green when explicitly operational, orange when damaged/inoperable/under construction, and neutral grey when status is unknown. Submarine data cables render as gold lines. Infrastructure point assets cluster; selecting a point, line or polygon opens an information panel with available ownership, operator, resource, feedstock, endpoint, capacity, status and provenance fields. Generic storage tanks without an identified resource are excluded. Marine Energy is no longer an active layer.\n\nInfrastructure layers can be populated in two ways: (1) bounded, viewport-based OpenStreetMap queries through public Overpass providers when a layer is enabled or synchronised; and (2) locally imported public GeoJSON or CSV files. Overpass requests are subdivided and rate-limited; coverage, tagging and provider availability vary, so an empty result is not proof that an asset is absent. CSV imports require latitude/longitude columns or WKT Point/LineString geometry. Source name, licence and optional dataset date are recorded. Repeated regional imports merge into existing layer data using stable source IDs where available; previous imports are preserved. Imports are stored under `data/infrastructure-imports`, excluded from distributable ZIP files and preserved during upgrades.

The import path itself makes no third-party runtime requests; live viewport synchronisation uses public Overpass infrastructure. Existing unrelated Context connectors remain unchanged. Public downloads: [Global Energy Monitor](https://globalenergymonitor.org/download-data), [Geofabrik](https://download.geofabrik.de/) and [OurAirports](https://ourairports.com/data/). Check each dataset's licence and attribution before importing. Pipeline and submarine-cable routes require line geometry; point-only records are not converted into routes.

## Tracking and map language
The active tracked aircraft or orbital object is shown in the map header with a stop-tracking control. Reset View clears the active tracking target. English is the default map-label language; a saved language selection is retained and reapplied after every map-style reload. Label restoration does not depend on changing the language selector.

## Accessibility and responsive layout
Layer-group summaries contain disclosure headings only. Parent checkboxes are separate controls outside `<summary>`. Panel headers use compact horizontal layouts where space permits; responsive layouts may wrap controls on narrow screens.

## Data preservation
Existing SQLite data, browser profile, localStorage, IndexedDB, saved layouts, map preferences, geographic caches, NASA imagery, terrain, bathymetry/depth/elevation and legacy deferred infrastructure records must be preserved. Do not clear site data or reset the database during an upgrade. Imported infrastructure files are local user data and must be copied forward with the installation's `data` directory.

## Validation
See `Docs/Development/CONTEXT_0.9.1_BUILD_REPORT.md` for branch, commit, CI results, package checksum, limitations and user-acceptance status.