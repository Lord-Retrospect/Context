# Context 1.1 — recovered implementation mandate

**Status:** Development requirements recovered from the preceding Context development thread and consolidated for this branch. This document is the working requirements record; it is not a release approval.

## 1. Baseline, preservation and operating constraints

- Use the published Context 1.0 release archive as the baseline. Preserve the existing application architecture, features, map behaviour, approved artwork, styling, configuration and data.
- Work on `context-1.1-dev`; do not modify or merge into `main`.
- Make focused, reviewable changes. No rewrite, unrelated redesign, destructive data reset or silent product-scope expansion.
- Keep Context local-first and free to use. Do not introduce paid APIs, subscriptions, mandatory registration, API keys or paid licences. Verify actual dataset terms rather than assuming that a public endpoint is commercially reusable.
- Preserve the black/gold/green design and use only the approved Context logo and map icon assets. Do not regenerate or approximate approved artwork.
- Preserve the established application page order: Situation Map, Domain Query, Commodities, Currency, Statistics, News and Data.
- Preserve the Global Activity Map as the primary workspace, occupying at least 80% of the main window by default without dead space; keep map controls on the right.
- Preserve draggable/resizable application panels and windows.
- Preserve default map settings: Standard style, Flat orientation, Terrain Shading overlay and native/local place names first.
- Preserve the approved marker convention: individual assets use their individual icon without a circle; clusters use an outlined circle with a count and no filled colour obscuring the icon. Do not reintroduce layer colour pickers.
- Preserve the radius tool's compact controls: paste address, Add Address and one Clear action only; do not reintroduce GeoJSON/KML export controls.
- Map popups must not navigate the user away from Context; source references remain available through the in-app Data/source catalogue.
- Keep the exact visible product identity **Context 1.1** in the application, desktop window, metadata, documentation and candidate artefacts.

## 2. Infrastructure layers

Add and maintain the requested layer order and hierarchy:

1. Conflict Records.
2. Terrestrial Events.
3. Aerospace.
4. Energy Infrastructure.
5. Communications Infrastructure.
6. Transport Infrastructure.

### Energy

- Renewable: solar, wind, hydro, bioenergy and geothermal.
- Non-renewable: oil, natural gas, coal and nuclear.
- Transfer/support: pipelines, refineries, substations, LNG terminals and energy storage facilities.
- The storage label must read **Storage Facilities** and its details should identify the stored resource only when the source explicitly provides it.
- Pipeline status styling: operational = green; decommissioned, temporarily inactive or under construction = orange; unknown = neutral.
- Do not place transmission lines in the Transport group.

### Communications

- Data centres.
- Internet exchange points.
- Telecom towers/mobile infrastructure.
- Submarine fibre-optic cables.
- Cable landing stations.

Do not substitute logical BGP/autonomous-system relationships for physical infrastructure. Use actual route geometry where mapped. Do not draw inferred straight-line cables or pipelines.

### Transport

- Airports, including airfields.
- Seaports, including major harbours.
- Land border crossings.

### Infrastructure details and provenance

- Use only verified source fields. Do not invent owner, operator, consortium, route, endpoints, countries, length, capacity, diameter, pressure, direction, status, dates, repair/outage information or facility connections.
- Cable details should show public name/type, ownership, operator, consortium, construction company, actual mapped route/endpoints, landing stations/countries, length, design/capacity, fibre pairs, technology, commissioning/status and public repair/outage/service information when available.
- Pipeline details should show public name, owner/operator/consortium, actual route/endpoints, connected facilities/countries, length, resource, capacity, diameter, pressure, direction, status/dates and linked production/refinery/storage/terminal facilities when source-provided.
- Clearly distinguish source-provided connections from inferred ones. The current implementation does not infer facility connections.
- Ports, data centres, power stations and other point assets should show only verified metadata.
- Prioritise seaports, gas pipelines and submarine cables.
- Preserve layer toggles, filters, pins, caches, map controls and existing features.

## 3. Aircraft and tracked orbital objects

### UI hierarchy

- Expandable/collapsible Aircraft group with a Military subgroup.
- Expandable/collapsible Tracked Orbital Objects group with a Satellites subgroup.
- Preserve aircraft/satellite pinning, filters and clustering.

### Aircraft coverage

- Remove the app-imposed 250 nautical-mile map-wide cap. Load aircraft across the full visible map bounds, subdividing into provider-supported requests where necessary.
- Recalculate coverage on pan/zoom, reuse cached geography and request missing areas without redundant calls.
- Distinguish loaded, loading, empty, partial-coverage and provider-failure states.
- Do not claim global coverage where the receiver network or request budget does not support it. Provider limits and partial coverage must be visible.

### Aircraft identity, role and icons

