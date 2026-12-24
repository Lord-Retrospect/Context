# Context 0.6.2 — Situation Map corrective build specification

Status: approved; implementation and verification in progress.
Base commit: `7c055c9225453d246d043e4b40c656037b276732`.
Working branch: `context-0.6.2-dev`.
Candidate archive: `Context_0.6.2-validation-candidate.zip`.
Do not merge to `main` until user testing and acceptance.

## Version identity (release-blocking)
- `Source/App/VERSION.txt` exactly `0.6.2`.
- Browser tab title: `Context 0.6.2 — OSINT`.
- Sidebar: `CONTEXT 0.6.2`.
- Workflow, archive, report and checksum all identify 0.6.2.

## Scope and invariants
- Situation Map only. Domain Query, Commodities, Currency, Statistics and News remain unchanged except regression testing.
- Preserve origin `http://127.0.0.1:8787`, Edge profile, IndexedDB `context-local-cache-v1` / `datasets`, geographic/raster caches, local data and preferences.
- No blanket cache clearing, full-world sync, infrastructure UI or infrastructure acquisition.
- Respect provider terms, attribution, cache directives, expiry, quotas and request limits.

## Map resources
- Styles: Dark, Standard, Bright, Light, Fiord, 3D buildings, Topographical. Confirm actual endpoints. 3D buildings must use a valid base style plus extrusion, not a presumed `/styles/3d` resource.
- Overlays: NASA GIBS satellite imagery, GEBCO bathymetry/elevation, terrain shading. Globe is a projection mode, not a tile overlay.
- Cache style JSON and eligible dependencies (vector tiles, glyphs, sprites); preserve old valid cache records.
- Sync Now reports progress, downloaded/reused/failed/deferred resources and completion. No invented percentages.
- Prepare only current viewport and adjacent zooms; disclose resource caps and failures.

## Map lifecycle
- Serialise style transitions; do not call setStyle while a previous transition is pending.
- Restore sources, layers, icons, clusters, overlays, handlers and language after style load without duplicate bindings.
- Preserve camera, projection, visibility, colours and preferences.
- Hillshade and 3D terrain use separate source IDs.

## Event clusters
- Cluster click shows aggregate-only summary: total, category breakdown, geographic spread, magnitude/severity/time only where data exists.
- No individual records, article links or cards in event cluster popups.
- Individual event selection retains event summary and relevant reporting links; state clearly when related reporting is unavailable.

## Visibility controls
- Operational tools and Event reports each have group and individual subwindow toggles.
- Group supports all-on/all-off/mixed state. Store group visibility separately from child preferences so group toggling does not erase individual choices.
- Persist settings.

## Aircraft tracking
- Refresh only while aircraft layer is enabled, querying current bounded map-centre area.
- Bounded cadence, exponential retry backoff and visible freshness/failure status.
- Silent refresh must not clear the list or steal focus; camera follows only a user-tracked aircraft.

## Verification
- JavaScript syntax, Python compile, existing unit and satellite tests, Edge/Chromium browser tests, targeted map tests, cache-preservation checks, live-provider checks separately, ZIP integrity and SHA-256.
- Report failures and unverified items honestly. CI is not manual user acceptance.
