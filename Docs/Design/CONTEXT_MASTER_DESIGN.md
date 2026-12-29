# CONTEXT --- Master Project Design & Development Record

**Document status:** Working master record, prepared 23 December 2026\
**Application:** Context (OSINT research and situational-awareness
desktop web application)\
**Current stable release:** Context 1.0 (`v1.0`)\
**Current development version:** Context 1.1 on `context-1.1-dev`\
**Source baseline for 1.1:** verified `Source/Releases/Context-1.0.zip`, commit
`6e665c8bdd101ac531bac97af608b988169f37f1`.

## 1. Purpose and authority

Context is a local-first OSINT and situational-awareness application. It
consolidates geographic, infrastructure, event, aviation/space, market,
commodity, currency, statistical, news and domain-registration
information into a locally hosted interface.

This record is the consolidated project specification and history
available from Project Library records and prior project conversations.
It is not a substitute for the actual source code. When a source-code
fact conflicts with this document, inspect the source and record the
discrepancy rather than silently choosing one.

### Evidence labels

-   **Documented:** stated in a saved project README, data-source
    register or build report.
-   **User requirement:** explicitly requested or approved by the user.
-   **Reported implemented:** a prior build report says the feature was
    implemented; not necessarily verified in the user's runtime.
-   **User-tested:** the user explicitly reported a test result.
-   **Unverified:** no adequate runtime or source evidence is available.
-   **Superseded:** retained for history but no longer the controlling
    requirement.

Do not convert a build report's PASS into a claim of successful
real-world browser/provider behaviour unless the report actually tested
that behaviour.

## 2. Product principles and constraints

1.  Local-first operation; avoid unnecessary cloud APIs, subscriptions
    and remote dependencies.
2.  Preserve existing user data, browser storage and accepted
    functionality during upgrades.
3.  Do not clear, replace or invalidate geographic cache as a shortcut
    for troubleshooting.
4.  Keep the same local application origin and browser profile when
    relying on browser IndexedDB and localStorage continuity.
5.  Distinguish valid empty data from failed, unavailable, expired,
    partial and cached data.
6.  Do not infer missing operator, owner, brand, network or geographic
    relationships.
7.  Preserve source attribution, licensing conditions, provider terms
    and data timestamps.
8.  Do not present approximate IP geolocation or reverse-geocoded labels
    as confirmed physical location or authoritative boundaries.
9.  Currency market functionality is observational/read-only; it must
    not place, modify or cancel trades.
10. Maintain accepted page layouts and user preferences unless a change
    is explicitly authorised.
11. Every progress bar with a meaningful measurable transfer should show
    progress and a defensible remaining-time estimate. If the total or
    throughput is unknown, show "measuring" or "unknown"; do not invent
    an ETA.
12. Build reports must distinguish local structural checks from live
    provider, browser, cache and user acceptance tests.

## 3. Recorded technical architecture

The following is documented in 0.4.2/0.4.3 README and source-register
files. It must be rechecked against the 0.4.5 source archive before
changing architecture.

  -----------------------------------------------------------------------
  Area                                Recorded implementation
  ----------------------------------- -----------------------------------
  Runtime                             Local Windows application

  Local server                        Python server, launched using
                                      `START.bat`

  Local URL                           `http://127.0.0.1:8787`

  Front end                           HTML, CSS and JavaScript
                                      (`app.js`); MapLibre GL for map

  Local persistence                   SQLite database in the installation
                                      `data` directory

  Browser persistence                 IndexedDB geographic cache and
                                      localStorage/layout preferences

  Existing geographic store           `context-local-cache-v1`, object
                                      store `datasets` (as reported for
                                      raster tiles)

  Saved Domain Queries                SQLite

  Map data                            OpenFreeMap/OpenStreetMap basemap
                                      and provider-backed GeoJSON/raster
                                      overlays

  Currency terminal                   Public exchange WebSocket/REST
                                      data; Coinbase market terminal

  Data API                            Local endpoints include
                                      `/api/health` and `/api/sources`
  -----------------------------------------------------------------------