- Re-audit tail number, aircraft type/designator, manufacturer/model, role and operator metadata.
- Correct known misclassification: a verified F-5 fighter must use the existing fighter icon; a Stratotanker must be identified as an aerial-refuelling tanker and mapped to the closest existing approved icon category where no dedicated refuelling icon exists.
- Do not classify unknown military aircraft as Special Mission by default. Unknown remains Unknown.
- Use existing approved icons only; no new artwork.
- A tail-number search must use a verified public source. If no qualifying global registration database is available, state the limitation rather than inventing a lookup. A search limited to currently loaded/live receiver records must be labelled as such.

### Aircraft information and country flags

- Selecting an aircraft should show registration/tail number, manufacturer, model/type, ICAO designator, role, operator, operating country, registration country, military/civil classification, source and confidence/provenance.
- Display a small flag only when operating-country metadata is explicitly supported. Do not infer operating country from a tail number, callsign or aircraft type.
- Distinguish operating country from registration country and registration jurisdiction. Unknown country means no flag.
- Preserve per-aircraft country/metadata when clustered; do not create oversized flag arrays or obscure the marker.
- Confidence labels should distinguish source-provided, public-reference-confirmed, multiple consistent public sources, incomplete/conflicting and unidentified data.

## 4. Terrestrial event composite clusters

- Where different terrestrial event categories have independently overlapping geographic clusters, visually present them as a composite with all represented event-type icons.
- Selecting a composite must show the represented event types and allow inspection of individual underlying records.
- As the user zooms in, the composite must separate into independently selectable geographic clusters and eventually individual records.
- Do not combine conflict records, manmade-event records, aircraft, satellites or infrastructure with terrestrial natural-event composites.
- Preserve source identifiers, original timestamps, coordinates, metadata, provenance and individual records. Do not duplicate or incorrectly deduplicate events.
- Use approved icons only. Keep counts legible and composite markers appropriately sized.
- Cluster based on geographic/screen proximity, zoom and marker dimensions—not merely common country or region.

## 5. UI and chart corrections

- Order measurable dropdowns shortest-to-longest. Where values are not measurable, use a logical hierarchy.
- Apply ordering consistently to menus, layer groups and subgroups.
- Correct currency chart X-axis overlap with tick labels and the axis title by increasing spacing/bottom margin and preserving chart data, scaling and interactions.
- Data synchronisation must report estimated time and payload size, distinguish downloads/reuse/failures and retain cache data across updates. Disabled infrastructure must not be silently reacquired.

## 6. Windows desktop application

Convert the current terminal-launched browser arrangement into a standalone Windows desktop application without changing the existing UI:

1. Dedicated native application window with standard minimise, maximise, resize and close; no browser tabs, address bar or navigation chrome.
2. Start the existing local server silently in the background and wait for readiness. No terminal window.
3. On close, gracefully stop only the server process started by this desktop instance. Never terminate an unrelated or pre-existing server.
4. Prevent multiple desktop instances. Handle occupied ports, startup failures and unexpected server termination. Do not leave orphan server processes.
5. Provide diagnostics without requiring a terminal.
6. Inspect the existing architecture before choosing the wrapper. Tauri with Windows WebView2 is preferred if compatible; do not rewrite the application.
7. Preserve local-first operation, existing UI, data acquisition and cache behaviour. Keep browser launch available for development/troubleshooting.
8. Package a Windows executable, desktop shortcut, installer and uninstaller. Account for WebView2 runtime requirements.
9. Test installation and operation outside the development environment.

## 7. Validation and artefacts

- Run syntax, lint/static checks, unit, integration, functional and regression tests.
- Test in Edge/Chromium and the packaged Windows desktop application.
- Exercise map layers, clustering, pins, filters, aircraft viewport coverage, aircraft metadata/flags, event composites, chart layout and data-sync reporting.
- Run live provider smoke tests where access permits. A mock does not prove live provider availability.
- Check permissions, local data paths, server lifecycle, startup failures, occupied ports, process cleanup and WebView2 persistence.
- Verify required files, archive integrity, extraction, launch and health endpoints.
- Preserve source snapshot, branch/commit, versioned ZIP/executable/installer, SHA-256 and validation evidence in GitHub Actions artefacts.
- Update README, changelog, source assessment, correction register, acceptance criteria, current status and handover.
- Distinguish automated, browser, live-provider, desktop lifecycle and user-acceptance results.
- User acceptance remains pending until the user downloads and tests the candidate.

## 8. Release control

- Context 1.1 remains a development/validation candidate until the user approves it.
- Do not merge into `main`, publish a GitHub Release, deploy, or designate a final release without explicit approval.
- Do not claim any build, test, source availability, licence status or artefact is verified unless the relevant workflow or evidence confirms it.
