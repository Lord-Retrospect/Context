# Context 0.6 — authorised build specification

## Purpose

Create a testable 0.6 build from the latest validated 0.5.1 corrective candidate. The initial 0.6 scope is deliberately limited to the previously accepted core map features. Deferred infrastructure layers are not to appear in the map controls and are not to fetch data.

## Baseline and isolation

- Repository: Lord-Retrospect/Context.
- Branch: context-0.6-dev.
- Starting point: latest 0.5.1 corrective branch, including the persistent Situation Map visibility footer.
- Do not modify or merge into main.
- Preserve the 0.5.1 archive and its historical records.
- Use version identity 0.6 consistently in the app, server, README, build report and package.

## Included functionality

### Application pages
- Preserve the accepted navigation order: Situation Map, Domain Query, Commodities, Currency, Statistics, News, Data.
- Carry forward the accepted News page and consolidated Statistics page.
- Retain chart crosshair hover affordance, precise hover values, readable axis labels, year labels, correct World/country switching and geography brief.
- Carry forward Currency and Commodities as user-accepted feature complete.
- Retain Domain Query and Data page behaviour.

### Situation Map core controls
- Events: earthquakes, natural events, conflict records, global weather events.
- Aircraft & Space: aircraft, tracked orbital objects.
- Retain Point Weather, Weather Search, Space Station Finder, orbital catalogue and map controls.
- Only the two groups above appear in the map layer controls. No infrastructure tabs, groups, checkboxes, colour controls, opacity controls or disabled placeholders.
- Keep the persistent visibility footer outside the Data Synchronization window.

### Infrastructure deferral
- Infrastructure acquisition remains disabled.
- Retain infrastructure implementation, provider resilience work and priority research in source/docs for later use.
- Do not delete infrastructure source code merely to remove its controls.
- Do not schedule Overpass acquisition on startup, map movement, manual refresh or layer entry points.
- Infrastructure layers will be reintroduced individually only after core MVP acceptance and agreement on rollout order.

## One-time selective cache migration

On first 0.6 map startup:
1. Inspect the existing IndexedDB context-local-cache-v1 / datasets store.
2. Identify only known infrastructure keys in the form infra:<known-layer>:<tile>.
3. Delete those infrastructure vector records only.
4. Remove any corresponding infrastructure map sources/layers/images if present.
5. Set saved infrastructure layer selections to false.
6. Prune only infrastructure-specific retry/failure entries.
7. Record a migration marker after successful completion.

Preserve NASA GIBS raster tiles, terrain raster tiles, GEBCO bathymetry/elevation raster tiles, event/aircraft/satellite and all other non-infrastructure cache records, SQLite, the complete application data directory, localStorage except the specific infrastructure selections/retry records being migrated, browser profile and origin http://127.0.0.1:8787, and saved map layout/widget preferences.

Do not clear all IndexedDB, browser site data or localStorage. Do not run a full-world sync.

## Validation requirements

- Verify that only Events and Aircraft & Space appear in the controls.
- Verify no infrastructure request occurs through startup, pan/zoom, manual refresh or scheduler.
- Verify stale infrastructure cache records are removed.
- Verify raster and non-infrastructure records remain.
- Verify saved infrastructure selections are off and core preferences remain.
- Verify no infrastructure map sources/layers remain.
- Verify event feeds, aircraft, station catalogue, tracked satellite catalogue and Point Weather through automated tests and live checks where providers are available.
- Verify the visibility footer can hide and restore Data Synchronization.
- Run JavaScript/Python syntax, OMM/SGP4, Chromium, Edge and unit/regression checks.
- Package only after ZIP integrity and SHA-256 validation.
- Keep mocked test evidence separate from live-provider evidence.

## Deliverable

- Context_0.6-validation-candidate.zip
- SHA-256 sidecar
- README and installation instructions
- Data-source register
- 0.6 acceptance register
- Build/validation report

This is a user-test candidate, not an accepted release. Do not merge to main without user acceptance.
