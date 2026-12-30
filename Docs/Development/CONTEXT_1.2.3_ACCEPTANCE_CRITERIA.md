# Context 1.2.3 — acceptance criteria

All criteria require test evidence. Source edits alone do not satisfy acceptance.

## A. Infrastructure visibility

For each of Ports (Airports, Seaports, Land Border Crossings, Spaceports) and Energy Infrastructure (at minimum Solar and Pipelines):

1. Load or restore cached features.
2. Enable the layer and verify its MapLibre layers become visible.
3. Deselect it and verify every associated individual, line, fill, cluster, count, icon, neutral and logo layer is hidden.
4. Reselect it and verify the same cached features return without duplication.
5. Load another infrastructure category and hide only one category; the others remain visible.
6. Repeat after application restart with cached records.
7. Verify a late provider response cannot make a deselected layer visible.

## B. Map interactions and visual consistency

- Hover over individual and clustered infrastructure features; cursor changes to pointer.
- Click individual features and clusters; detailed information opens.
- Spaceport neutral markers and verified entity-logo markers remain interactive.
- Infrastructure individual icon-size expression equals the established event/asset individual expression.
- Infrastructure cluster icon-size expression equals the established cluster expression.
- Cluster ring colour matches its approved category/icon palette; count remains visible.
- Screenshots at multiple zoom levels show comparable icon scale and weight.

## C. Ports source coverage

- Airports and Airfields: live source returns records where available; features render.
- Seaports and Harbours: live source returns records where available; features render.
- Land Border Crossings: source query and classification return records where available; features render.
- Spaceports: OSM spaceport records and verified entity metadata/logo paths are checked; features render where records exist.
- A missing provider record is reported as source coverage absence, not silently treated as a rendering success.

## D. Empire overlays

- Empire workspace loads the local generated relation register when present.
- The filter includes only registered Empire relations and applies historical start/end date conditions.
- Both Polygon and MultiPolygon boundaries are supported.
- Live browser test checks years 1066, 1500, 1980 and 1991.
- At minimum, 1980, 1991 and one earlier tested period must show distinct visible boundaries in the bounded test viewport.
- Test records unique OSM IDs separately from raw tile render instances.
- If a historical period has no dated source data, record that explicitly.
- No page errors or automatic bulk infrastructure downloads occur.

## E. Portable application

- Launching the portable package starts the bundled server.
- The launcher waits for the exact 1.2.3 health response.
- It invokes the default browser automatically; no manual terminal URL action is required.
- The portable data directory is used and existing data is preserved.
- The server shuts down cleanly when the portable process is closed.
- Distinguish CI invocation evidence from user-visible browser acceptance.

## F. Situation Map layout

- No redundant Global Awareness Situation Map heading block.
- Updated timestamp is displayed on the left side of the map window header.
- No duplicate Global Activity Map heading.
- Map Configuration is inside the map stage.
- Collapse turns it into a small floating square; expand restores the panel.
- Sidebar and Map Configuration can be collapsed independently.
- All four layout combinations work.
- In the fully collapsed state the map occupies the majority of the workspace and remains interactive.

## G. Duplicate headings

- Map: keep Interactive Geographic View; remove Global Activity Map.
- Map Configuration: keep gold heading; remove Map Controls.
- Local Data Cache: keep Local Data Cache; remove Data Synchronization.
- Asset Discovery: use Non-Terrestrial Asset Finder as the gold heading; remove the white duplicate.
- Weather Search: remove redundant white Weather Search.
- Conflict Monitoring: remove white Conflict Records.
- Do not remove functional controls, status information or useful descriptions.

## H. Offline Data Manager

- Inventory server-side and browser IndexedDB caches.
- Display dataset/provider, status, stored size and last-update age where known.
- Distinguish live-only feeds from persistent offline datasets.
- Selective refresh runs only for supported source adapters.
- Refresh progress identifies completed/remaining source tasks and estimated time.
- Large OSM acquisition remains explicit and separately confirmed.
- The selected PBF payload must not exceed 9,000,000,000 bytes.
- The server independently enforces the same limit.
- Unknown catalogue sizes block acquisition until measured.
- Disk preflight accounts for available space and current limitations in temporary/final database estimates.
- PBF progress displays total, downloaded, remaining size, transfer speed and remaining time.
- Download, verification, indexing and database import are separate phases.
- Failed updates preserve existing usable cache data where supported.

## I. Optimisations

- Geofabrik metadata probes use no more than four concurrent workers.
- Retry attempts are bounded and back off.
- Partial/unavailable catalogue responses are reported accurately.
- Cache freshness is based on actual timestamps.
- Incremental replication is not claimed until implemented and tested.
- A small regional PBF sample must measure compressed download, temporary index peak, final SQLite/RTree growth and import duration before any full-world acquisition.

## J. Validation and release

- Python compilation and all unit/regression tests pass.
- JavaScript syntax and Node regression tests pass.
- Chromium and Edge browser acceptance pass.
- Live provider checks are reported individually, including unavailable providers.
- Windows installer and portable package build and pass lifecycle checks.
- ZIP integrity, required files and SHA-256 checksums are verified.
- No PBF dataset is bundled.
- User acceptance remains pending until the user tests the candidate.
- No protected merge, publication, deployment or final-release designation without explicit approval.