### Upgrade invariants

-   Preserve the existing `data` directory and SQLite database. Never
    overwrite the user's database with a clean starter database.
-   Preserve the same Edge browser profile and `http://127.0.0.1:8787`
    origin to retain browser IndexedDB and localStorage.
-   Do not clear Edge site data for this origin.
-   Before any migration, identify the exact IndexedDB database/store
    names, schema versions, cache keys and migration behaviour in the
    source.
-   Stop and investigate if the existing cache appears missing after an
    upgrade. Do not initiate a fresh baseline download as a workaround.
-   Keep an independently backed-up copy of all release archives and
    user data. The user maintains local archive backups.

## 4. Application navigation and page responsibilities

### Current 0.4.5 navigation (historical state)

1.  Situation Map
2.  World Statistics
3.  Country Profiles
4.  Domain Query
5.  Commodities
6.  Currency
7.  News
8.  Data

0.4.5 renamed "Global News" to "News" and "Data Sources" to "Data". It
retained separate World Statistics and Country Profiles pages.

### Authorised 0.5 navigation

The required order is exactly:

1.  Situation Map
2.  Domain Query
3.  Commodities
4.  Currency
5.  Statistics
6.  News
7.  Data

0.5 must: - Rename World Statistics to **Statistics**. - Remove Country
Profiles as a separate navigation page. - Merge useful Country Profiles
functionality into Statistics. - Correct page numbering, headings,
navigation labels and breadcrumbs consistently. - Preserve useful
existing statistics and country-profile capabilities while consolidating
them. - Ensure the country selector controls every displayed statistic,
metric and graph, including the World selection.

### Page responsibilities

-   **Situation Map:** global map, event and infrastructure overlays,
    synchronisation, operational widgets, event reports, aircraft and
    orbital functions, weather search and map controls.
-   **Domain Query:** domain registration/RDAP and network intelligence
    workflows; saved queries; nameserver location mapping. Existing
    saved queries must remain.
-   **Commodities:** energy/commodity datasets and price series, bulk
    download progress and ETAs.
-   **Currency:** FX/reference-rate tools and cryptocurrency market
    terminal.
-   **Statistics:** consolidated world and country indicators,
    selectable geography, metrics and graphs.
-   **News:** news discovery and publisher-linked reporting.
-   **Data:** data-source register, connection diagnostics,
    synchronisation/cache diagnostics as applicable.

## 5. Situation Map design and behaviour

### 5.1 Dashboard layout

The accepted 0.4.5 default layout is: - Data Synchronisation panel at
the top. - Map and Map Controls side-by-side. - Operational tools in a
row below. - Space Station Finder and Point Weather search at opposite
ends of that operational row. - Four count-only counters between them,
in this order: earthquakes, natural events, conflict records, global
weather alerts. - Detailed event report panels below the operational
row: earthquakes, natural events, global weather events and conflict
records.

Preserve this default layout while making windows movable and resizable.

### 5.2 Movable/resizable windows

The user requires all widgets/counters/report windows to be movable and
resizable: - Global Weather Alerts counter. - Conflict Records
counter. - Natural Events counter. - Earthquakes counter. - Space
Station Finder. - Detailed Earthquakes report. - Detailed Natural Events
report. - Detailed Global Weather Events report. - Detailed Conflict
Records report.

Known 0.4.5 behaviour reported by user: - Conflict Records detailed
report can resize. - The other three detailed reports cannot resize. -
All relevant windows should be movable and resizable. - Preserve
customised positions and dimensions if persistence already exists. - Do
not disrupt the accepted default arrangement.

### 5.3 Map Controls groups and layer order

Required group order: 1. Events 2. Aircraft & Space 3. Transport
Infrastructure 4. Energy Infrastructure 5. Comms Infrastructure

Within groups, preserve the existing layer inventory and toggles unless
a specific change is approved. The 0.4.5 report described group order as
Events, Aircraft & Space, Energy Infrastructure, Comms Infrastructure,
Transport Infrastructure; the 0.5 order above supersedes it.

