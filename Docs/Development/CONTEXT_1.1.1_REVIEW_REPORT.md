# Context 1.1.1 — review report and user-reported corrections

**Prepared:** 29 December 2026  
**Repository:** `Lord-Retrospect/Context`  
**Source branch:** `context-1.1-dev`  
**Next development branch:** `context-1.1.1-dev`  
**Context 1.0 protected baseline:** `6e665c8bdd101ac531bac97af608b988169f37f1`  
**1.1.1 branch base:** the reviewed Context 1.1 development candidate; no changes to `main`.

## Executive finding

Context 1.1 passed its recorded automated and hosted Windows packaging checks, but the user's installation has exposed material functional and presentation defects that were not caught by those checks. Context 1.1.1 is to be a focused corrective iteration, not a rewrite. Preserve the existing application architecture, approved logo/icon artwork, local data, browser launch path, desktop identity and profile.

The user's live observations take precedence over static test assertions. In particular, the previous acceptance checklist marked some clustering and desktop-terminal criteria as passed or partially implemented when real-world behaviour was not adequately validated. Those claims must be corrected and retested.

## A. User-reported corrections for 1.1.1

### C111-01 — Context logo on the feature splash
- Apply the approved Context logo to the feature splash/splash screen.
- Do not redraw, approximate or substitute the logo.
- **Interpretation:** "Featuring Solash" is treated as "feature splash/splash screen" [Inference]. Confirm if the user meant a different screen.

### C111-02 — Compact Data Synchronization header
- Put **LOCAL DATA CACHE** and **Data Synchronization** on the same horizontal line.
- Put the status **Core-enabled layers in sync now** on that same line, aligned to the far right.
- Keep the remaining content left-aligned.
- Reduce excess vertical padding and dead space without hiding sync progress, estimates, downloaded/reused/failed counts or accessible status text.
- Retain a responsive layout at narrow window widths.

### C111-03 — Currency Market Terminal Y-axis title
- Keep the X-axis title in its currently accepted position.
- Put the Y-axis title outside the plotting area on the left.
- Reserve sufficient left margin so the Y-axis title does not collide with Y-axis tick values.
- Do not change chart data, scale, interactions, or the accepted X-axis layout.
- Reproduce the reported right-side/inside-plot label in the actual 1.1 desktop/browser UI before selecting the precise correction. The current source renderer places the PRICE title at the top-left inside the SVG, so the observed UI and checked-in renderer need to be reconciled.

### C111-04 — True composite terrestrial-event clusters
- When different natural/terrestrial event types overlap geographically at the current zoom, render one composite cluster marker containing the approved icon for every represented event type.
- The composite must be one selectable hit target, with an outlined cluster boundary and legible count treatment; icons must not obscure one another.
- Selecting it must list each represented event type and provide access to every underlying event record.
- Zooming in must separate groups when their geographic positions are no longer overlapping.
- Do not include conflict records, manmade events, aircraft, orbital objects or infrastructure in natural-event composites.
- Preserve source IDs, timestamps, coordinates, geometry and metadata; no record loss or duplication.

### C111-05 — Composite orbital clusters for co-located objects
- Apply equivalent cross-type composition to co-located space stations and spacecraft (and other tracked orbital classes where applicable).
- If a spacecraft is at the same rendered position as a station, show a composite with both approved icons rather than two independently drawn icons that obscure each other.
- Selection must list the represented object classes and all underlying objects.
- Zooming or separating positions must restore independent selectable markers.
- Preserve pinning, filters, tracking and original orbital records.

### C111-06 — One-line panel/window headers
Reduce header height and dead space by placing the requested title elements and controls on one horizontal line, with sensible responsive overflow:
- Global Activity Map: **Interactive Geographic View**, **Global Activity Map**, projection label, Full Screen, +, −, My Location, Reset View.
- Map controls: **Map Configuration** and **Map Controls** on one line.
- Data Synchronization: header and status/actions on one line as described in C111-02.
- Asset Discovery: **Asset Discovery**, **Non-Terrestrial Asset Finder**, **Open Finder** on one line.
- Weather Search: one compact title row, followed by the coordinate/location input bar; remove the redundant second title line.
- Preserve drag handles and keyboard accessibility. Do not force narrow screens to clip controls.

