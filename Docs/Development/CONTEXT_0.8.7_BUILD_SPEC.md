# Context 0.8.7 — Build specification

**Branch:** `context-0.8.7-dev`  
**Baseline branch:** `context-0.8.6-dev`  
**Baseline commit:** `63fbf1677ae8f1bfadb7146d4c5ec07b3974771a`  
**Main branch:** unchanged; no merge or deployment is authorised.

## Scope

### 1. Infrastructure layers

#### Ports
1. Airports — airports and airfields.
2. Seaports — seaports and major harbours.
3. Land Border Crossings.

#### Energy Infrastructure
**Renewable Energy:** Wind, Solar, Hydro, Bioenergy, Geothermal, Marine Energy.

**Non-renewable Energy:** Oil, Gas, Coal, Nuclear.

**Energy Transfer Infrastructure:** Pipelines, Refineries, Substations, LNG Terminals, Storage Facilities.

Generation facilities must remain distinguishable from extraction facilities. An oil field is not an oil-fired power station; a coal mine is not a coal-fired power station. Storage resource labels may be displayed only when explicitly present in source data. Pipelines and submarine cables are geographic line geometries, not marker-only layers.

#### Comms Infrastructure
1. Data Centers.
2. Telecom Towers.
3. Submarine Cables.
4. Cable Landing Stations.
5. Internet Exchange Points.

### 2. Infrastructure data acquisition
- New infrastructure layers use locally imported public GeoJSON or CSV files.
- The new layer path must not query third-party runtime APIs, use paid subscriptions, or require API keys.
- CSV import accepts coordinate columns or WKT Point/LineString geometry; GeoJSON FeatureCollection/Feature is supported.
- Record source name, licence, optional dataset date, import timestamp, feature count and geometry counts.
- Merge repeat regional imports conservatively rather than replacing existing layer data; reject unreadable existing files and cap the combined layer at 100,000 features/100 MB.
- Reject invalid geometry, invalid coordinates, missing provenance, files above the import size limit and excessive feature counts.
- Store imports under `Source/App/data/infrastructure-imports`; do not include user datasets in the distributable package.
- Existing unrelated app connectors remain unchanged. Legacy infrastructure acquisition remains disabled.
- Public source candidates: GEM tracker downloads, Geofabrik/OSM regional extracts, and OurAirports CSV data. Dataset-specific coverage and licence checks remain mandatory.
- No global dataset is bundled or automatically downloaded by this build. Empty layers remain empty until the user imports a suitable dataset.

### 3. Events workspace
- Navigation order: Situation Map, Domain Query, Commodities, Currency, Statistics, Events, News, Data.
- Remove workspace numbering.
- Move earthquake, natural-event and weather-alert report panels into Events.
- Keep conflict reports, event markers and event layers in Situation Map.
- Events is a reporting workspace, not an earthquake/weather prediction system.

### 4. Tracking
- Show active tracked asset status in the map header.
- Provide a global stop-tracking action, including when the saved target is unavailable.
- Reset View clears active tracking.
- Preserve intended follow behaviour for selected aircraft and orbital objects.
- Avoid unnecessary satellite map redraws while the satellite layer is disabled.

### 5. Map labels
- English is the default for a new installation.
- Retain saved language preferences.
- Apply language after map style readiness/idle and after style changes.
- Switching language and reloading must remain reliable.

### 6. Accessibility
- A `summary` disclosure heading must not contain interactive descendants.
- Parent layer checkboxes must be separate controls outside `summary`.
- Preserve keyboard operation and disclosure behaviour.

### 7. Navigation and layout
- Map icon for Situation Map; monitor for Domain Query; pickaxe for Commodities; money bag for Currency; retain Statistics icon; calendar for Events; megaphone for News; lightbulb for Data.
- Compact panel headers by placing drag handles, titles and controls on one row where practical.
- Standardise spacing, typography and control sizing.
- Avoid overlap on resize and narrow viewports.

### 8. Preservation
- Preserve SQLite, data directory, localStorage, IndexedDB, layouts, map preferences, geographic caches, NASA imagery, terrain, bathymetry/elevation and legacy deferred infrastructure records.
- Do not clear caches or reset databases.
- Imported infrastructure data is local user data; installation instructions must preserve/copy the data directory.
- Exclude local data and databases from release packages.

## Acceptance criteria
- Exact layer taxonomy and order.
- New infrastructure import path is local-only; no third-party infrastructure requests.
- Imported point and line geometries render with correct geometry type.
- Source and licence provenance is required and displayed.
- Events panel relocation and workspace order verified in browser.
- Conflict reports remain in Situation Map.
- Tracking stop/reset state verified.
- English labels apply on initial map load and after style changes.
- No interactive descendants inside summary elements.
- Responsive headers and panels verified.
- Existing regression tests, Edge, Chromium, provider smoke, package integrity and SHA-256 checks pass.
- User acceptance remains separate from automated validation.