Naming: - "Energy" should be "Energy Infrastructure". - "Internet &
Telecoms Infrastructure" should be "Comms Infrastructure". - All groups
collapsed by default. - Expanding reveals layer toggles. - Collapsing a
group must not clear or change selected layers. - Preserve layer
selections independently from group expansion state.

No separate Space & Air page. Aircraft and orbital functions remain
inside Situation Map.

### 5.4 Confirmed JavaScript runtime defect

The user supplied this repeated browser exception:

``` text
app.js:421 Uncaught ReferenceError: infraMoveTimer is not defined
at GT.<anonymous> (app.js:421:1945)
at GT.fire (evented.ts:184:26)
```

It occurs during map camera movement/render, MapLibre camera scheduling,
map resize and ResizeObserver callbacks; related stack references
include `map.ts:4759`.

Required investigation: - Inspect the exact event listener, declaration
scope and intended timer lifecycle. - Determine whether timer is
intended for debounce, throttling, delayed refresh or another
lifecycle. - Fix the root cause; do not add a dummy global or suppress
the exception. - Test pan, zoom, map resize, dashboard window
resize/move and repeated view changes. - Confirm no timer leaks or
duplicate listeners.

## 6. Geographic data and synchronisation

### 6.1 Distinct data classes

Do not treat the geographic cache as one homogeneous image cache.

1.  **Raster tiles:** satellite imagery, terrain shading and
    bathymetry/depth/elevation imagery.
2.  **Vector/geographic features:** structured GeoJSON/OSM-derived
    infrastructure records such as submarine cables, cable landing
    stations, fibre networks, internet exchanges, data centres, telecom
    sites, airports, seaports, power plants and power lines.
3.  **Event feeds:** earthquakes, natural events, conflict records and
    weather alerts. These are separate from infrastructure tile caching.
4.  **Dynamic position feeds:** aircraft and other time-sensitive
    positions; must not be treated as static 24-hour infrastructure.

### 6.2 Existing geographic cache and sync history

0.4.3 changed infrastructure retrieval from map-centre-only to every
provider-compatible geographic tile intersecting the visible map bounds.
The documented grid is 18° longitude × 12° latitude. Bounded parallel
workers fetch tiles; cached data is reused across zoom levels. Wide
viewports can intersect many tiles.

The 0.4.5 report says: - Missing, failed or expired infrastructure
tile/layer records are queued. - Valid cached infrastructure records are
retained and skipped, not re-downloaded merely because they are old. -
Successful responses replace cache only after a valid GeoJSON
FeatureCollection is received. - Failed refreshes leave prior cached
GeoJSON intact. - Failure IDs/details are persisted. - A 24-hour check
while the app remains open queues missing/failed records only; public
Overpass has no general delta feed. - Progress/ETA applies to queued
work; retained cache checks are reported separately.

Historical sync figures: - 0.4.5 report references 462 successful
records from a prior incomplete run; those should be reused if still
present in the same IndexedDB database. - A later user-visible summary
reported
`100% · 28 updated or validated · 606 successful cached checks retained · 416 failed or incomplete checks remain`. -
The semantics of "28 updated or validated" versus "606 retained" are not
known; do not add them together. - User subsequently attempted more sync
work and closed the app when the remaining estimate reached
approximately two hours. Latest counts are unknown. - User considers
that runtime impractical and expects substantial optimisation, with a
target of reducing routine remaining sync to minutes where provider
conditions and queued workload permit. Do not guarantee a few minutes
without measurements.

### 6.3 Provider overload and failures