### C111-07 — Installer upgrade over an existing installation
- A Context 1.1.1 installer should upgrade the installed Context 1.1 application in place, without requiring the user to uninstall first.
- Retain the same Tauri application identifier and per-user installation identity unless technical evidence requires a change.
- Test installing 1.1.1 over 1.1, launching the upgraded app and checking that the desktop shortcut remains valid.
- Verify preservation of WebView2 profile, settings, local cache, SQLite/application data and existing browser-launched Context data.
- Keep a documented rollback/uninstall path.
- Do not claim upgrade-in-place until the Windows Actions workflow has tested the actual upgrade sequence.

### C111-08 — Hide the Windows terminal window
- The desktop application must launch without a visible console/terminal window.
- The Python server sidecar is already built with PyInstaller's `--noconsole`; the observed terminal may instead be the Tauri/Rust executable's console subsystem. This is a code-level lead, not yet a proven root cause.
- Inspect the Windows executable subsystem and launcher behaviour; fix the actual source of the visible window.
- Test cold start, repeated launch, startup failure, normal close and upgrade.

### C111-09 — In-app diagnostics console on the Data page
- Add a compact **Show Diagnostics / Hide Diagnostics** control on the Data page.
- This should reveal/hide an in-app diagnostics/terminal-style panel containing relevant Context server and desktop diagnostic output (including timestamps and errors), not spawn a separate Windows command shell.
- Keep logs local; do not expose credentials, shutdown tokens or sensitive paths unnecessarily.
- Provide clear, bounded log retention and a way to copy/export diagnostic text if supported.
- Hiding the panel must not stop the server or change data synchronisation.

### C111-10 — Aircraft absent / viewport coverage
- User reports that no aircraft appear in the installed 1.1 build.
- Diagnose the full live path: map viewport → tile planner → request budget → local API → ADS-B provider → cache → filters/classification → marker/icon rendering.
- Prioritise the currently visible viewport and ensure pan/zoom requests progressively cover newly visible areas.
- Preserve the provider's maximum 250 NM per individual query where required; this is a per-request radius, not an acceptable cap on the total map coverage.
- The current browser planner creates tiles across map bounds but the client has a daily limit of 400 requests. At a global zoom level, the viewport can contain substantially more tiles, so the 400-request limit can leave visible regions unqueried. The current selection/cursor policy must be reviewed; it can explain partial or absent coverage in some views.
- Current server path uses ADS-B.lol as its live aircraft provider. Community receiver coverage is uneven and cannot prove global aircraft presence. Do not promise universal aircraft coverage.
- Surface useful states: live results, no receiver coverage, provider unavailable/rate-limited, cached records, requests deferred by budget, and last successful update.
- Add live smoke tests for the API where network access permits; mocks/static tests are insufficient.
- Preserve aircraft pins, filters, country flags and detail panels.

### C111-11 — Infrastructure layers missing from the user's view
- User reports no visible Energy, Communications or Transport infrastructure layers/features.
- Checked-in source contains the three infrastructure groups and their layer keys in the map-controls renderer, and `MVP_INFRASTRUCTURE_ENABLED=true`. The infrastructure checkboxes are not enabled by default unless previously saved; acquisition is scheduled when a user enables them.
- First verify the actual installed 1.1 runtime: whether the three group headings and child checkboxes render under Map Controls, whether the groups are collapsed, whether saved settings override visibility, and whether enabled layers queue requests.
- If headings are missing, correct the renderer/layout and add browser acceptance assertions for their presence.
- If headings exist but no features appear, diagnose request scheduling, Overpass responses, tile/cache merge, visibility and feature geometry independently.
- Test representative locations and record source status/counts. A successful Overpass request in a sample area is not evidence of global completeness.
- Preserve the user's requested hierarchy and layer order. No transmission lines. No fabricated facilities.
- Keep free/open data only; document OSM ODbL attribution, feature coverage, rate limits and source gaps.

