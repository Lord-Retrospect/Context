# Context 1.3.1 — approved implementation mandate

**Repository:** Lord-Retrospect/Context (public)  
**Base branch:** context-1.3-dev  
**Development branch:** context-1.3.1-dev  
**Base commit:** f85d866cd0bcc888e51b3f36898ec1de16bfcefa  
**Target:** Context 1.3.1 development candidate.  
**Authority:** User approved implementation, testing and candidate build on 2 January 2027. No merge to main, publication, deployment or final-release designation is authorised.

## Objectives
Continue the accepted 1.3 source baseline. Preserve architecture, approved icon assets, map hierarchy/classifications, existing cache records, naval provenance, pipeline lifecycle semantics, event geometry corrections, and unified configured-record icon zoom expressions. Do not simplify previously accepted classifications.

## Approved scope

### Acquisition and offline data
1. Sidebar label is **Data**; Situation Map shortcut remains **Offline Data Manager**.
2. Before downloads start, remeasure free disk space and verify capacity for the largest packet's download/extraction/import working set plus safety reserve. Block if insufficient or any required packet size is unknown. Repeat immediately before starting and before each packet. Explain that cumulative packet payload is sequential rather than simultaneous disk use when each packet is deleted after successful import. Disclose unmeasured final database growth; never present it as measured.
3. Provide visible Stop in addition to Pause and Cancel Pending. Stop must interrupt active transfer at a safe boundary, retain completed datasets, preserve resumable partial transfers where supported, and report stopped/paused accurately.
4. Allow package deletion in the same Data manager. Delete only the selected dataset's ownership links and orphaned records; preserve features shared with other packages. Retain provenance/history where appropriate, checkpoint SQLite and reclaim database storage safely. Protect packages during acquisition.
5. Improve per-package size visibility, cache measurements, status, source freshness, last successful update and storage accounting. Never invent unpublished sizes.
6. Represent offline acquisition at three geographical levels: Level 1 global overview/lightweight summaries; Level 2 regional/continental datasets; Level 3 local/high-detail datasets. Make levels visible in the offline catalogue and explain coverage/source limits.
7. Improve global/regional/local map rendering: cache-first display; prioritise visible areas then neighbouring tiles; distinguish absent, unavailable, not acquired, queued, stale and filtered data; retain records when viewport changes. Do not launch uncontrolled world-scale Overpass queries.
8. Diagnose snapshot refresh stalls. Provide current task, last-progress timestamp, timeout/retry state, stop/cancel and recovery. Do not leave progress indefinitely without explanation.
9. Provide packet search, individual selection, measured sizes, deselection and recalculated preflight; preserve completed packet reuse and non-overlap rules.

### Situation Map and counters
10. Replace the fixed metric strip with eight default counters in two rows of four on wide layouts, between Non-terrestrial Asset Finder and Weather Search: Conflict Records; Naval Warfare Assets; Space Stations; Satellites; Renewable electricity generation (kWh); Non-renewable electricity generation (kWh); Electricity consumption (kWh); Estimated remaining proven oil reserves (barrels).
11. Counters support add, edit, remove, persistent configuration, searchable dataset selection and values from the complete registered Statistics and Map Controls catalogue. Picker is searchable, approximately four visible rows with scrolling. Unknown/unavailable values are labelled honestly with units, source and observation date. Annual values are never represented as real-time.
12. Remove the redundant Event Reports widget from Situation Map. Keep conflict and terrestrial layers and details.
13. Events page groups: All Events, Terrestrial Events, Conflict Records, Weather Alerts and any other registered article/report group. Retain terrestrial event-type filtering as secondary. Do not mix incidents and journalism without labels.

### Empire
14. Default timeline to current calendar year dynamically; preserve historical navigation. Current-year default does not imply current-year boundary coverage. Show source coverage/freshness honestly.

### Aircraft
15. Display request allowance and reset countdown before Aircraft query. Keep conservative request budget. Distinguish zero results, provider errors, cache hits, rate limits and receiver coverage. Report query radius and provider timestamps.

### UI
16. Add persistent 80–125% interface zoom in 5% increments. Interface zoom must not alter geographical map zoom or icon scaling.
17. Replace map-overlay collapsing chevrons, including Map Controls and quality-information overlay where present, with the exact approved Context logo asset (/assets/context-logo-outline.png). Preserve accessible names and toggle state.

### Map and data integrity
18. Reconcile individual and cluster icon zoom across every applicable layer using the accepted configured-records expressions as reference. No independent per-layer size curves. Preserve approved icon assets, individual/cluster composition, naval class icon rules and pin/filter behaviour.
19. Diagnose every layer's acquisition, geography, cache, freshness, rendering and selection behaviour. Specifically verify pipelines (real line geometry; green only explicitly operational, orange explicitly inactive/damaged/construction, neutral unknown; details on selection), terrestrial-event placement, naval last-known positions and global infrastructure coverage.
20. Keep public/free/open-data requirements; no paid APIs, credentials or subscriptions.

## Acceptance and validation
- Python compileall and full unittest discovery.
- JavaScript syntax checks and all Node regression suites, including new 1.3.1 regressions and inherited 1.2.3.x/1.3 tests.
- Chromium browser acceptance and visual checks at map zoom levels 2, 6, 10 and 14; responsive layout and interface zoom.
- Backend tests for insufficient disk, changed disk between plan/start, unknown packet sizes, safe stop, resume, package deletion, shared-feature preservation and database reclamation.
- Browser tests for counter configuration, eight defaults, Events groups, removal of map Event Reports, Empire current-year default and logo toggles.
- Bounded live-provider checks separately reported; mocks do not prove live-provider operation. No global download in CI.
- Windows desktop installer and portable package; verify version identity, launch/health, upgrade/data preservation, ZIP integrity, SHA-256 and retained artefacts.
- Record Actions run IDs, logs, artefacts, checksums, outcomes and limitations. User acceptance remains pending until user testing.
