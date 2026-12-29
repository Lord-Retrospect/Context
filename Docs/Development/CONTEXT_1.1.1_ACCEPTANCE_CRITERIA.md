# Context 1.1.1 — acceptance criteria

The criteria below are not passed merely because code or tests exist. Each requires the stated browser, provider or Windows evidence.

## Branding and compact layout
- [ ] Approved Context logo appears on the intended splash screen; existing logo assets are reused without redraw.
- [ ] Data Synchronization and LOCAL DATA CACHE share one compact header row.
- [ ] Core-enabled-layer sync status is right-aligned on that row; remaining content stays left-aligned.
- [ ] Global Activity Map heading, projection label and requested controls fit one line at normal desktop width.
- [ ] Map Configuration / Map Controls share one line.
- [ ] Asset Discovery / Non-Terrestrial Asset Finder / Open Finder share one line.
- [ ] Weather Search uses one title row and a compact location/coordinate input row.
- [ ] Responsive layout retains all controls and keyboard accessibility without clipping.

## Currency chart
- [ ] X-axis title remains in its accepted position.
- [ ] Y-axis title appears outside the plot on the left.
- [ ] Y-axis title does not overlap tick labels or graph values at supported window sizes.
- [ ] Price scaling, tick values, X-axis labels and chart interactions remain correct.

## Composite clustering
- [x] Overlapping natural-event categories render one composite marker with all represented approved icons.
- [ ] Composite marker is one hit target and selection enumerates all event types and underlying records.
- [ ] Zooming separates clusters when their geographic positions are no longer overlapping.
- [ ] Conflict/manmade/aircraft/orbital/infrastructure records never enter natural-event composites.
- [x] Co-located space station and spacecraft render as one composite marker with both icons.
- [ ] Orbital composite selection enumerates every represented object and preserves pins, filters and tracking.
- [ ] No record IDs, timestamps, coordinates, geometry or source metadata are lost or duplicated.

## Aircraft
- [ ] General Aircraft query uses one explicit 250 NM radius around the map centre; it does not tile or scan the global viewport.
- [x] Hover preview is geospatially correct at current zoom/projection and performs no network request or budget consumption.
- [ ] General map query includes only military and unknown aircraft; unknown is never silently classified as military.
- [ ] Civilian/private aircraft are excluded from general queries and bulk viewport acquisition.
- [x] Explicit Asset Finder registration lookup calls `GET /v2/reg/{registration}` and is initiated only by a user search action.
- [x] Opening Asset Finder, switching its tab and hovering Aircraft do not trigger provider requests.
- [ ] Provider-empty, provider-unavailable, rate-limited and cached states are distinguishable.
- [x] Live-provider smoke test returns a recorded result; no mock is described as live.
- [ ] Aircraft filters, classifications, flags, pinning, tracking and details regressions pass.

## Infrastructure
- [ ] Energy Infrastructure, Comms Infrastructure and Ports headings appear in Map Controls.
- [ ] Comms Infrastructure currently contains Data Centres only; no submarine cables, cable landing stations, IXPs or telecom towers are acquired or rendered.
- [ ] Ports contains Air (airports and airfields), Sea (seaports and harbours) and Land (land border crossings).
- [ ] Retained groups and subgroups are discoverable and responsive at desktop and narrow widths.
- [ ] Enabling a group schedules supported requests; disabled groups do not acquire data.
- [ ] Features returned by supported providers are merged, cached, rendered and selectable.
- [ ] Empty, unavailable, partial and successful results are distinguishable.
- [ ] Representative live tests cover airports, ports, border crossings, energy assets and data centres.
- [ ] No inferred route or unverified facility connection is presented as fact.
- [ ] OSM ODbL attribution and rate/coverage limitations are visible.

## On-demand aircraft query and separation from persistent layers
- [ ] General Aircraft and its commercial/private/military/unknown sublayers are removed from persistent Map Controls.
- [ ] Aircraft requests do not run automatically on startup, normal map movement or Save Now.
- [ ] Global Activity Map has a dedicated Aircraft control outside persistent Map Controls.
- [ ] Hovering Aircraft previews a 250 NM radius circle at the selected query centre, scaled correctly for current zoom/projection.
- [ ] Hover preview performs no network request and consumes no request allowance.
- [ ] Selecting Aircraft requests only the explicitly previewed/selected area.
- [ ] The user can see the query centre/radius and daily request allowance before/while querying.
- [ ] UI reports Context rolling 24-hour allowance consumed/remaining out of 400, query successes, failures, rate-limits, cache reuse and next credit timing.
- [ ] Client and server enforce a rolling 400-request/24h Context limit; client timestamps persist in browser local storage and server requests/cooldown persist in SQLite across restarts.
- [ ] Provider quota (500/IP/fixed 24h window, not midnight UTC) is distinguished from Context's lower local allowance; Retry-After/cooldown is respected.
- [ ] Only confirmed military and unknown aircraft are displayed by the general map query.
- [ ] Commercial/private aircraft are excluded from the general map query, including before rendering/counting.
- [ ] Unknown classification is not silently treated as military.
- [ ] Asset Finder supports explicit commercial/private aircraft lookup through the documented ADS-B.lol `GET /v2/reg/{registration}` endpoint; no broad civil viewport query is used.
- [ ] Civil aircraft tracking is initiated explicitly from a selected finder result and does not trigger a general civil-aircraft map search.
- [ ] Aircraft observations show provider, request/observation time and stale/current status.
- [ ] Zero results distinguish no eligible aircraft, excluded civil-only records, provider error or unavailable coverage where provider response permits.
- [ ] Aircraft behaviour, pinning and tracking do not regress; stale observations are not represented as live.