Reported Overpass failures: - `overpass.kumi.systems`: HTTP 503/504,
connection timeouts. - `overpass-api.de`: HTTP 429 (query workers
busy/queue full), response-size limit exceeded. -
`overpass.private.coffee`: timeouts and HTTP 504. - Power-lines failure
example: all three endpoints failed with timeout or response-size-limit
errors. - Other affected layers include submarine cables, cable
landings, fibre networks, internet exchanges, data centres, telecom
sites, airports, seaports and power plants. - JSON parser error:
`Expecting value: line 1 column 1 (char 0)`; likely non-JSON/empty
response, but exact cause was not established. - Console also reported
repeated `Uncaught (in promise)` without useful rejection detail.

A decent local internet connection does not resolve provider-side queue
exhaustion or response-size limits.

### 6.4 0.5 sync optimisation requirements

1.  Preserve all valid cache records; skip successful valid records.
2.  Retry only failed, incomplete, missing or genuinely expired records.
3.  Avoid duplicate and overlapping requests for the same
    provider/layer/tile.
4.  Use controlled concurrency per provider, not indiscriminate
    concurrency increases.
5.  Implement provider-specific rate limits and bounded exponential
    backoff with jitter for 429, 502, 503 and 504.
6.  Respect `Retry-After` when supplied.
7.  Add provider health/cooldown so overloaded endpoints stop receiving
    repeated work temporarily.
8.  Split oversized geographic requests selectively when the error
    indicates a size/complexity limit; do not fragment all requests
    while the provider is generally overloaded.
9.  Persist successful subdivisions independently; retry only failed
    subdivisions.
10. Never replace valid cache with invalid, empty-error, HTML, truncated
    or malformed responses.
11. Distinguish valid empty result, failed, unavailable, expired,
    cached, downloaded and validated states.
12. Record per-provider/per-layer/per-tile diagnostics: HTTP status,
    content type, response length, provider, elapsed time, retry count
    and safe truncated response excerpt.
13. Promise rejection logs must include operation, dataset, tile,
    provider and actual rejection reason.
14. Progress/ETA must be based on real queue size, completed work and
    measured throughput; no fabricated estimate.
15. Separate static refresh intervals from dynamic position-feed
    refresh.
16. Do not assume providers offer feature-level delta feeds.
17. Do not initiate full-world or full-cache resynchronisation as a
    routine upgrade step.
18. Retain attribution and provider usage restrictions.

### 6.5 Raster overlay persistent cache

0.4.5 report documents: - NASA GIBS satellite imagery. - Mapzen Terrain
Tiles (AWS Open Data). - GEBCO 2026 WMS bathymetry/elevation. - MapLibre
custom protocol handler. - IndexedDB reuse in existing
`context-local-cache-v1` / `datasets` store. - Cache key includes
complete source URL, including imagery date or WMS bounding box. -
Metadata includes provider, dataset version, MIME type, byte size,
source URL, stored time and expiry. - Context freshness windows: NASA
GIBS 24 hours; Mapzen terrain 30 days; GEBCO 30 days. HTTP
`max-age`/`Expires` can shorten; `no-store`/`no-cache` must not
persist. - Provider attribution retained. - These freshness windows are
Context policy choices, not provider-mandated expiry values.

0.5 must reuse the existing geographic cache and must not clear or
replace it. Verify actual cache reuse and provider cache rules. Reuse
cached tiles when map views/layers change where the exact cache key
matches.

### 6.6 Diagnostics and performance

Expose: - Infrastructure and raster tile counts. - Stored features by
category. - Cache payload bytes, separately from browser-origin storage
estimate. - Last successful and last attempted sync. - Failed/incomplete
checks and their reasons. - Storage by dataset/provider. -
Per-layer/per-provider request throughput and retry behaviour. - Queue
size and measured ETA.

Do not represent browser-origin usage as Context cache size; it includes
all storage for that origin.

## 7. Statistics: known defects and 0.5 requirements

Known user-reported defects: - CO₂ emissions per capita fails in both
former World Statistics and Country Profiles. - Energy use and energy
use per capita always display "No published value", regardless of
selected country. - A previous World Bank API error was:
`World Bank API error: [{'id': '120', 'key': 'Invalid value', 'value': 'The provided parameter value is not valid'}]` -
A graph previously showed Afghanistan regardless of the selected country
or World.

