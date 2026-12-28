# Context 1.1 — correction and implementation register

**Branch:** `context-1.1-dev`  
**Baseline:** Context 1.0 published release `v1.0`, source commit `6e665c8bdd101ac531bac97af608b988169f37f1`.  
**Development status:** Source changes are in progress. Actions validation and Windows package build are pending. User acceptance has not started.

| ID | Requirement / correction | Current implementation record | Verification state |
|---|---|---|---|
| C11-001 | Preserve Context 1.0 architecture, features and approved assets | Baseline source was extracted from the verified 1.0 release ZIP into `Source/App`; changes are incremental. | Source inventory verified; regression suite pending. |
| C11-002 | Enable and order energy, communications and transport layers | Layer hierarchy and all requested subtypes are present; transport excludes transmission lines. | Static layer test pending in Actions. |
| C11-003 | Airports and airfields coverage | OSM supplemented by OurAirports public-domain daily CSV; duplicates filtered; closed records labelled. | Live CSV/Heathrow smoke test pending. |
| C11-004 | Seaports, harbours and border crossings | OSM queries use explicit port/harbour and border-control tags. | Live Overpass smoke test pending; coverage incomplete by design. |
| C11-005 | Pipelines and energy facilities | OSM mapped geometries only; status colours distinguish operational, inactive/decommissioned/construction and unknown. | Static tests pending; source coverage remains uneven. |
| C11-006 | Submarine cables and communications assets | OSM mapped submarine ways and explicit landing stations, data centres, IXPs and towers. No inferred routes or logical AS substitution. | Static/live provider tests pending; global completeness not claimed. |
| C11-007 | Source policy and licence compliance | OSM ODbL metadata added; OurAirports public-domain source added; PeeringDB and ADS-B.fi removed; GEM/IEA retained as unintegrated candidates. | Source assessment recorded; legal review remains user's responsibility for redistribution/commercial deployment. |
| C11-008 | Terrestrial event composite clusters | Nearby category clusters are visually offset as a composite; selection gathers nearby categories and underlying records; terrestrial clusters now split through zoom 10. Conflict and manmade events remain excluded. | Static assertions and browser acceptance pending. |
| C11-009 | Full visible-map aircraft coverage | Viewport tiling, cache reuse, pan/zoom refresh and partial coverage messaging are present; per-request radius remains provider-bounded at 250 NM. | Aircraft tests and browser acceptance pending. Provider coverage and daily budgets remain limits. |
| C11-010 | Tail-number search | Search refreshes and checks ADS-B.lol aircraft currently returned for visible map bounds. Unverified remote registration endpoint removed. | Source-level test pending. No global tail-number registry is integrated. |
| C11-011 | F-5 and Stratotanker classification | F-5 type codes classify as fighter; KC-135/K35R/K35E classify as aerial-refuelling tanker and use existing military-other icon; unknown remains unknown. | Regression tests pending. |
| C11-012 | Aircraft details, confidence and flags | Normalised source fields and metadata confidence states are retained; operating-country flag is shown only for explicit operating-country code; registration country remains separate. | Static regression and live data checks pending. Feed may not provide operator-country metadata for every aircraft. |
| C11-013 | Dropdown ordering | Radius units ordered m/km/mi; event categories reorganised logically; time windows remain shortest-to-longest; infrastructure hierarchy uses requested order. | Static/UI review pending. |
| C11-014 | Currency chart X-axis spacing | Existing chart bottom clearance retained in 1.1 source; chart regression assertion present. | Browser viewport review pending. |
| C11-015 | Data sync ETA and payload size | Existing progress estimator reports estimated remaining payload and time, with downloaded/reused/failed counts. | Browser acceptance pending; estimates remain estimates. |
| C11-016 | Standalone Windows desktop application | Tauri 2 shell, PyInstaller server sidecar, WebView2 window, stable per-user loopback port, single-instance guard, token-protected graceful shutdown, process-group cleanup and diagnostics added. | Rust/Tauri compilation, NSIS build and Windows lifecycle test pending. |
| C11-017 | Desktop profile/data continuity | Export/import tool transfers `context.*` localStorage entries and JSON-compatible IndexedDB rows; binary payloads are excluded. Desktop WebView2 profile is stored in per-user app data and persists across updates. | Browser/desktop migration test pending. Browser and desktop profiles are separate until manually transferred. |
| C11-018 | Windows installer and shortcut | NSIS installer/uninstaller and shortcut hooks added; WebView2 bootstrapper configured. | Windows Actions build/install/uninstall smoke test pending. |
| C11-019 | Build, package, checksum and evidence | Linux validation workflow and Windows desktop workflow added; versioned source ZIP, executable, installer, SHA-256 and reports are configured as Actions artefacts. | Workflow runs pending. No build artefact is yet verified. |
| C11-020 | Release control | Work remains on `context-1.1-dev`; no merge, publication, deployment or final-release designation authorised. | Protected. User approval required. |

## Outstanding limitations / blockers

1. No verified open global aircraft tail-number registry is integrated. Search is limited to the live aircraft feed for the current map bounds.
2. ADS-B.lol is volunteer-receiver data with provider request limits; very large viewports may be partial.
3. OSM infrastructure coverage is uneven. No complete open global cable, data-centre, IXP, telecom-tower, pipeline, seaport or border-crossing dataset has been verified.
4. GEM and IEA GIS sources remain candidates pending dataset-specific terms and coverage review.
5. The desktop build has not yet been compiled or tested on a Windows runner.
6. Browser-to-desktop profile transfer has not yet been exercised end-to-end.
7. User acceptance is pending.
