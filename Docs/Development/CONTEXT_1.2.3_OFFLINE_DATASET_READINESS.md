# Context 1.2.3 — offline dataset readiness

## Planning limit

The user has approved approximately **9 GB** as the acceptable selected PBF payload. The implementation enforces a hard limit of 9,000,000,000 bytes for the sum of selected regional extracts.

This is a compressed download limit, not a guarantee that the final SQLite/RTree database will fit in the same space. Temporary PyOsmium location indexing and final database growth must be measured separately.

## Unified inventory currently implemented

The Offline Data Manager inventories:

- OpenStreetMap infrastructure global SQLite database and regional acquisition state.
- OurAirports airport CSV cache.
- EIA daily commodity cache.
- UCDP candidate conflict cache.
- OWID CO2 CSV cache.
- NASA EONET natural-event cache.
- CelesTrak OMM JSON cache directory.
- Historical Empire detail cache directory.
- Spaceport entity-logo cache directory.
- Browser IndexedDB infrastructure cache records.
- Browser IndexedDB basemap/vector/terrain/overlay tile records.
- Live-only feeds such as weather, currencies, news and aircraft are explicitly identified as not being complete offline archives.

Selective source refresh currently exists for supported EIA, UCDP, EONET and CelesTrak endpoints. OurAirports and OWID cache refresh remain source/workspace-dependent; Empire detail and Spaceport logo caches are populated per entity lookup. The manager must not imply that every dataset has a universal bulk download action.

## PBF acquisition

- Geofabrik top-level non-overlapping regional extracts.
- Catalogue metadata checks are bounded to four concurrent workers.
- Index, HEAD-size and MD5 requests use bounded retry/backoff.
- Unknown sizes block acquisition.
- User selection and confirmation required.
- 9,000,000,000-byte selected payload ceiling enforced in browser and server.
- Resumable Range downloads.
- Content-Range validation.
- Provider MD5 verification when available and local SHA-256.
- PyOsmium streaming import.
- SQLite/RTree storage and regional dataset ownership.
- Safe snapshot pruning after successful refresh.
- Visible progress bar shows total, downloaded, remaining size, transfer phase and measured-rate ETA.
- Import/index phases are distinct from transfer progress.

## Outstanding work

1. Implement and test provider-supported regional incremental replication. Current behaviour is checksum-aware snapshot replacement, not change-file application.
2. Perform a small regional PBF download/import sample and measure compressed size, temporary index peak, final database/RTree growth and duration.
3. Complete safe refresh adapters for persistent source caches without generic endpoints.
4. Verify actual cache ages and refresh results in the 1.2.3 browser and Windows builds.
5. Do not begin a full-world PBF acquisition as part of CI.