### C111-12 — Final infrastructure layer decision (user-approved 29 December 2026)
- Remove submarine cable routes and cable landing stations.
- Remove Internet Exchange Points.
- Remove telecom towers/mobile infrastructure.
- Retain Data Centres only under the renamed **Comms Infrastructure** heading.
- Rename **Transport Infrastructure** to **Ports**, with exactly three subgroups: **Air** (airports and airfields), **Sea** (seaports and harbours), and **Land** (land border crossings).
- Retain the approved Energy hierarchy and its existing supported sublayers.
- Removed layers must not be exposed in controls or acquired by the application. Do not destructively delete cached records that are shared with another supported feature.
- No synthetic or inferred cable route/landing-point replacement is permitted.

### C111-13 — Consistent infrastructure marker design and zoom scaling

The user reports that airport icons appearing over China are excessively large, remain the same size while zooming, and do not change the pointer cursor on hover. Selection opens some information, so the features are present but their visual and interaction rules are inconsistent with the established map layers.

Required behaviour:
- Apply the existing approved individual-marker and cluster design system to every new infrastructure layer, including airports/airfields, seaports/harbours, border crossings, energy assets, communications assets, pipelines and submarine cables.
- Individual features must use the correct approved icon for their feature type; do not use generic yellow circles as individual asset markers.
- Individual icon size must scale smoothly with map zoom using the same zoom stops/scale policy as established Context markers. It must not appear at one fixed oversized size at every zoom.
- Marker visibility/decluttering thresholds must be consistent with the existing map layers and must not cause assets to appear suddenly at an inappropriate scale.
- Hovering a selectable feature must use the pointer cursor and communicate that the feature can be selected.
- Every selectable marker must open a meaningful in-app detail view. Where only a subset of metadata is available, show the available fields and identify unavailable fields honestly.
- Preserve feature-specific geometry: point features remain points; linear infrastructure retains its route geometry and must not be replaced by a generic point marker.

### C111-14 — Informative, selectable infrastructure clusters

The user reports many yellow numeric circles that do not reveal any information when selected. These are not acceptable as the only representation of new infrastructure layers.

Required behaviour:
- Reuse the established Context cluster language: outlined circle, count and the represented approved feature icon or icons; do not use an unexplained yellow circle with only a number.
- A cluster containing one asset class shows its appropriate icon with the count. A mixed cluster shows the icons for all represented asset classes in a legible composite arrangement.
- Hovering a cluster indicates it is interactive.
- Selecting a cluster must expose a list of its member assets, grouped or labelled by feature type, with access to each asset's detail view.
- A cluster must never be a dead-end click target. If a selection cannot be resolved, surface an explicit error/status rather than silently doing nothing.
- Zooming in must progressively separate clusters according to geographic position and the established clustering radius/zoom policy. At the appropriate zoom, individual assets become separately selectable.
- Cluster counts must reflect actual unique source records after deduplication; no hidden members, duplicate counts or lost features.
- Apply these rules consistently to all infrastructure categories, not just airports.

### C111-15 — One consistent map interaction and visual contract across all layers

The existing Context map conventions are the baseline for new and existing layers. Infrastructure additions must not introduce a separate, degraded interaction system.

