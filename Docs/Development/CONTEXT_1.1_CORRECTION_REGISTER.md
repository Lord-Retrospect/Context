# Context 1.1.1 — correction and implementation register

**Branch:** `context-1.1.1-dev`  
**Baseline:** Context 1.0 release `v1.0`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.  
**Status:** 1.1.1 implementation and validation in progress. No 1.1.1 acceptance or release claim is made.

| ID | Requirement / correction | Implementation and evidence | Verification state |
|---|---|---|---|
| C11-001 | Preserve Context 1.0 architecture, features and approved assets | Verified 1.0 release archive bootstrapped into `Source/App`; incremental changes only. | Baseline archive hash, extraction and inventory verified. Python/Node/browser regression suites pass; user regression still required. |
| C11-002 | Energy, communications and transport hierarchy | Requested subgroups and layer keys present; transmission lines removed. | Static Node tests pass; UI browser startup passes. |
| C11-003 | Airports and airfields | OSM plus OurAirports public-domain CSV; deduplication and source metadata. | Live OurAirports query passed: 52 records in London-area test box, Heathrow present. |
| C11-004 | Seaports, harbours and border crossings | Explicit OSM port/harbour and border-control queries. | Earlier Overpass smoke run returned 2 ports and 11 border crossings in selected test boxes. Not a global coverage claim. |
| C11-005 | Pipelines and energy facilities | OSM geometry; pipeline status styling; storage resource metadata. | Earlier Overpass sample returned 133 gas pipeline elements and 103 storage elements in selected German test box; static tests pass. |
| C11-006 | Submarine cables and communications assets | OSM submarine way geometry, cable landing stations, IXPs, data centres and towers; no logical AS substitution or synthetic routes. | Static tests pass. Earlier sample returned 9 data centres but zero cables, landing stations and IXPs in their selected boxes. Latest run `52454805342` returned Overpass HTTP 200 with 266 elements in selected boxes; an earlier run `52451798507` was blocked by hosted-runner network unavailability. Coverage gaps remain. |
| C11-007 | Free/open source policy and licensing | OSM ODbL metadata and OurAirports public-domain source; PeeringDB/ADS-B.fi removed; GEM/IEA not imported. | Source assessment documented. GEM solar mixed licence explicitly recorded; no commercial-use assumption. |
| C11-008 | Natural-event composite clusters | Nearby natural event categories rendered as composite icon groups; conflict and manmade event groups excluded; individual record list retained. | Node regression and Chromium/Edge browser acceptance pass for map startup, cluster layers and zoom fixtures. Full live multi-event record review remains user test. |
| C11-009 | Full visible-map aircraft coverage | Viewport planner tiles the visible bounds; cache reuse, pan/zoom refresh and partial-coverage messaging. | Chromium/Edge viewport planner tests pass for local and global bounds, including more than 100 global tiles. ADS-B live provider was not tested in the current run; provider limits remain. |
| C11-010 | Tail-number search | Search restricted to live aircraft records returned for visible map bounds; no unverified registration endpoint or global registry claim. | Node/source regression tests pass. Global tail-number coverage remains unavailable. |
| C11-011 | F-5 and Stratotanker classification | F-5 fighter type codes; KC-135/K35R/K35E aerial-refuelling role; existing military-other marker class; unknown remains unknown. | Aircraft classification regression tests pass. Role wording distinguishes aerial refuelling from Special Mission. |
| C11-012 | Aircraft details, confidence and flags | Source fields and confidence states retained; operating country separate from registration country; flag only for explicit operating-country code. | Node/source regression tests pass. Live operator-country completeness not established. |
| C11-013 | Dropdown ordering | Measurable options shortest-to-longest; logical group hierarchy. | Static regression tests pass. |
| C11-014 | Currency chart X-axis spacing | Chart height/bottom margin and title offset adjusted without changing data/scaling. | Python regression and browser acceptance suite pass. |
| C11-015 | Data sync ETA and payload size | Existing estimator shows estimated payload/time and downloaded/reused/failed counts. | Static/browser regression suite passes; estimates are not guaranteed actual durations. |
| C11-016 | Standalone Windows desktop application | Tauri 2 window and Python sidecar; stable loopback origin, single-instance guard, authenticated graceful shutdown and diagnostics. | Windows build and hosted lifecycle smoke test pass. User's own Windows environment remains untested. |
| C11-017 | Desktop profile/data continuity | Export/import for localStorage and JSON-compatible IndexedDB entries; binary payloads excluded; WebView2 profile persists per user. | Source-level tests pass. Full migration of user's existing browser profile remains untested. |
| C11-018 | Windows installer and shortcut | NSIS installer/uninstaller, WebView2 configuration and desktop shortcut. | Windows runner installed, launched, health-checked and uninstalled app; shortcut creation/removal passed. |
| C11-019 | Build, package, checksum and evidence | Linux source ZIP and Windows installer/executable/package ZIP generated. | Linux ZIP integrity and SHA verified; Windows artifact downloaded, all three SHA checks matched, inner ZIP integrity passed. Artifact IDs and run IDs in candidate manifest. |
| C11-020 | Release control | All work remains on `context-1.1-dev`; `main` remains at 1.0. | Protected. User acceptance and release approval still required. |

