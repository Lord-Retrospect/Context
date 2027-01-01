# Context 1.2.3.3 — local OSINT application

**Status:** Development candidate. Automated validation and user acceptance are pending. Not a final release.  
**Exact application version:** **1.2.3.3**  
**Local browser origin:** http://127.0.0.1:8787  
**Windows desktop identity:** com.context.osint (preserved for in-place upgrade compatibility).  
**Application and shortcut name:** **Context**.

## 1.2.3.3 corrective development scope

- Consolidates persistent source caches and browser IndexedDB records in the Offline Data Manager, with selective refresh for supported source snapshots.
- Keeps large Geofabrik/OpenStreetMap regional acquisition explicit, shows a live progress bar, total/downloaded/remaining payload size and an ETA based on observed transfer speed.
- Applies a 9 GB maximum selected PBF payload at both the interface and server boundary; local temporary and final storage preflight remains mandatory.
- Corrects infrastructure visibility state on deselection/reselection, including late provider responses and cached features.
- Adds shared infrastructure hover detection and reuses the established detailed feature/cluster popups, including spaceport logo markers.
- Applies a shared map icon scale and category-specific cluster-ring palette.
- Loads the sourced Empire relation register in the build when available and uses it to filter dated OpenHistoricalMap vector-tile boundaries, with a fallback when the register is unavailable.
- Reclaims Situation Map space, moves the update timestamp into the map-window header, makes Map Configuration a floating collapsible overlay and makes the map the full-width dashboard widget.
- Removes the specified duplicate window headings.
- Corrects the portable launcher's full-version health check so it opens the default browser only after Context 1.2.3 is ready.

These are implementation changes awaiting the 1.2.3.3 validation workflows. A successful build does not by itself prove live provider availability or user acceptance.

## Primary workspaces

1. Situation Map
2. Domain Query
3. Commodities
4. Currency
5. Statistics
6. Empire
7. Events
8. News
9. Data

## Map Controls — approved order

1. **Data Centres** — standalone layer.
2. **Conflict Records** — standalone layer.
3. **Energy Infrastructure** — Renewable; Non-renewable; Energy Transfer/Support.
4. **Terrestrial Events** — preserve the existing event taxonomy.
5. **Orbital Objects** — Space Stations; Spacecraft; Satellites, preserving every existing satellite subgroup.
6. **Ports** — Airports and Airfields; Seaports and Harbours; Land Border Crossings; Spaceports.

Submarine cable routes, cable landing stations, Internet Exchange Points, telecom towers/mobile infrastructure and power transmission lines are excluded.

## Infrastructure sources and geometry

- Basemap styles use public OpenFreeMap vector tiles with OpenMapTiles/OpenStreetMap attribution; no API key is configured.
- OpenStreetMap features are subject to ODbL attribution/share-alike obligations and public Overpass instance policies.
- OurAirports airport/airfield CSV data is public domain.
- Historical boundaries use OpenHistoricalMap vector tiles; the terrain overlay is modern reference terrain, not historical terrain.
- Tag coverage includes nodes, closed ways and relation geometries; point, line and polygon geometry is preserved.
- OSM source coverage is uneven. Missing features do not prove that an asset does not exist.
- Source tags, ownership/operator fields, lifecycle states and provenance are retained where present.
- No inferred route geometry or unverified facility relationship is presented as fact.

## Global infrastructure bulk acquisition

The Data workspace now includes a controlled Geofabrik regional OSM PBF acquisition manager.

- Refresh the catalogue and inspect measured regional payload sizes and available disk space.
- Select one or more top-level, non-overlapping regional extracts, or select all.
- Review the disk warning and explicitly confirm before starting. Opening Data or running preflight does not start a download.
- Transfers support HTTP Range resume where the provider permits it, optional provider MD5 verification and local SHA-256 recording.
- PyOsmium streams OSM objects using disk-backed sparse node-location storage and bounded feature batches into the persistent SQLite/RTree cache.
- Regional feature ownership prevents overlapping extracts from deleting shared records; stale records are pruned only after a successful snapshot.
- Progress, current extract, bytes, import counts, pause and failure state are exposed in the Data workspace.

One successful live catalogue measurement found nine regional extracts totalling **91.0 GB of compressed PBF payload**. This is not the full disk requirement: temporary location-index and final SQLite/RTree growth remain unmeasured until a representative regional import is benchmarked. Recheck the catalogue immediately before acquisition. No PBF was downloaded in CI or bundled in the desktop package.

**Scope limitation:** the bulk manager covers approved OSM infrastructure layers only; it does not bulk-download every Context source. Source-specific refresh actions and live-only feeds remain distinct. The selected regional PBF payload is capped at 9,000,000,000 bytes. The nine top-level catalogue extracts previously measured about 91.0 GB in aggregate, so they cannot all be selected within one operation. Temporary location-index and final SQLite/RTree growth remain unmeasured. See Docs/Development/CONTEXT_1.2.2_OFFLINE_DATASET_READINESS.md for existing persistent caches, live feeds and remaining offline work.

## Empire workspace

- The workspace is named **Empire** and remains between Statistics and Events.
- Timeline defaults to **1991** and supports the documented historical range.
- OpenHistoricalMap administrative boundary tiles are filtered by recorded effective dates.
- The map uses modern Mapzen Terrarium DEM hillshade as a clearly identified terrain reference.
- Live Chromium validation retrieved real OHM boundary tiles and rendered three distinct dated boundary polygons before and after repeated timeline scrubbing (four raw tile render instances were deduplicated by OSM ID).
- Selected boundary metadata, historical summaries and heraldry remain source-, date- and licence-qualified.
- A successful browser smoke test does not establish complete historical coverage or user acceptance.

## Aircraft retrieval

Aircraft are not a persistent Map Controls layer and are not acquired automatically on startup, map movement or Save Now. The dedicated Aircraft map control issues one explicit 250-nautical-mile query around the map centre. General map results include military and unknown classifications only. Commercial/private aircraft discovery remains explicit through Asset Finder registration/tail-number lookup and user-initiated tracking. Context's local daily request allowance is 400; it is not a provider-guaranteed quota.

## Desktop and portable distributions

- Windows installer supports clean installation and in-place upgrade while preserving the application identity and user data.
- The Windows portable browser ZIP contains START.bat, a bundled server executable and application resources; it does not require separately installed Python.
- Installed desktop mode keeps the server console hidden and manages only its own server process.
- PyOsmium and the bulk-acquisition module are included in the Windows packaging inputs.
- No PBF datasets are bundled.

## Release control

A successful build or automated test run is not user acceptance. Do not merge to main, publish a GitHub Release, deploy or designate 1.2.2 as final without explicit user approval.
