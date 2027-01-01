# Context changelog

## 1.2.3.3 (development build, not released)

- Fix: selecting a supplemental polity no longer sets `fill-pattern` on a line layer.
- Fix: `0xRRGGBB` polity colours are normalised, including viewport caches written by 1.2.3.2.
- Fix: Offline Data Manager refresh for OurAirports and OWID raised an undefined-name error.
- Fix: verified logos now reach Wikidata-only spaceport markers; operator is preferred over owner.
- Fix: water, sewage and farm pipelines and tanks are no longer imported as energy infrastructure (new imports only; existing records are left in place).
- Historical map: dated flag colours and capital markers, dominant-area timeline bar, footer slider, collapsible polity details.
- Page dataset lists sharing the Offline Data Manager catalogue and acquisition queue; worldwide spaceport, airport and nuclear point datasets can be acquired individually.
- Unchanged by design: the map does not query OpenStreetMap live for infrastructure.

## 1.2.3.2 (development validation candidate)

- Download All Global Data with per-packet progress, pause and resume.
- Fixed certificate and packaged-file failures behind the 502/503 errors.
- Cluster counts, ring colours, spaceport icon size and import fixes.
- Empire polities coloured, English names preferred, stale selection cleared.

## 1.2.3.1 — corrective development candidate (30 December 2026)

- Corrected application version identity across the browser UI, local server, launcher and desktop health checks. Tauri/Cargo retain valid SemVer package version 1.2.3; the application-facing version remains 1.2.3.1.
- Added a per-item Sync Now checklist with pending, in-progress, completed, skipped and failed states; successful items display their completion time.
- Added a direct Offline Data Manager entry point from the Local Data Cache panel and renamed the navigation destination for discoverability.
- Remaining approved corrections are tracked in `Docs/Development/CONTEXT_1.2.3.1_CORRECTION_REGISTER.md`; this candidate is not yet validated or released.

## 1.2.3 — corrective development candidate (30 December 2026)
- Added a unified Offline Data Manager inventory for server-side source caches, browser IndexedDB infrastructure/map tiles, cache sizes, freshness and source status; added selective refresh for supported EIA, UCDP, EONET and CelesTrak snapshots.
- Added a visible bulk-acquisition progress bar and total/downloaded/remaining PBF size with a throughput-based remaining-time estimate.
- Enforced a 9 GB selected regional PBF payload limit in both the browser and server; explicit disk-space preflight and confirmation remain required.
- Corrected infrastructure layer visibility updates, including deselection after data is loaded, cached reactivation and late provider responses.
- Added dynamic infrastructure pointer detection and expanded existing click/pop-up handling to spaceport neutral/logo layers.
- Applied the established map icon scale to infrastructure symbols and category-specific colours to cluster rings.
- Integrated the generated Empire relation register into the runtime filter when the asset is available; broadened the fallback to dated Polygon and MultiPolygon boundaries.
- Removed the Situation Map heading block, relocated the update timestamp to the map header, made Map Configuration a floating collapsible overlay and expanded the map widget to full width.
- Removed the requested duplicate white headings and updated the portable full-version health check/browser-launch path.
- Automated validation, live provider verification, Windows packaging and user acceptance are pending; unresolved defects must remain recorded until tests prove otherwise.

## 1.2.2 — corrective development candidate (30 December 2026)
- Corrected the workspace identity to **Empire** and retained its position between Statistics and Events.
- Added controlled Geofabrik regional PBF acquisition for approved OSM infrastructure layers, with explicit confirmation, size/disk preflight, resumable transfer, optional provider MD5, local SHA-256, PyOsmium streaming import, SQLite/RTree storage and regional snapshot ownership.
- Added acquisition progress, pause/resume and explicit failed/paused sync-state reporting.
- Added live Empire timeline browser validation against real OHM tiles; three distinct dated boundary polygons rendered before and after repeated timeline scrubbing (four raw tile render instances deduplicated by OSM ID).
- Updated version identity to 1.2.2 and Windows packaging to include the PyOsmium bulk parser.
- Verified Windows upgrade from the retained 1.2.1 installer, portable launch/health/shutdown and clean install/uninstall.
- No PBF dataset was downloaded or bundled. Full-world PBF payload measured approximately 91.0 GB in a successful Geofabrik catalogue check; index and database growth remain unmeasured.
- The bulk manager covers OSM infrastructure only; other source caches and remaining offline work are documented in the offline readiness register.
- User acceptance and release approval remain pending.

# Context changelog