For every layer:
- Individual markers use the correct approved icon without an enclosing circle, except where the established marker design explicitly requires one.
- Clusters use an outlined circle with a count and the represented icon(s); no filled yellow circle obscures the feature identity.
- Marker and cluster sizes respond to zoom in a consistent, tested manner.
- Hover cursor changes to a pointer for selectable markers, clusters and selectable route geometry.
- Click/selection opens the correct in-app information panel and retains the selected feature identity.
- Selection and hit areas remain usable at different zoom levels and display densities.
- Layer toggling, filters, pins and map movement do not leave stale or unselectable marker layers.
- Existing conflict, event, aircraft and orbital marker behaviour must not regress while these conventions are applied to infrastructure.

### C111-16 — Save Now must produce a durable, useful local data cache

The user clarifies the original purpose of **Save Now**: acquire and persist the data locally so that navigating to a location later populates the map from local storage, rather than appearing empty while the application streams data from remote providers.

Required behaviour:
- Treat Save Now as an explicit data-acquisition and local-cache operation, not merely a request to save the currently visible map or a small subset of browser tiles.
- Acquire and persist all available supported records and their associated metadata for the selected/enabled layers, within the source's documented geographic coverage and permitted access limits.
- Cache complete feature records, not only marker coordinates or rendered geometry. This includes stable source IDs, names/labels, category/type, coordinates or route geometry, popup/detail fields, source attribution, source timestamps/update dates, status and other available metadata.
- Include the data needed to render individual markers and composite clusters, and to populate selection/detail panels without a new remote request when a cached record is available.
- Include the infrastructure and other enabled map layers in the same local data-cache policy; do not leave newly added layers as a separate transient streaming-only system.
- Persist the cache across application restarts and supported application upgrades. Reuse valid cached records when the user pans, zooms or revisits a location.
- On map navigation, render valid local cached data immediately. Remote refresh may happen in the background only when needed for freshness or to fill known gaps; it must not make already-cached features disappear or leave a misleading empty map while waiting.
- Provide clear per-layer cache coverage, last successful sync, record counts, cache size, stale/refresh state, failed areas and deferred areas. Save Now must not report success for incomplete layers or silently omit rate-limited/failed regions.
- Deduplicate by stable provider/source identifiers and preserve provenance when multiple sources contribute to the same feature.
- Keep source-specific licensing, attribution, provider terms, rate limits and data-retention rules. Do not bypass provider restrictions or use paid sources.
- Where a provider exposes only live/short-lived observations (notably aircraft), distinguish durable historical/cache records from current live positions. A local cache can display the last known position with its timestamp, but must not represent stale aircraft positions as live.
- If a dataset is too large or a source does not permit bulk retrieval, report the limitation and the precise coverage that was cached. Do not imply that all global records were acquired when only visible tiles or sample areas were fetched.

**Important implementation clarification:** the current source contains a persistent IndexedDB cache for some map protocol data, and other application datasets use separate cache paths. That alone does not establish that Save Now acquires and stores every enabled layer's complete feature metadata. The Save Now workflow, server cache, IndexedDB records, cache manifest and popup data path must be audited end-to-end. The target is local-first map population from a previously completed sync, with truthful coverage reporting—not an unbounded or policy-violating bulk scrape.

### C111-17 — Move aircraft out of persistent Map Controls layers

The user has changed the product behaviour for aircraft because ADS-B request capacity is limited and aircraft observations are not suitable for the same bulk-persistent cache model as static infrastructure.

Required changes:
- Remove the general Aircraft group and its Commercial/Private/Military/Unknown sublayers from the persistent Map Controls layer hierarchy.
- Do not automatically query aircraft on application startup, map movement or normal Map Controls layer synchronization.
- Keep the existing persistent Map Controls model for datasets that can be cached and revisited locally, including static infrastructure and other supported archival/static geographic records.
- Preserve the aircraft data model, aircraft details, filters where applicable, pinning and tracking capabilities unless specifically superseded below.

### C111-18 — Add an on-demand Aircraft control to Global Activity Map

