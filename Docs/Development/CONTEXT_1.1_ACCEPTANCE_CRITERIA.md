# Context 1.1 — acceptance criteria

This checklist is the testable interpretation of `CONTEXT_1.1_MANDATE.md`. A checked source-code assertion does not replace browser, live-provider, packaged-desktop or user acceptance.

## Baseline and identity
- [x] Source baseline matches the verified Context 1.0 release archive and source commit.
- [x] Existing features, approved assets, theme and architecture are retained.
- [x] Visible title, UI branding, desktop title, version metadata and candidate artefact names identify Context 1.1.
- [x] No changes are made to `main` or a protected release branch.
- [x] Established page order is Situation Map, Domain Query, Commodities, Currency, Statistics, News and Data.
- [x] Global Activity Map occupies at least 80% of the default main-window layout without dead space; map controls remain on the right.
- [x] Existing panels/windows remain draggable and resizable.
- [x] Default map style is Standard, orientation Flat, overlay Terrain Shading and labels use native/local names first.
- [x] Individual markers retain their icon without a circle; clusters use an outlined circle and count without an obscuring fill; no layer colour pickers appear.
- [x] Radius controls contain only paste address, Add Address and one Clear action; no GeoJSON/KML export controls appear.
- [ ] Map popups do not navigate away from Context.

## Infrastructure
- [x] Layer order is Conflict Records, Terrestrial Events, Aerospace, Energy, Communications, Transport.
- [x] Renewable energy includes solar, wind, hydro, bioenergy and geothermal.
- [x] Non-renewable includes oil, gas, coal and nuclear.
- [x] Energy transfer includes pipelines, refineries, substations, LNG terminals and Storage Facilities.
- [x] Storage details show resource type only when source-provided.
- [x] Transport includes airports/airfields, seaports/harbours and land border crossings; no transmission lines appear in Transport.
- [x] Communications includes data centres, IXPs, telecom towers, submarine cables and cable landing stations.
- [x] Submarine cable lines are purple and use actual mapped geometry.
- [x] Operational pipelines are green; inactive/decommissioned/under-construction are orange; unknown is neutral.
- [x] Popups show only source-provided data, source, licence and any available route/status/technical metadata.
- [x] No inferred straight-line routes or unverified facility connections are presented as fact.
- [x] OurAirports records supplement OSM airports and deduplicate against mapped records.
- [x] Provider errors, empty results and partial coverage are distinguishable.

## Terrestrial event composites
- [ ] Different terrestrial event types with overlapping geographic clusters are visually represented together.
- [ ] Composite selection lists all represented types and preserves access to individual records.
- [ ] Zooming in separates composite groups into independently selectable geographic clusters.
- [x] Conflict, manmade-event, aircraft, satellite and infrastructure clusters are never included in natural-event composites.
- [ ] Original record IDs, timestamps, coordinates, source links and metadata remain intact.

## Aircraft
- [x] Aircraft coverage follows the full visible map bounds, not a 250 NM radius around map centre.
- [x] Requests are tiled within provider-supported radii and updated on pan/zoom.
- [x] Cache reuse avoids redundant calls; partial coverage and provider limits are visible.
- [x] Tail search only claims coverage of the live records it actually queried.
- [x] F-5 type designators classify as fighter without requiring an unreliable separate military flag.
- [x] KC-135/K35R/K35E classify as aerial-refuelling tanker and use the closest existing approved icon category.
- [x] Unknown military aircraft remain Unknown.
- [x] Details show available tail, manufacturer, model/type, designator, role, operator, operating country, registration country, source and confidence.
- [x] Flags appear only for explicit operating-country metadata; registration country is not substituted.
- [x] Aircraft pinning, filters, clustering and selection remain functional.

## UI, sync and chart
- [x] Measurable dropdown choices are ordered shortest-to-longest.
- [x] Other menus use a logical hierarchy.
- [x] Currency chart tick labels do not collide with the X-axis title at supported window sizes.
- [x] Sync progress shows payload-size and time estimates plus downloaded/reused/failed counts.
- [x] Persistent cache is reused across syncs; disabled layers are not silently acquired.

## Windows desktop
- [x] Installer produces a dedicated Context 1.1 window with standard Windows controls and no browser chrome.
- [x] Server starts without a terminal window and the UI waits for readiness.
- [x] Multiple desktop launches focus one instance.
- [x] Existing server processes are not terminated; the desktop stops only its own sidecar.
- [x] A stable per-user port and WebView2 profile persist across app restarts and updates.
- [x] Startup failure and unexpected termination are reported and logged without a terminal.
- [x] Closing the window requests authenticated graceful shutdown and leaves no owned server process.
- [x] Installer creates the desktop shortcut; uninstaller removes it.
- [x] WebView2 runtime requirements are handled.
- [ ] Browser profile export/import preserves JSON-compatible settings and cache records; binary payload exclusions are reported.
- [x] Existing browser-launched Context remains available for troubleshooting.

## Validation and release
- [x] Node/static tests pass.
- [x] Python tests pass.
- [x] Chromium/Edge browser tests pass.
- [x] Live provider smoke tests are recorded separately from mocks.
- [x] Tauri/Rust Windows build succeeds.
- [x] NSIS install, app launch, local health, WM_CLOSE, owned-server shutdown and uninstall tests pass.
- [x] Versioned ZIP/executable/installer are valid and retrievable.
- [x] SHA-256 checksums match downloaded artefacts.
- [x] Validation report records exact branch, commit, workflow run and artefact identifiers.
- [ ] User tests the candidate and explicitly accepts it before release approval.
