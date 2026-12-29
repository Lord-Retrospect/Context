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
- [ ] Overlapping natural-event categories render one composite marker with all represented approved icons.
- [ ] Composite marker is one hit target and selection enumerates all event types and underlying records.
- [ ] Zooming separates clusters when their geographic positions are no longer overlapping.
- [ ] Conflict/manmade/aircraft/orbital/infrastructure records never enter natural-event composites.
- [ ] Co-located space station and spacecraft render as one composite marker with both icons.
- [ ] Orbital composite selection enumerates every represented object and preserves pins, filters and tracking.
- [ ] No record IDs, timestamps, coordinates, geometry or source metadata are lost or duplicated.

## Aircraft
- [ ] Live aircraft request path is diagnosed from viewport through provider, API, cache, filters and rendering.
- [ ] Current visible viewport receives request priority.
- [ ] Pan/zoom loads newly visible tiles progressively and reuses cache.
- [ ] The per-request 250 NM provider limit is respected without imposing a 250 NM total map-centre cap.
- [ ] Daily request budget and deferred areas are visible; no silent omission.
- [ ] Provider-empty, provider-unavailable, rate-limited and cached states are distinguishable.
- [ ] Live-provider smoke test returns a recorded result; no mock is described as live.
- [ ] Aircraft filters, classifications, flags, pinning, tracking and details regressions pass.

## Infrastructure
- [ ] Energy, Communications and Transport headings and all requested sublayers appear in Map Controls.
- [ ] Controls remain discoverable and responsive at normal desktop and narrow widths.
- [ ] Enabling a group schedules requests; disabled groups do not acquire data.
- [ ] Features returned by providers are merged, cached, rendered and selectable.
- [ ] Empty, unavailable, partial and successful results are distinguishable.
- [ ] Representative live tests cover airports, ports, border crossings, energy assets, data centres, towers, IXPs, pipelines and cables where data exists.
- [ ] Submarine cable geometry is actual source geometry, purple, selectable and attributed.
- [ ] No inferred route or unverified facility connection is presented as fact.
- [ ] OSM ODbL attribution and rate/coverage limitations are visible.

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
- [ ] Python tests pass.
- [ ] JavaScript syntax and Node regression tests pass.
- [ ] Chromium and Edge browser acceptance pass.
- [ ] Live-provider tests are reported separately.
- [ ] Windows build/install/upgrade/launch/shutdown/uninstall tests pass.
- [ ] Versioned 1.1.1 source/package artifacts are valid and checksummed.
- [ ] Validation report, changelog, correction register, current state and handover are updated.
- [ ] User performs acceptance testing; no final release before explicit approval.