0.4.5 report says retrieval was changed to independent single-indicator
requests without forcing source/date filters, with explicit WDI source 2
fallback. It says failed API request and valid empty response remain
distinct. A mocked control-flow test passed. User reports the live
problem persists.

0.5 requirements: - Inspect actual indicator codes, request parameters,
source selection, date ranges, country/world mapping and response
parsing. - Verify live World Bank API responses for each failing
indicator. - A fallback must be based on a valid provider response, not
an invented value. - Keep API failure distinct from valid empty
observation. - Country dropdown selection must drive every graph, metric
and displayed statistic. - World selection must not silently retain the
last country. - Graph hover details and meaningful X/Y axis labels,
units and time/period context. - Do not hardcode Afghanistan or any
country as a graph fallback. - Merge useful Country Profiles
functionality into Statistics without dropping features.

## 8. Commodities

Existing commodity functionality is to be preserved. EIA bulk-download
progress was given a remaining-time estimate in 0.4.5 when the server
supplies content length. If no total size is available, the ETA must not
be fabricated.

User reports the commodities progress bar still lacks the requested
remaining-time estimate. Add a defensible estimate wherever a transfer
progress bar displays downloaded size/progress. If insufficient
throughput/total-size data exists, show "measuring" or "unknown".

Documented admission rules in 0.4.2 source register: - EIA PET, NG, COAL
and INTL public bulk datasets are inspected. - Only explicitly daily,
price-related, monetary-unit series without third-party copyright
statements enter the daily EIA catalogue. - Frankfurter v2 provides
daily reference rates for XAU, XAG, XPT and XPD where available. - Each
observation retains date, frequency, unit and source. - Do not relabel
non-daily series as daily.

## 9. Currency

Documented 0.4.2/0.4.3 capabilities: - FX/reference-rate converter and
exchange quotes. - Market-pair selector. - Coinbase ticker, recent
trades, level-2 bid/ask order book. - Historical price/volume chart and
interval controls, including short intervals through all-time history
where available. - 0.4.3 added explicit TIME and PRICE axes,
price-currency labelling, adaptive time ticks, gridlines and separate
volume display. - Coinbase terminal is read-only; no trading account or
order placement. - Venue-specific market data and history depend on
public exchange availability and limits.

Newly reported 0.5 defects: - `/api/fx-currencies` returns HTTP 400 Bad
Request, repeated twice in browser console. Inspect request parameters
and server response body. - Coinbase, Kraken and Bitfinex WebSocket
console failures mention page entering Back-Forward Cache:
`Page entered Back-Forward Cache`. Investigate pagehide/pageshow
lifecycle: suspend/close sockets when page is cached and reconnect
appropriately on pageshow. This is a hypothesis to test, not a confirmed
root cause. - Preserve the working market terminal, pair selection,
chart, trades and order book.

## 10. Domain Query

Saved Domain Queries are stored in SQLite. Preserve the database and
existing records.

0.4.1 removed the former Caseboard concept and replaced it with saved
Domain Query workflows (save, reopen, delete). 0.4.2 added shared map
navigation for nameserver locations. 0.4.3 fixed repeated navigation by
capturing immutable target coordinates, cancelling superseded
navigation, resizing after view changes and applying each new
destination independently.

Domain Query was previously reported as passing all four user acceptance
checklist items before the 0.5 handover. Retest for regression after
navigation and page consolidation changes.

## 11. News and event data

Documented source register includes GDELT/publisher RSS for news
discovery. Link to publishers; do not reproduce article text. GDELT has
rate limits.

Situation Map event sources documented: - USGS earthquakes. - NASA EONET
natural events. - UCDP candidate conflict events (CC BY 4.0 attribution
and provisional-data caveat). - WMO CAP warning directory and Uganda
Department of Meteorology CAP warnings. - GDACS significant global
disaster alerts. - NOAA/NWS active US weather warnings (US-only
coverage).

Event feeds are separate from infrastructure tile caching and should be
diagnosed independently.