## Infrastructure marker and interaction consistency
- [ ] Individual airport/airfield markers use the approved feature icon, not an oversized generic marker.
- [ ] Individual infrastructure marker sizes scale smoothly and consistently with map zoom.
- [ ] Infrastructure markers appear at sensible zoom/visibility thresholds consistent with existing map layers.
- [ ] Hovering each selectable infrastructure marker changes the cursor to a pointer.
- [ ] Selecting each infrastructure marker opens its in-app details with all available metadata and source provenance.
- [ ] Infrastructure clusters use the established outlined-circle/count design and show the represented icon or icons; no unexplained yellow number-only circles.
- [ ] Mixed clusters show all represented feature-type icons legibly.
- [ ] Hovering clusters indicates interactivity; selecting them lists every member asset and permits opening each asset's details.
- [ ] No cluster is a dead-end selection; unresolved selections show an explicit status/error.
- [ ] Zooming in separates cluster members according to geographic position and the established zoom/radius policy.
- [ ] Cluster counts represent unique source records after deduplication.
- [ ] Existing event, conflict, aircraft and orbital map interactions do not regress.

## Save Now and local-first data cache
- [ ] Save Now acquires the supported records available within each provider's documented query scope for enabled datasets; it reports geographic/query coverage and does not imply global completeness where a provider is bounded or incomplete.
- [ ] Save Now persists complete feature records and available popup/detail metadata, not only coordinates or rendered geometry.
- [ ] Cache records retain stable source IDs, labels, categories, geometry, source attribution, source timestamps and available status/details.
- [ ] Cached records support immediate marker, cluster and detail-panel rendering without a remote request when the record is already cached.
- [ ] All enabled map layers, including infrastructure, use the persistent cache policy.
- [ ] Cache survives app restart and supported in-place upgrades.
- [ ] Revisiting cached locations renders local records immediately; remote refresh is background-only where required and does not blank already-cached features.
- [ ] Data Synchronization reports per-layer coverage, last successful sync, record count, cache size, stale state, failed areas and deferred areas.
- [ ] Save Now does not claim full success when some layers or regions failed, were rate-limited or were not acquired.
- [ ] Records from multiple sources are deduplicated by stable identifiers while retaining provenance.
- [ ] Live/short-lived observations (especially aircraft) display their last-update timestamp and are not misrepresented as live when stale.
- [ ] Provider bulk-access limits, licensing, attribution, retention and rate limits are respected; gaps are explicitly reported.
- [ ] Automated tests verify offline/revisit rendering from cache, popup metadata availability, persistence across restart and cache-miss/background-refresh behaviour.

## Windows desktop and diagnostics
- [ ] No separate terminal window appears on normal launch.
- [ ] Startup errors remain visible through an application dialog/status and local logs.
- [ ] Data page has a working Show Diagnostics / Hide Diagnostics control.
- [ ] Diagnostics panel displays bounded local log output and does not expose secrets.
- [ ] Hiding diagnostics does not stop the server.
- [ ] Installing 1.1.1 over 1.1 upgrades in place without manual uninstall.
- [ ] Existing shortcut remains valid or is recreated.
- [ ] WebView2 profile, settings, cache, SQLite and application data survive upgrade.
- [ ] App launches after upgrade, uses the existing stable local origin/profile and shuts down only its own sidecar.
- [ ] Uninstaller removes installed application/shortcut without silently deleting user data.

## Validation and handover
- [x] Python tests pass.
- [x] JavaScript syntax and Node regression tests pass.
- [x] Chromium and Edge browser acceptance pass.
- [x] Live-provider tests are reported separately.
- [x] Windows build/install/upgrade/launch/shutdown/uninstall tests pass.
- [x] Versioned 1.1.1 source/package artifacts are valid and checksummed.
- [x] Validation report, changelog, correction register, current state and handover are updated.
- [ ] User performs acceptance testing; no final release before explicit approval.


## Evidence qualification — 29 December 2026

The checked items above are supported by GitHub Actions run 52479407076 (source commit `011d1b3f707f7a5fecafc60265d40c750307c0d7`) and Windows desktop run 52479407086 on the same source commit. The evidence is summarised in `CONTEXT_1.1.1_VALIDATION_REPORT.md`.

The following remain deliberately unchecked because the latest automated run did not fully exercise them end-to-end: compact-header alignment and responsive clipping at multiple viewport widths; live currency-chart axis placement; clicking composite clusters and opening every underlying record; progressive geographic cluster separation as a measured interaction; infrastructure marker cursor/detail/cluster drill-down; offline Save Now/revisit/background-refresh persistence; runtime Show/Hide Diagnostics behaviour and log-redaction inspection; and import/export against the user's existing Edge profile. The user must also perform acceptance testing on their own Windows machine. Do not interpret passing source assertions as proof of these behaviours.
