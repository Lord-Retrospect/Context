# Context 1.1 — acceptance criteria

This checklist is the testable interpretation of `CONTEXT_1.1_MANDATE.md`. A checked source-code assertion does not replace browser, live-provider, packaged-desktop or user acceptance.

## Baseline and identity
- [ ] Source baseline matches the verified Context 1.0 release archive and source commit.
- [ ] Existing features, approved assets, theme and architecture are retained.
- [ ] Visible title, UI branding, desktop title, version metadata and candidate artefact names identify Context 1.1.
- [ ] No changes are made to `main` or a protected release branch.
- [ ] Established page order is Situation Map, Domain Query, Commodities, Currency, Statistics, News and Data.
- [ ] Global Activity Map occupies at least 80% of the default main-window layout without dead space; map controls remain on the right.
- [ ] Existing panels/windows remain draggable and resizable.
- [ ] Default map style is Standard, orientation Flat, overlay Terrain Shading and labels use native/local names first.
- [ ] Individual markers retain their icon without a circle; clusters use an outlined circle and count without an obscuring fill; no layer colour pickers appear.
- [ ] Radius controls contain only paste address, Add Address and one Clear action; no GeoJSON/KML export controls appear.
- [ ] Map popups do not navigate away from Context.

## Infrastructure
- [ ] Layer order is Conflict Records, Terrestrial Events, Aerospace, Energy, Communications, Transport.
- [ ] Renewable energy includes solar, wind, hydro, bioenergy and geothermal.
- [ ] Non-renewable includes oil, gas, coal and nuclear.
- [ ] Energy transfer includes pipelines, refineries, substations, LNG terminals and Storage Facilities.
- [ ] Storage details show resource type only when source-provided.
- [ ] Transport includes airports/airfields, seaports/harbours and land border crossings; no transmission lines appear in Transport.
- [ ] Communications includes data centres, IXPs, telecom towers, submarine cables and cable landing stations.
- [ ] Submarine cable lines are purple and use actual mapped geometry.
- [ ] Operational pipelines are green; inactive/decommissioned/under-construction are orange; unknown is neutral.
- [ ] Popups show only source-provided data, source, licence and any available route/status/technical metadata.
- [ ] No inferred straight-line routes or unverified facility connections are presented as fact.
- [ ] OurAirports records supplement OSM airports and deduplicate against mapped records.
- [ ] Provider errors, empty results and partial coverage are distinguishable.

## Terrestrial event composites
- [ ] Different terrestrial event types with overlapping geographic clusters are visually represented together.
- [ ] Composite selection lists all represented types and preserves access to individual records.
- [ ] Zooming in separates composite groups into independently selectable geographic clusters.
- [ ] Conflict, manmade-event, aircraft, satellite and infrastructure clusters are never included in natural-event composites.
- [ ] Original record IDs, timestamps, coordinates, source links and metadata remain intact.

## Aircraft
- [ ] Aircraft coverage follows the full visible map bounds, not a 250 NM radius around map centre.
- [ ] Requests are tiled within provider-supported radii and updated on pan/zoom.
- [ ] Cache reuse avoids redundant calls; partial coverage and provider limits are visible.
- [ ] Tail search only claims coverage of the live records it actually queried.
- [ ] F-5 type designators classify as fighter without requiring an unreliable separate military flag.
- [ ] KC-135/K35R/K35E classify as aerial-refuelling tanker and use the closest existing approved icon category.
- [ ] Unknown military aircraft remain Unknown.
- [ ] Details show available tail, manufacturer, model/type, designator, role, operator, operating country, registration country, source and confidence.
- [ ] Flags appear only for explicit operating-country metadata; registration country is not substituted.
- [ ] Aircraft pinning, filters, clustering and selection remain functional.

## UI, sync and chart
- [ ] Measurable dropdown choices are ordered shortest-to-longest.
- [ ] Other menus use a logical hierarchy.
- [ ] Currency chart tick labels do not collide with the X-axis title at supported window sizes.
- [ ] Sync progress shows payload-size and time estimates plus downloaded/reused/failed counts.
- [ ] Persistent cache is reused across syncs; disabled layers are not silently acquired.

## Windows desktop
- [ ] Installer produces a dedicated Context 1.1 window with standard Windows controls and no browser chrome.
- [ ] Server starts without a terminal window and the UI waits for readiness.
- [ ] Multiple desktop launches focus one instance.
- [ ] Existing server processes are not terminated; the desktop stops only its own sidecar.
- [ ] A stable per-user port and WebView2 profile persist across app restarts and updates.
- [ ] Startup failure and unexpected termination are reported and logged without a terminal.
- [ ] Closing the window requests authenticated graceful shutdown and leaves no owned server process.
- [ ] Installer creates the desktop shortcut; uninstaller removes it.
- [ ] WebView2 runtime requirements are handled.
- [ ] Browser profile export/import preserves JSON-compatible settings and cache records; binary payload exclusions are reported.
- [ ] Existing browser-launched Context remains available for troubleshooting.

## Validation and release
- [ ] Node/static tests pass.
- [ ] Python tests pass.
- [ ] Chromium/Edge browser tests pass.
- [ ] Live provider smoke tests are recorded separately from mocks.
- [ ] Tauri/Rust Windows build succeeds.
- [ ] NSIS install, app launch, local health, WM_CLOSE, owned-server shutdown and uninstall tests pass.
- [ ] Versioned ZIP/executable/installer are valid and retrievable.
- [ ] SHA-256 checksums match downloaded artefacts.
- [ ] Validation report records exact branch, commit, workflow run and artefact identifiers.
- [ ] User tests the candidate and explicitly accepts it before release approval.
