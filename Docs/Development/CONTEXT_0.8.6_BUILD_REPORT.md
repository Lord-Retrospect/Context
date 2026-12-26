# Context 0.8.6 — build report

**Build status:** Validation candidate generated; automated validation passed. Awaiting user acceptance before any approved release.
**Build branch:** `context-0.8.6-dev`
**Validated commit:** `cb044788ce897f8ce578e2815346c890fd5f21ad`
**Baseline source commit:** `3726e2202a66d81622ff4a1222d9ed4bf7c45808` (`context-0.8.5-dev`)
**GitHub Actions run:** [#60 — successful](https://github.com/Lord-Retrospect/Context/actions/runs/51994118342)
**Icon artwork:** Existing artwork is provisional. The replacement icon pack has not yet been supplied or integrated.

## Source inspection findings

- The 0.8.5 dashboard layout used version `045`, with a 9/12 map span and 3/12 controls span. The 0.8.6 default is 10/12 and 2/12. Existing saved layouts are retained; the migration advances only the known `045` layout version. Unknown saved layout versions are left unchanged.
- The radius interface had a separate coordinate-export input and GeoJSON/KML controls. Those controls have been removed; the interface now has one address input, one Add Address action and one Clear action.
- The approved atlas maps the general military class to one atlas cell. Individual military subtypes now use distinct SVG marker IDs; mixed military subtype clustering remains the explicit cross-subtype exception and uses the general military icon.
- Icon registration now shares diagnostics across the SVG registration path. Terrestrial SVGs receive explicit 32×32 dimensions, a square viewBox when absent, and a consistent aspect-ratio setting before registration.
- Event and aerospace cluster groups are category-aware. The dedicated general military cluster group is retained.
- The six satellite subtype rows and existing colour palette match the approved order and colours.
- Infrastructure acquisition remains explicitly disabled. Existing deferred-cache preservation is retained; no infrastructure source or layer acquisition was performed.

## 0.8.6 implementation changes

- Updated application version identity to 0.8.6 across the HTML, server, version file, README and Windows launcher.
- Set the new-install/reset Global Activity map default to 10/12 columns and controls to 2/12. The map panel defaults to 80% of viewport height. Horizontal resizing remains constrained to map spans 10–11 and controls spans 1–2.
- Preserved existing dashboard order and widget configuration. Only the known previous layout version `045` is advanced to `046`; unknown saved versions are not rewritten. Reset Layout applies the new defaults.
- Retained the consolidated Global Activity header, drag handle and Interactive Geographic View control.
- Removed coordinate-export and GeoJSON/KML controls from the radius interface. Multiple address circles remain supported; Clear removes radius circles only.
- Added shared SVG marker diagnostics for asset/category, load/decode, dimensions, map-style readiness and MapLibre image registration. Fallback markers remain available.
- Routed individual military aircraft subtypes through unique marker identities. Mixed military subtypes continue to cluster together with the general military cluster icon.
- Normalised terrestrial SVG registration to a consistent square canvas and corrected the displayed event category label to “Manmade events”. The full event taxonomy contains fourteen categories, including “Water Colour anomalies”.
- Preserved the six satellite categories and their approved colours; kept Space Stations, Spacecraft and Satellites distinct.
- Kept infrastructure acquisition disabled and retained the exact deferred-cache runtime message.
- Updated the live-provider smoke-test user agent to identify Context 0.8.6.

## Provisional icon register

See `CONTEXT_0.8.6_ICON_REGISTER.md`. Existing artwork is retained without replacement. No stock, generated or substitute images have been introduced. Visual equivalence and final asset approval remain pending the replacement icon handover and user review.

## Infrastructure roadmap

See `CONTEXT_0.8.6_INFRASTRUCTURE_ROADMAP.md`. It is planning documentation only. Acquisition remains disabled and no infrastructure data has been requested or added.

## Preservation and migration

- No IndexedDB deletion, localStorage clearing, SQLite reset or browser-cache clearing has been introduced.
- Existing saved dashboard layout order and widget settings are preserved. Only the known prior layout version is advanced; unknown versions are not changed.
- Existing geographical and imagery cache mechanisms are not intentionally cleared or replaced.
- Edge acceptance confirmed the base map style cache was written and reused on reload, and a NASA GIBS tile was cached and reused.
- The release workflow excludes the local application data directory and database files from the package.
- Automated preservation checks passed. Installation against the user's actual existing browser profile and local database remains part of user acceptance.

## Validation results

**GitHub Actions run #51994118342 — overall success, commit `cb044788ce897f8ce578e2815346c890fd5f21ad`.**

| Check | Result |
|---|---|
| JavaScript syntax and focused tests | Passed; 10 focused Python acceptance tests and 10 focused JavaScript clustering/classification checks passed |
| Full Python regression suite | Passed; 114 tests, 0 failures |
| Microsoft Edge browser acceptance | Passed |
| Chromium browser acceptance | Passed |
| Layer controls and taxonomy | Passed; 14 terrestrial categories, military subgroup partial-selection behaviour and satellite category order verified |
| Map layout | Passed in Edge at 1440×960: map width 944.66px of 1136px workspace (83.2%) and height 768px (80% of viewport); drag/resize test changed map/control spans to 11/1 |
| Map/cache smoke | Passed; local MapLibre and worker loaded, six map data-layer records, base style cache reused, NASA GIBS tile cached, local satellite.js bundle present, no page errors |
| Icon registration | Passed automated marker-registration checks; Edge layer-control test reported all requested terrestrial marker icons registered |
| Live public-provider smoke | 42 checks: 38 passed, 4 classified as archived/unavailable by the World Bank response, 0 failed. Scope was availability/schema only; no geographic synchronisation or user-cache access. |
| Required package files and data exclusion | Passed |
| ZIP integrity | Passed `ZipFile.testzip()`; required application files present; local data/database/runtime debris excluded |
| SHA-256 | Calculated and recorded below |
| User acceptance | Pending installation and testing by the user |

### Provider qualifications

The four archived/unavailable checks were World Bank WLD and UGA requests for `EN.ATM.CO2E.PC` (CO₂ emissions per capita) and `EG.USE.COMM.KT.OE` (total energy use). The API response stated that the indicator was not found and may have been deleted or archived. They are recorded as archived, not passed. Other World Bank checks, Frankfurter currency/rate checks, Our World in Data and CelesTrak OMM schema checks passed. These smoke checks do not establish full feed coverage or continuous provider availability.

### Build artifact

- Package: `Context-0.8.6.zip`
- Size: **1,247,789 bytes**
- SHA-256: `8bbfe696ece8e2169cd3a35d2a34bb059e1808591f64584ed89fbf5b7904e4e8`
- GitHub Actions artifact: `Context-0.8.6-release-candidate`, ID `17930640584`
- [Download validation candidate](https://github.com/Lord-Retrospect/Context/actions/runs/51994118342/artifacts/17930640584)

The SHA-256 above is for the application ZIP. GitHub also reports a separate digest for its enclosing Actions artifact archive; do not substitute that digest for the application ZIP checksum.

## Remaining acceptance items

- Install and test the candidate against the user's existing browser profile and local data directory; verify the real upgrade path without clearing caches or replacing user data.
- Review marker appearance, anchors and apparent size at relevant zoom levels. Automated registration and browser checks passed, but final visual approval is pending.
- Integrate the replacement icon pack only after the user supplies it, using the existing semantic marker IDs.
- User acceptance is pending. This is a validation candidate, not an approved final release. Main/default branch was not changed, and no merge or deployment was performed.