## 12. Aircraft, orbital and weather functionality

Documented providers: - ADS-B.lol / adsb.fi for aircraft positions;
community receiver feeds, uneven coverage and provider-specific
limits. - CelesTrak orbital elements; positions calculated locally with
SGP4/SDP4, not radar observations. - Open-Meteo geocoding and forecasts
for Point Weather. - OpenStreetMap Nominatim for approximate reverse
place-name context; usage policy and rate limits apply.

Aircraft and orbital features remain inside Situation Map. No standalone
Space & Air navigation page.

## 13. Data-source register (documented in 0.4.2/0.4.3)

  -----------------------------------------------------------------------
  Provider/source                     Recorded purpose
  ----------------------------------- -----------------------------------
  OpenFreeMap / OpenStreetMap         Basemap, names, roads, railways,
                                      mapped features

  NASA GIBS                           Satellite imagery

  GEBCO 2026                          Bathymetry/elevation WMS

  USGS                                Earthquake GeoJSON

  NASA EONET                          Natural-event API

  UCDP                                Candidate conflict events

  WMO CAP directory                   National warning-feed discovery

  Uganda Department of Meteorology    Uganda CAP warnings

  GDACS                               Significant global disaster alerts

  NOAA / NWS                          US weather warnings

  World Bank WDI                      World/country indicators

  GDELT / publisher RSS               News discovery

  ADS-B.lol / adsb.fi                 Aircraft positions

  CelesTrak                           Orbital elements

  Coinbase / Kraken / Bitfinex        Public crypto market data

  Open-Meteo                          Weather geocoding/forecast

  OSM Nominatim                       Approximate reverse geocoding

  Blockstream Esplora                 Recent confirmed Bitcoin
                                      blocks/details

  Frankfurter v2                      FX and precious-metal reference
                                      rates

  EIA bulk downloads                  Daily energy commodity data

  Overpass public instances           Spatially bounded OSM
                                      infrastructure queries

  PeeringDB / RIPE RIS Live           Network facilities/BGP information

  IANA RDAP bootstrap / registry RDAP Domain registration

  IPWho                               Approximate IP/network geolocation
  -----------------------------------------------------------------------

Retain source-specific attribution, licenses, terms, rate limits and
coverage caveats. Verify current endpoints and provider terms against
source code and official documentation before modifying.

## 14. Known browser/runtime logs to investigate

1.  Edge Tracking Prevention repeatedly reports blocked storage access
    for external MapLibre CSS from `unpkg.com`. It is a browser privacy
    restriction; it has not been shown to cause geographic sync
    failures.
2.  `/api/fx-currencies` returns HTTP 400.
3.  Coinbase, Kraken and Bitfinex WebSocket failures mention page
    entering BFCache.
4.  Multiple Overpass providers return 429, 503, 504, timeouts and
    response-size-limit errors.
5.  JSON parsing error `Expecting value: line 1 column 1 (char 0)` lacks
    sufficient response diagnostics.
6.  Repeated `Uncaught (in promise)` errors do not expose actual
    rejection detail.
7.  `infraMoveTimer is not defined` is a confirmed runtime exception and
    must be fixed at root cause.

Do not assume all these symptoms share one cause.

## 15. Installation, persistence and release procedure

Documented Windows installation: 1. Extract the complete release folder.
2. Copy the existing installation's entire `data` directory into the new
release folder before first launch. 3. Do not overwrite the user's
SQLite database with a clean starter database. 4. Launch `START.bat`. 5.
Keep the terminal open while using Context. 6. Stop local server with
Ctrl+C. 7. Continue using `http://127.0.0.1:8787` and the same browser
profile.

Before each release: - Record exact source archive and checksum. -
Inspect actual source; do not build solely from this document if source
is available. - Preserve data and browser storage. - Make only
authorised changes. - Run Python syntax compilation, JavaScript syntax
checks, HTML parser/unique-ID audit, route/health/source endpoint smoke
tests, ZIP integrity test and focused regression tests. - Test live APIs
separately; mocked tests do not establish live provider success. -
Produce build report with implemented changes, tests and explicit
unverified items. - Record final archive size and SHA-256 from actual
bytes. - Never claim the user's existing SQLite or IndexedDB data was
tested unless it was. - Keep previous release archives intact.

