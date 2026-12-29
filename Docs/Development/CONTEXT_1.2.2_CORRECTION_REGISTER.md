# Context 1.2.2 — Correction Register

**Branch:** `context-1.2.2-dev`  
**Baseline:** `93df38eb6211ab11311bce658d9c39acfdc09f7d`  
**User acceptance:** pending  
**Full-world data acquisition:** not started.

| ID | Issue / requirement | Planned or implemented correction | Status / evidence |
|---|---|---|---|
| C122-001 | Empire overlays intermittently disappear during timeline navigation | Reproduce in browser; inspect OHM vector tiles, cache revalidation, source-layer, date filter and event sequencing; fix and add behavioural coverage. | Open; schema probe only, actual overlay defect not yet reproduced in browser. |
| C122-002 | Context needs persistent infrastructure datasets rather than repeated viewport waits | Add Geofabrik regional PBF catalogue and explicit regional bulk acquisition into SQLite. | Implemented in source; validation pending. |
| C122-003 | Large downloads must be controlled and resumable | Explicit confirmation, measured PBF sizes, disk check, resumable partial transfers, per-region progress and pause. | Implemented in source; validation pending. |
| C122-004 | Imported datasets need safe refresh and deletion handling | Record regional feature ownership; only prune stale features after a complete successful snapshot; preserve features owned by overlapping extracts. | Implemented in source; unit tests added, validation pending. |
| C122-005 | Bulk data must be queryable without loading entire PBF/GeoJSON into memory | PyOsmium streaming parser, disk-backed sparse location index, bounded feature batches and SQLite spatial index. | Implemented in source; PyOsmium packaging and real regional import remain unverified. |
| C122-006 | Offline readiness must not be overstated | Distinguish static OSM infrastructure from historical, live and short-lived feeds; record source freshness and remaining adapters. | Documentation in progress; source-by-source readiness still open. |
| C122-007 | Version labels and package metadata must agree | Advance browser/server/profile/Tauri/installer metadata and dedicated 1.2.2 workflows. | Implemented in source; CI validation pending. |
| C122-008 | Build must retain the 1.2.1 corrections | Run Python, Node, Chromium, Edge, live-provider, Windows build, upgrade and archive checks. | Pending Actions results. |

## Known storage limitation

The PBF download payload is only one part of the disk requirement. PyOsmium's sparse location index and the final SQLite/RTree database may require substantial additional storage. The catalogue currently reports those two values as not measured. Do not describe the payload size as the total required disk space.

## Data coverage limitation

Geofabrik OSM PBF extracts populate only the approved infrastructure layers represented in the OSM tag register. They do not bulk-download aircraft positions, orbital observations, news, weather, market prices, all conflict/event history or the complete OHM historical map. Those sources require separate cache and acquisition strategies, with licensing and freshness recorded.

## Validation evidence

- Automated source and browser tests: pending 1.2.2 Actions.
- Geofabrik catalogue/HTTP metadata smoke: pending.
- Actual PBF download and import: not run.
- Actual Empire timeline browser reproduction: pending.
- Windows installer and portable build: pending.
- User acceptance: pending.