- Add a dedicated **Aircraft** control to the Global Activity Map interface, outside the persistent Map Controls layer list.
- Hovering the control previews the provider's 250-nautical-mile request radius as a circle centred on the relevant map interaction point (use the map cursor/hover position if technically reliable; otherwise use the map centre and document the choice). The preview must update its screen-space radius correctly at the current map zoom and projection, and disappear when the pointer leaves the control.
- Hover preview is visual only and must not consume a provider request.
- Selecting **Aircraft** initiates an explicit, user-triggered request for the previewed/selected area only. Do not automatically tile the whole world or silently expand the request area.
- Clearly show the 250 NM search radius and the geographic centre/area that will be queried before or at activation.
- Display the daily request allowance, requests consumed, requests remaining out of 400, and reset timing where the provider/client quota policy makes that knowable.
- Prevent requests beyond the remaining allowance; handle rate limits/provider errors and report them honestly.
- Each successful query displays its results on the map. Aircraft observations are session/observation data, not globally preloaded permanent map layers. Retain only according to documented provider terms and the application's explicit cache policy; never imply a transient observation is a current live position after it becomes stale.
- If a successful request is stored locally, record request time, observation time, provider and geographic query bounds/radius. Show the observation timestamp on selection.

### C111-19 — Military and unknown aircraft only in the map query

- The new on-demand map Aircraft query must include only military aircraft and aircraft whose identity/classification remains unknown.
- Exclude commercial and private/civil aircraft from the general on-demand map query even if the provider returns them.
- Apply classification before rendering and before counting results. Do not treat missing data as military.
- Military aircraft should use the approved military class/subtype icon where confirmed; unknown aircraft use the approved unknown/general icon.
- If operator/country/classification is uncertain, preserve that uncertainty and do not infer military status from registration or aircraft type alone.
- The selected-area request may return zero eligible records; explain whether the area had no provider records, only excluded civil records, or provider failure where the response supports that distinction.

### C111-20 — Commercial/private aircraft through Asset Finder only

- Commercial and private aircraft are to be discovered only through the Asset Finder's explicit tail-number/registration lookup workflow.
- A user enters a tail number/registration; the finder performs the supported lookup and shows the identified aircraft if data is available.
- Tracking a civil aircraft is explicit and tied to the selected registration/record; it must not silently broaden into a general commercial/private map query.
- Preserve the distinction between registration, operator and operating country. Show source and last-update/observation time.
- A finder lookup and tracking action must respect the source's access terms and rate limits. Do not invent or imply global historical flight tracking if the source does not provide it.
- Define clearly whether a tracked aircraft remains visible after the finder closes and what happens when its observation becomes stale.

### C111-21 — Aircraft request accounting and user feedback

- Provide a clear remaining-request indicator associated with the Aircraft control.
- Maintain request accounting consistently across map sessions/restarts to the extent required by the provider's quota model; avoid a client-side reset that could bypass provider limits.
- Distinguish attempted, successful, failed, cached/reused and rate-limited requests.
- Do not decrement the daily allowance for hover previews or validation that does not contact the provider.
- The 400-request figure is the currently stated product-side daily budget; verify whether it is an application-enforced budget or a provider-enforced quota before describing it as the provider's actual quota.
- If provider quota/reset semantics cannot be verified, label the displayed value as Context's local daily allowance and explain the uncertainty.

**Design principle:** aircraft are an on-demand, quota-limited observation tool, not a persistent static map layer. Static/cachable geographic datasets remain in Map Controls and Save Now; aircraft retrieval is explicitly requested for a bounded area or a specific tail-number lookup.

## B. 1.1 requirements not adequately completed or not proven

These were already open or insufficiently validated in the Context 1.1 acceptance record and must remain open until retested:

1. Natural-event composite display, selection, zoom separation and full underlying-record preservation.
2. Map popups staying inside Context rather than navigating to external provider pages.
3. Browser-profile export/import preserving JSON-compatible settings/cache records; binary exclusions need explicit reporting.
4. Actual user-visible infrastructure layer discovery and feature loading; static source presence is not enough.
5. Correct 1.1.1 infrastructure taxonomy: Comms Infrastructure/Data Centres only; Ports/Air-Sea-Land.
6. Live on-demand aircraft retrieval, classification filtering, 250 NM single-area query and persistent local request accounting.
7. Orbital co-location composites for stations and spacecraft.
8. Actual Windows terminal-window suppression, despite the earlier hosted smoke test being marked passed.
9. Installer upgrade-in-place and data/profile preservation from 1.1 to 1.1.1.
10. User acceptance of the installed Windows build.

## C. Source inspection findings

The following are verified from the checked-in 1.1 development source at review time:

- The app shell, favicon, header logo, sidebar logo and Windows icon preparation already use the approved Context outline logo. No dedicated splash-screen component was found in the inspected HTML/Tauri configuration.
- The Data Synchronization header currently separates the LOCAL DATA CACHE kicker, Data synchronisation heading and right-side status/actions across multiple visual lines.
- Map, Map Controls, Asset Discovery and Weather Search headers currently use multi-line kicker/title arrangements.
- The terrestrial-event cluster implementation uses independent MapLibre cluster sources by event type and a nearby-cluster inspection routine. It is a partial attempt at cross-type selection, not yet demonstrated as one reliable composite glyph/hit target.
- Orbital objects use separate cluster sources for space stations and spacecraft; there is no equivalent cross-source orbital composite selection path.
- Aircraft requests are planned over the visible map bounds using 250 NM request tiles. The browser applies a 400-request daily budget, so complete coverage of a large global viewport is not possible in a single pass under that budget.
- The live aircraft server endpoint currently calls ADS-B.lol and returns provider coverage/errors distinctly.
- Energy, Communications and Transport groups and the server-side infrastructure query keys exist in source. Their controls are unchecked by default unless stored preferences enable them.
- The desktop sidecar build uses PyInstaller `--noconsole`. The inspected Rust `main.rs` does not declare `windows_subsystem = "windows"`; this is a plausible source of the extra console window and requires a built-executable test.
- The Tauri bundle uses product version 1.1.0, identifier `com.context.osint`, and per-user NSIS installation. Upgrade-in-place is not yet evidenced by a 1.1-over-1.0 installer test.

## D. Implementation and validation sequence

1. Reproduce the user's defects against the 1.1 Windows installer and browser-launched application; capture browser console, app logs, visible layer-control state and network/provider results.
2. Add regression tests that fail against the known defects before correcting them.
3. Correct the aircraft viewport request prioritisation and status reporting.
4. Correct infrastructure group visibility/acquisition and submarine-cable data/rendering.
5. Implement real cross-source natural-event and orbital composite clusters with stable selection and zoom separation.
6. Compact the specified panel headers and correct the Market Terminal Y-axis title.
7. Correct desktop console suppression and add the in-app diagnostics panel.
8. Add the approved logo to the splash screen.
9. Implement and test installer upgrade-in-place, including preservation of profile/cache/application data.
10. Run the full established GitHub Actions validation: Python, JavaScript/Node, Chromium, Edge, live-provider smoke checks, Windows Tauri build, install/upgrade/launch/shutdown/uninstall, archive integrity and SHA-256.
11. Update changelog, correction register, acceptance criteria, validation report and handover. Retain a versioned 1.1.1 candidate artifact; no release or merge to `main` without explicit approval.

## E. Release and safety constraints

- Continue only on `context-1.1.1-dev`; preserve `context-1.1-dev` and protected `main`.
- No architecture rewrite or unrelated redesign.
- No paid APIs, API keys, subscriptions or mandatory registration.
- No invented infrastructure, cable routes, aircraft positions or metadata.
- Keep all application data and approved artwork intact.
- Automated tests, live-provider checks, browser tests, Windows package tests and user acceptance must be reported separately.
- A successful build is not user acceptance.
- Do not merge, publish, deploy or designate a final release without explicit approval.