## 16. Version history (evidence available)

### 0.0.1--0.4.0

The user confirms the project began at 0.0.1 and progressed through
0.4.1. The complete early version-by-version change history is not
reconstructed in this record because the source conversations and
archives have not yet been examined in this turn. Do not invent
intermediate release contents. The user plans to provide a ZIP
containing all historical builds and the latest release, which should be
used to complete the technical chronology.

### 0.4.1

Prior project conversation summaries record: - Regional zoom-independent
infrastructure cache. - Draggable/resizable dashboard, with map and
synchronisation first. - Domain Query save/reopen/delete replacing
Caseboard. - Exchange prices plus Blockstream recent Bitcoin blocks
replacing a mempool overview. - Uganda/GDACS/NOAA alerts. - Exact
user-provided logo retained. - User required map above synchronisation
and movable tabs; map/widgets resizable; global-scale infrastructure
with clustering; conflict-event article links. - Removed LeoLabs link
and mempool overview. - Local compile/syntax/routes/save tests
reportedly passed. - Live infrastructure, MapLibre performance,
weather/aircraft/block retrieval remained unverified.

### 0.4.2

Built from 0.4.1. Documented: - Shared map navigation for Domain Query
nameserver locations and Space Station Finder. - Point Weather typed
search using Open-Meteo geocoding; map-centre forecast. - Map Centre
coordinates, zoom and reverse-geocoded place context. - Permanently
visible Map Controls; collapsible layer groups; controls beside map. -
Dashboard migration preserving other saved widget settings. - Currency
market selector, Coinbase ticker, historical price/volume chart,
timeline controls, recent trades and bid/ask order book. - All-time
historical candles paginated and bounded to 20 API windows. -
Synchronisation diagnostics distinguish geographic infrastructure cache
from event feeds. - Existing Space and Air, Global News, Country
Profiles, Market Statistics and Commodity functionality retained. -
Source README records local URL, SQLite persistence and
IndexedDB/browser-origin continuity. - Syntax, HTML, IDs and local HTTP
checks reportedly passed; live exchange feeds, weather/geocoding, UCDP
completeness and full Edge interactions unverified. - Archive recorded
in Library: `Context_0.4.2.zip`, 644,591 bytes. One report records
SHA-256 beginning `8a7964d0` and ending `c17a64da`; full digest must be
read from the original sidecar/build report before relying on it.

### 0.4.3

Built from 0.4.2. Documented: - Fixed repeated Domain Query map
navigation with immutable target coordinates and cancellation of
superseded navigation. - Removed Selected Location dashboard window
while retaining internal backing fields for compatibility. - Currency
graph gained explicit TIME and PRICE axes, currency label, adaptive time
ticks, gridlines and separate volume. - Infrastructure retrieval
expanded from map-centre-only to all 18° × 12° geographic tiles
intersecting visible viewport. - Bounded parallel workers; per-layer
tile caching in IndexedDB; reuse across zoom levels. - Synchronisation
reports visible viewport tile coverage by layer. - Wide viewport may
intersect many tiles; public Overpass limits/timeouts and uneven
coverage remain. - Local syntax/HTML/routes/version/ZIP checks reported;
live providers, target-machine cache and full Edge interaction
unverified. - Archive recorded in Library: `Context_0.4.3.zip`, 579,729
bytes. Full checksum should be read from its release sidecar/report if
present.

### 0.4.4

The 0.4.5 build report establishes: - Source archive:
`Context_0.4.4.zip`. - Source SHA-256:
`c30d143d87b15a9e6020aa5ad3a9e97e3921afbeb94e096e3608030a9e3eb075`. -
Source ZIP passed integrity testing before 0.4.5 extraction. - 0.4.4
archive recorded in Library at 582,934 bytes. - Exact full 0.4.4 change
history is not yet reconstructed; inspect archive and prior thread.

