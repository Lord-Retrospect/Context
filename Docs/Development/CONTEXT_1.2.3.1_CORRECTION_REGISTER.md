# Context 1.2.3.1 — correction register

**Branch:** `context-1.2.3.1-dev`  
**Status:** Corrective development in progress; no release approval.  
**Approval:** User approved all corrections in the 1.2.3.1 diagnostic report and the additional version-label and Sync Now requirements.

| ID | Correction | Priority | Status |
|---|---|---:|---|
| 1231-01 | Global Energy Infrastructure acquisition and geographic coverage | Critical | Not started |
| 1231-02 | Global Ports acquisition and geographic coverage | Critical | Not started |
| 1231-03 | Standardise zoom-dependent icon sizing across all layers | Critical | Not started |
| 1231-04 | Correct cluster icon/ring proportions, colour and count legibility | Critical | Not started |
| 1231-05 | Complete and expose the Unified Offline Data Manager | Critical | In progress — existing 9 GB selected-PBF acquisition and source inventory confirmed; direct navigation added; unified acquisition and validation remain outstanding |
| 1231-06 | Diagnose Spaceport acquisition, classification, filtering and rendering | Critical | Not started |
| 1231-07 | Add Spaceports rocket icon and verified operator/controller identification | Normal | Not started |
| 1231-08 | Correct Empire BCE date handling and details API ID convention | Critical | Not started |
| 1231-09 | Correct Empire timeline race conditions and overlay persistence | Critical | Not started |
| 1231-10 | Improve Empire boundary visibility and contrast | High | Not started |
| 1231-11 | Centre the Map Controls chevron without changing control dimensions | Low | Not started |
| 1231-12 | Correct MapLibre road-shield null/type filters without suppressing rendering | Normal | Not started |
| 1231-13 | Route Nominatim reverse-geocoding through the local backend with policy-compliant caching/throttling | Normal | Not started |
| 1231-14 | Align visible, server, launcher, Tauri and packaged version identity to 1.2.3.1 | Critical | Implemented in source; CI pending |
| 1231-15 | Show each Sync Now task in grey while pending and green when complete, with per-item completion time | High | Implemented in source; CI pending |
| 1231-16 | Make Offline Data Manager directly discoverable from Local Data Cache and navigation | High | Implemented in source; CI pending |

## Offline acquisition constraints

- The approved selected regional PBF payload ceiling remains **9,000,000,000 bytes (9 GB)**.
- The nine top-level Geofabrik extracts were previously measured at approximately **91.0 GB combined**. They cannot all be selected under the 9 GB cap.
- The PBF download estimate excludes temporary PyOsmium location-index space and final SQLite/RTree growth. Those remain unmeasured pending a representative regional import.
- Source-specific snapshot refreshes and live-only feeds must be clearly distinguished. The manager must not imply that every live feed is a complete offline archive.
- CI must not download or import a full regional/world PBF.

## Acceptance criteria

1. Browser UI, health endpoint, startup banner, launcher, VERSION.txt and archive identify the candidate as exactly 1.2.3.1. Tauri/Cargo retain valid SemVer package version 1.2.3 because Cargo rejects a four-component numeric version; this must not be used as the visible application label.
2. Sync Now shows all 11 task names before execution; pending items are grey, running items are visibly distinct, successful items turn green with completion times, skipped items remain grey and failures are clearly marked.
3. Offline Data Manager is reachable directly from Local Data Cache and the Offline Data navigation item.
4. Bulk acquisition exposes preflight, catalogue, selection, the 9 GB selected-payload ceiling, explicit confirmation, total/downloaded/remaining size, transfer rate, ETA, processing phase and pause status.
5. All 13 approved corrections are implemented and tested; tests distinguish automated, live-provider, browser and user-acceptance evidence.
6. No release, merge to protected branch or deployment occurs without separate approval.
