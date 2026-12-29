# Context 1.1.1 — implementation brief

**Status:** Implementation in progress; automated validation and Windows desktop build/upgrade testing are underway. Candidate is not yet user-accepted or released.  
**Branch:** `context-1.1.1-dev`  
**Base:** reviewed Context 1.1 candidate from `context-1.1-dev`.  
**Purpose:** focused corrective iteration based on the user's installed 1.1 observations and the open items in the 1.1 acceptance checklist.

Read first: `CONTEXT_1.1.1_REVIEW_REPORT.md`.

## Scope
Implement the twelve correction groups C111-01 through C111-12 in the review report. This includes:
- Approved Context logo on the splash screen.
- Compact Data Synchronization row and compact one-line panel headers.
- Market Terminal Y-axis title placement.
- Unified composite clusters for overlapping terrestrial event types and co-located orbital objects.
- Installer upgrade-in-place with preservation of local data/profile.
- Hidden Windows console plus a Data-page in-app diagnostics panel.
- Aircraft live-path diagnosis, single-area 250 NM general queries, exact registration lookup and truthful coverage status.
- Infrastructure control/acquisition diagnosis; remove restricted or unreliable communications layers; retain Data Centres as the only current Comms sublayer; rename Transport to Ports with Air, Sea and Land subgroups. Submarine cables and landing stations are removed.
- Consistent approved iconography, zoom-responsive sizing, pointer hover, informative selectable clusters and member-level details for every infrastructure layer.
- A true Save Now local-first acquisition workflow that persists complete available feature metadata across enabled layers, immediately renders cached records on revisits, and reports coverage, freshness, failures and provider limits.
- Remove aircraft from persistent Map Controls and all automatic bulk map acquisition. Add a dedicated Global Activity Map Aircraft control with a hover-only 250 NM radius preview, explicit single-area requests and visible 400-request local allowance accounting.
- Limit general map aircraft results to military and unknown classifications. Move commercial/private aircraft discovery to explicit Asset Finder tail-number lookup and user-initiated tracking.

## Non-goals
- No rewrite, new architecture, paid data provider, external subscription, API key or mandatory account.
- No change to protected `main`.
- No invented global infrastructure or aircraft coverage.
- No unrelated UI redesign or changes to approved logo/icon artwork.

## Required working method
1. Inspect the 1.1.1 branch baseline and current open corrections.
2. Reproduce each reported issue on the 1.1 installed/browser candidate where possible.
3. Write failing regression tests for each reproducible defect.
4. Make small changes in existing architecture.
5. Run Python/Node/static/browser tests and live-provider checks separately.
6. Build Windows installer with GitHub Actions; test upgrade over existing 1.1, app launch, profile/data preservation, terminal suppression, diagnostics panel and uninstall.
7. Verify source ZIP, installer, checksums and validation evidence.
8. Update all 1.1.1 project records.
9. Leave merge, publication, deployment and final-release decisions to the user.

## Important implementation constraints
- General aircraft queries use one explicit 250 NM radius around the map centre; they do not tile or scan the global viewport. General results are limited to military and unknown aircraft. Commercial/private aircraft use the documented `GET /v2/reg/{registration}` endpoint only after an explicit Asset Finder search; opening the finder and hover preview do not query. ADS-B.lol documents 500 requests per IP in a fixed 24-hour window that is not a midnight-UTC reset. Context enforces a persistent rolling 400-request/24h client and server allowance; client timestamps are stored in local storage and server request/cooldown records in SQLite. Do not claim worldwide real-time coverage.
- Retained infrastructure groups are Energy Infrastructure, Comms Infrastructure (Data Centres only) and Ports (Air, Sea, Land). Removed cable routes/landing stations, IXPs and telecom towers must not be reacquired or rendered. Verify the runtime controls and distinguish hidden controls, disabled acquisition, provider failure and genuinely empty results.
- Natural event and orbital composite markers must be true selectable composite objects, not merely nearby independent source clusters.
- The installer must keep the same application identity for upgrade testing unless a documented technical reason requires otherwise. Verify profile/cache/data preservation with the real Windows installer.