## Outstanding limitations / blockers

1. No global tail-number registry is integrated; live aircraft coverage depends on ADS-B.lol receiver coverage and provider request limits.
2. ADS-B.lol live-provider retrieval was not included in the latest Actions smoke test.
3. OSM infrastructure coverage is uneven. Cable, landing-station and IXP counts were zero in selected smoke-test boxes; further open sources may be needed.
4. GEM and IEA GIS remain unintegrated pending dataset-specific licence and coverage checks.
5. Browser-to-desktop profile migration has not been tested against the user's existing browser profile.
6. The hosted Windows installer/lifecycle tests do not constitute user acceptance on the user's machine.
7. User acceptance is pending.

## Release authority

Do not merge to `main`, publish a GitHub Release, deploy or designate a final release without explicit user approval.

## Context 1.1.1 user-approved layer changes

- **Comms Infrastructure:** Data Centres only. Submarine cable routes, cable landing stations, IXPs and telecom towers/mobile infrastructure are removed from the active layer and acquisition taxonomy.
- **Ports:** renamed from Transport Infrastructure, with Air (airports and airfields), Sea (seaports and harbours) and Land (land border crossings).
- **Energy Infrastructure:** retained under the approved Renewable, Non-renewable and Energy Transfer/Support hierarchy.
- Existing cache records are not destructively deleted where they are shared with another supported feature.
- Source and regression tests updated; full Actions, browser, provider and Windows packaging validation remains pending.


## Context 1.1.1 — correction and validation status (29 December 2026)

### Resolved in the validated candidate
- Corrected the desktop source-test harness to inspect the existing Rust source variable and to recognise the application's escaped 1.1.1 health-response formats.
- Corrected the approved map icon register count from 56 to 53 retained icons after removing submarine cable, cable landing station and telecom tower categories. Updated runtime validation and Python/Node/browser assertions to use the retained count. The 56-cell source atlas remains intact; only 53 retained entries are registered.
- Added browser-side diagnostics around composite cluster source inspection and replaced a fixed 1.4-second wait with a bounded wait for the required cluster features, accommodating Edge's slower source processing.
- Chromium and Edge both registered all 53 retained icons and passed the natural-event/orbital/conflict composite data checks.
- The 1.1.1 Windows installer successfully upgraded a seeded Context 1.1 installation in place on the hosted Windows runner, preserving seeded application data, WebView2 profile and SQLite state; it reused the original executable path and passed health, owned-server shutdown, port-conflict and unrelated-process checks.

### Remaining evidence gaps
- See `CONTEXT_1.1.1_ACCEPTANCE_CRITERIA.md` for the individual criteria that remain unchecked. In particular, full click-through/zoom-separation interaction, end-to-end offline cache persistence, responsive layout measurement and user-machine acceptance are not claimed complete.
- User acceptance remains pending; do not merge, publish or release without separate approval.