## 1.0 — approved icon catalogue (28 December 2026, candidate)
- Replaced all map, cluster, legend and layer-control icons with the user's approved Nano Banana artwork (white background removed).
- Added a dedicated crew-capsule spacecraft icon and spacecraft cluster group; removed the unused generic natural-event cell.
- New designs for drone (MQ-9 style), water-colour anomaly (red droplet) and ice (iceberg).
- Cluster rings recoloured to match icons; icon and count repositioned inside the transparent ring.
- Aircraft icons are top-down and rotate with heading; UFO, satellites and spacecraft do not rotate.
- Fixed legend icons being clipped to 8 px by a generic legend style.
- Renamed the military "Cargo / Transport" label to "Transport".

## 1.0
- Retained the accepted 0.9.1 interface, workspaces and core data features.
- Removed active ports, energy and communications infrastructure layers, imports, diagnostics and acquisition workflows. Deferred cache/import records are preserved.
- Improved approved atlas icon registration by validating the 120 × 288 px atlas, 56 icon cells and non-empty artwork; artwork is cropped to its visible bounds and enlarged with nearest-neighbour rendering without replacing the source atlas.
- Increased cluster icon display scale.
- Canonicalised terrestrial event icon identifiers and removed generic natural-event marker fallback.
- Split high-temperature and low-temperature event markers and cluster sources.
- Mapped spacecraft and unclassified orbital objects to the approved unknown-satellite artwork.
- Updated the application, launcher, health endpoint and package identity to 1.0.

## 0.9.1
See `Docs/Development/CONTEXT_0.9.1_BUILD_REPORT.md`.

## 1.0 — icon legibility correction
- Corrected MapLibre icon pixel ratio so 48 × 48 approved icon images render at 48 CSS pixels, not 24.
- Standardised terrestrial SVG, orbital and fallback icon bases at 48 × 48 CSS pixels.
- Enlarged cluster circles and count labels to accommodate the larger approved icons.
- Browser zoom-level visual acceptance remains pending.
## 1.0 — console resilience correction (28 December 2026)
- CelesTrak specialist-group failures are isolated and reported as structured unavailable results rather than HTTP 502 responses.
- Failed CelesTrak groups enter a five-minute in-process cooldown; previously cached and already loaded orbital records are retained.
- OpenFreeMap interstate-shield styles receive a narrowly scoped correction when the layer filter contains a null numeric operand.

## 1.0 — unified map icon replacement (28 December 2026)
- Replaced the defective low-resolution raster atlas with a 56-category high-resolution outlined pictogram atlas.
- Updated MapLibre registration to crop 120 × 120 cells and downsample with smoothing into 48 × 48 registered images.
- Corrected map legend and layer-control sprite sizing/coordinates and made category icons consistent across controls, individual markers and clusters.
- Added distinct layer-control icons for aircraft classes, military subtypes, orbital subtypes and terrestrial event categories.
- Visual browser acceptance remains pending.

## 1.1 — development
- Restored the previously deferred Ports, Energy Infrastructure and Comms Infrastructure acquisition/rendering paths, using existing bounded OpenStreetMap/Overpass and cache code; UI group order is Energy, Comms, then Transport.
- Added oil and gas pipeline selectors and changed submarine cable line rendering to purple.
- Corrected military aircraft classification for F-5 family fighters and aerial-refuelling tankers; unknown military types remain Unknown.
- Added viewport tile planning for aircraft positions, persistent tile caching, a daily local query budget, provider Retry-After cooldown and public tail-registration lookup.
- Added source-field-only aircraft metadata presentation and operating-country flag rendering when an explicit ISO-2 operating-country code is supplied. Registration country is kept separate; no flag is inferred from registration.
- Added cross-category terrestrial cluster inspection and distinct category-icon offsets for overlapping event clusters.
- Increased currency chart bottom spacing and updated application branding/API version to Context 1.1.
- Windows desktop packaging, final source/licence validation and full Actions validation remain in progress.


## 1.1.1 — corrective development candidate (29 December 2026)
- Renamed Communications Infrastructure to Comms Infrastructure and retained Data Centres only.
- Removed submarine cable routes, cable landing stations, Internet Exchange Points and telecom towers/mobile infrastructure from the active layer and acquisition taxonomy.
- Renamed Transport Infrastructure to Ports and grouped airports/airfields under Air, seaports/harbours under Sea, and land border crossings under Land.
- Moved Aircraft out of persistent Map Controls; added an explicit 250 NM map-centre query control and excluded civil records from general map results. Civil registration lookup is explicit in Asset Finder.
- Updated source, server, Tauri and package version metadata to 1.1.1.
- Remaining 1.1.1 acceptance work and full validation are in progress; no release approval.
