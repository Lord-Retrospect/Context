# Context --- Current State and Source Baseline

**As of:** 26 December 2026\
**Current development candidate:** 0.8.8 (validation in progress)\
**Latest validated baseline:** 0.8.7 (validation candidate; user acceptance pending)\
**Next milestone:** 0.8.7 development validation and user acceptance

## Current development snapshot — 26 December 2026

- Repository: `Lord-Retrospect/Context`.
- Active branch: `context-0.8.1-dev`.
- Candidate commit: `a153a4eb106c26c38fb61750b14ac75dd6311162`.
- GitHub Actions run: [51932856406](https://github.com/Lord-Retrospect/Context/actions/runs/51932856406).
- Validation candidate: `Context_0.8.1-validation-candidate.zip`; SHA-256 `e947eebabacc6aac45ea4e7bd0fa41acb266a65f6f9bb4fc234d6910ad1de170`.
- Microsoft Edge, Chromium, JavaScript/Python syntax, Python regression, satellite OMM/SGP4 and package-integrity checks passed.
- Live map-provider smoke checks: 15 passed, 0 failed. NASA DescribeDomains returned seven available VIIRS dates in the queried 60-day window, latest 2026-11-02; a representative zoom-one VIIRS tile for that date returned HTTP 200.
- NASA HTTP 404s for 2026-12-19 through 2026-12-25 were explained by those dates not being advertised in the provider's temporal domain at test time. The app now selects provider-advertised dates and attempts Blue Marble fallback for individual missing tiles.
- The exact approved icon atlas remains the source of map-control icons.
- User acceptance remains pending. Do not merge to `main`, create `1.0`, clear caches, or enable deferred infrastructure acquisition.

## Current development snapshot — 27 December 2026

- Repository: `Lord-Retrospect/Context`.
- Active branch: `context-0.8.7-dev`.
- Baseline commit: `63fbf1677ae8f1bfadb7146d4c5ec07b3974771a` from `context-0.8.6-dev`.
- Latest baseline CI run: `51995278907`; Edge and Chromium acceptance, 114 Python tests and package validation passed.
- 0.8.7 implementation is underway. No user acceptance or approved release is claimed.
- `main` remains at `50d3e2cc4c34691d92fc90d216ce58025b609e6d`; no merge or deployment is authorised.

## Source baseline

  --------------------------------------------------------------------------------------------------------
  Item                                Recorded value
  ----------------------------------- --------------------------------------------------------------------
  Archive                             `Context_0.4.5.zip`

  Project Library path                `/Context App/Context_0.4.5.zip`

  Library file ID                     `libfile_82830990306881918b0189caf9cce769`

  Library version                     2

  Recorded size                       589,139 bytes

  Sidecar                             `Context_0.4.5.sha256.txt`

  Sidecar digest                      `3974c619b5bc30d90cdbe50fc2aa25ea8769ac408615cca6bd0408462263dd15`

  Digest status                       Recorded in sidecar; not independently recomputed from archive bytes
                                      in this conversation

  0.4.5 source archive                `Context_0.4.4.zip`

  0.4.4 source digest in 0.4.5 report `c30d143d87b15a9e6020aa5ad3a9e97e3921afbeb94e096e3608030a9e3eb075`
  --------------------------------------------------------------------------------------------------------

**Important:** The user confirms they have independently backed up all
source archives on their computer. The 0.4.5 archive exists in the
Project Library, but the available Files materialisation route returned:
`This Project file does not have an authorized raw-byte materialization path.`
This is an access-path failure, not evidence that the archive is
missing. Do not ask the user to upload the archive again merely to retry
this same route. The user plans to upload a single ZIP containing
historical builds and the latest release when the upload allowance
permits.

## Runtime and persistence

-   Windows local app launched by `START.bat`.
-   Local origin: `http://127.0.0.1:8787`.
-   Local SQLite database under `data`.
-   Geographic IndexedDB cache and layout preferences are
    browser-profile/origin scoped.
-   Preserve existing `data`, SQLite, IndexedDB and localStorage.
-   Keep same Edge profile and origin.
-   Never clear site data or force full resync as a routine upgrade
    action.

## Confirmed 0.5 scope

### Navigation

Exact order: 1. Situation Map 2. Domain Query 3. Commodities 4. Currency
5. Statistics 6. News 7. Data

Merge Country Profiles into Statistics. Rename World Statistics to
Statistics. Update all numbering, headings, labels and breadcrumbs.

### Statistics defects

-   CO₂ emissions per capita not loading.
-   Energy use and energy use per capita always show "No published
    value".
-   Previous World Bank error: indicator ID 120 invalid parameter value.
-   Graph remained on Afghanistan despite selecting another country or
    World.
-   0.4.5 mocked fallback test passed but live behaviour remains
    unresolved.
-   Bind all metrics/graphs to selected country; World selection must
    work.
-   Add graph hover details and meaningful axis labels/units.

### Situation Map layout

Preserve accepted default: - Sync top. - Map and controls
side-by-side. - Operational tools row below. - Space Station Finder and
Point Weather at opposite ends. - Four counters between them:
earthquakes, natural events, conflict records, global weather alerts. -
Detailed reports lower. - All relevant widgets/counters/report windows
movable and resizable. - Preserve custom dimensions/positions where
persistence exists. - Conflict report currently resizes; other three
detailed reports do not.

### Map layer controls

Group order: Events; Aircraft & Space; Transport Infrastructure; Energy
Infrastructure; Comms Infrastructure. Collapsed by default. Collapsing
does not change layer selections. Rename Energy and Internet & Telecoms
Infrastructure as specified. No separate Space & Air page.

### Runtime exception

`infraMoveTimer is not defined` in `app.js:421` during map
camera/resize/ResizeObserver activity. Inspect intended timer lifecycle;
root-cause fix and pan/zoom/resize/window regression tests required.

### Geographic sync

-   Keep valid cache; retry only failed/incomplete/missing/expired work.
-   Separate raster tiles, vector infrastructure, event feeds and
    dynamic positions.
-   Provider-aware bounded concurrency/backoff/cooldown.
-   Handle 429/502/503/504, Retry-After and response-size errors.
-   Split large queries only when indicated by response/size conditions.
-   Persist successful subdivisions separately.
-   Preserve valid old cache when refresh fails.
-   Better HTTP/content-type/body-length/response-excerpt diagnostics.
-   Better promise rejection context.
-   Accurate throughput-based ETA; no fabricated time.
-   No routine full-world resync.
-   User found 0.4.5 sync still impractical; prior displayed estimate
    approximately two hours.

### Commodities

Add ETA to all meaningful download progress bars; if no reliable
total/throughput, show measuring/unknown.

### Currency

Fix `/api/fx-currencies` HTTP 400 by inspecting request and response
body. Investigate exchange WebSocket lifecycle when page enters BFCache.
Preserve market terminal features.

### Other pages

Domain Query, Commodities, Currency, News and Data must be
regression-tested. Previously accepted functionality must not be
removed.

## Latest build report verification boundary

Reported PASS: - Python syntax compilation. - JavaScript module
syntax. - HTML parse and 182 unique IDs. - Eight-entry navigation
audit. - Local HTTP smoke tests for `/`, `/api/health`,
`/api/sources`. - Mocked World Bank fallback control flow. - ZIP
integrity.

Not verified: - Live World Bank indicator response. - Live NASA GIBS,
GEBCO and Mapzen raster responses/CORS/cache reuse. - Actual IndexedDB
preservation after upgrade. - Live Overpass retry results. - Full
Windows/Edge visual and interaction testing. - Live commodity ETA
accuracy. - Existing SQLite records after installation.

## Stop conditions

Do not start implementation if: - Actual source bytes are unavailable. -
The source archive identity/checksum is uncertain and cannot be checked
against bytes. - A proposed change would clear or replace user
cache/data. - A live provider failure is being mistaken for a valid
empty result. - A proposed "fix" merely suppresses an exception without
understanding the lifecycle.


## Context 0.8.8 development

- Development branch: `context-0.8.8-dev`.
- Scope: infrastructure acquisition restoration and server query mapping, map label lifecycle, map-control layout, unified Events workspace, conflict sorting/grouping/notifications, and dark selection details.
- Replacement logo and icon catalogue binaries are not yet in the repository; the existing packaged assets are retained to avoid broken references. Asset integration remains outstanding.
- Automated validation passed in GitHub Actions run 52064370755; independent user acceptance is pending. Replacement logo and icon catalogue remain outstanding.