### 0.4.5

Built from the existing 0.4.4 archive. Documented changes: - Navigation
reordered to eight pages; Global News renamed News; Data Sources renamed
Data. - Map control groups reordered; default collapsed groups. -
Situation Map dashboard layout reorganised. - Selective retry of
missing/failed/expired infrastructure records; valid cache retained;
valid FeatureCollection required before replacing cached GeoJSON. -
Persistent raster tile cache for NASA GIBS, Mapzen Terrain Tiles and
GEBCO 2026 using existing IndexedDB store. - Cache metadata and
diagnostics expanded. - EIA bulk-download ETA added where content length
is known. - World Bank requests changed to independent single-indicator
calls and WDI source 2 fallback; mocked control-flow test passed. -
Build report says Python syntax, JS syntax, HTML parser (182 unique
IDs), navigation audit, local HTTP smoke test (`/`, `/api/health`,
`/api/sources`), mocked WDI flow and ZIP integrity passed. - Explicitly
unverified: live World Bank, live raster provider responses/CORS, actual
preservation of existing IndexedDB, live Overpass retry, Windows/Edge
visual interaction, live commodity ETA accuracy and existing SQLite
records. - Library archive: `Context_0.4.5.zip`, 589,139 bytes, Library
file ID `libfile_82830990306881918b0189caf9cce769`, version 2. - Sidecar
`Context_0.4.5.sha256.txt` currently records
`3974c619b5bc30d90cdbe50fc2aa25ea8769ac408615cca6bd0408462263dd15`. This
digest has not been checked against the archive bytes in this
conversation. The archive's raw-byte materialisation was denied by the
available Files route. Treat the sidecar digest as recorded metadata,
not independently verified. - User reports 0.4.5 synchronisation still
impractical (approximately two-hour remaining estimate) and several
defects persist. The 0.4.5 build report is not proof those behaviours
passed user acceptance.

## 17. Open questions for source inspection

-   Complete 0.0.1--0.4.0 and 0.4.4 version chronology.
-   Actual source tree, modules, API routes, data schema and
    dependencies in 0.4.5.
-   Exact IndexedDB database and object-store schema and migration
    logic.
-   Exact source-code implementation of geographic cache keys and retry
    queue.
-   Whether the 0.4.5 ZIP matches the recorded SHA-256 sidecar.
-   Actual current state of the user's browser cache and SQLite
    database.
-   Exact root cause of the World Bank indicator failures and
    `/api/fx-currencies` 400.
-   Exact `infraMoveTimer` lifecycle defect.
-   Exact WebSocket BFCache lifecycle behaviour.
-   Latest geographic sync counts after the user's final attempts.

## 18. Change-control rule

The user authorises the defined 0.5 scope. Do not silently expand it.
Preserve accepted functionality. If source inspection reveals a material
architectural change or a requirement conflict, explain it before taking
a destructive or irreversible step. Record each accepted change in the
changelog and release report.


## Context 1.1 development addendum — 29 December 2026

The detailed 1.1 implementation mandate and acceptance criteria are maintained in `Docs/Development/CONTEXT_1.1_MANDATE.md` and `CONTEXT_1.1_ACCEPTANCE_CRITERIA.md`. The source baseline is the verified 1.0 release, not the historical 0.4.5 Project Library archive referenced in earlier sections. The current implementation, test evidence, provider limitations, artifact checksums and user handover are maintained in `CONTEXT_1.1_IMPLEMENTATION_STATUS.md`, `CONTEXT_1.1_SOURCE_ASSESSMENT.md`, `CONTEXT_1.1_VALIDATION_PLAN.md` and `Docs/Releases/CONTEXT_1.1_CANDIDATE_MANIFEST.txt`. Context 1.1 is a development/validation candidate; user acceptance and release approval remain pending. Do not merge, publish or deploy without explicit approval.
