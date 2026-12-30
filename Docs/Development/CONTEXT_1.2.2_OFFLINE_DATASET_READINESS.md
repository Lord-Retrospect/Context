# Context 1.2.2 — Offline Dataset Readiness Register

**Branch:** context-1.2.2-dev  
**Status:** Development assessment; not a release.  
**Purpose:** Distinguish user-initiated bulk datasets, persistent source caches, viewport tile caches and live observations. A cache is not equivalent to a complete offline archive.

## Executive finding

Context 1.2.2 adds controlled bulk acquisition for the approved OpenStreetMap infrastructure layers. It does not yet provide one universal action that downloads every dataset used by every workspace.

The Geofabrik catalogue returned nine top-level, non-overlapping regional extracts. A successful live catalogue check in run 52653416006 measured a combined PBF payload of **91,003,218,609 bytes (approximately 91.0 GB / 84.75 GiB)**. Later checks were intermittent; the final repeat in run 52655091995 could not reach the catalogue. The size must be remeasured immediately before acquisition. No regional PBF was downloaded or imported during CI.

The PBF payload is not the complete disk requirement. Temporary PyOsmium location-index growth and final SQLite/RTree growth remain unmeasured until a separately authorised regional import is benchmarked.

## Source-by-source readiness

| Dataset / source | Current storage or acquisition behaviour | Offline coverage and limitation |
|---|---|---|
| OpenStreetMap infrastructure | User-initiated Geofabrik regional PBF catalogue; resumable downloads; provider MD5 when available; local SHA-256; PyOsmium streaming import into SQLite/RTree. | **Bulk manager implemented.** Covers approved infrastructure tags only. Nine top-level extracts measured at about 91.0 GB in one successful catalogue run. No PBF import has yet been run. |
| OurAirports airports and airfields | Public-domain airports.csv persisted as ourairports-airports.csv; 24-hour freshness window; stale disk copy is used if refresh fails. | Full reference CSV is locally cached after first use. It is not yet part of the unified Data-page bulk manager. |
| EIA commodities | Public bulk manifest and PET/NG/COAL/INTL ZIP datasets are retrieved and parsed into eligible daily series. Parsed result is persisted as daily_commodities.json with a 12-hour cache window. Frankfurter daily precious-metal reference rates are included where available. | Selected eligible daily series are cached. This is not a complete EIA archive and is not coordinated by the infrastructure bulk manager. |
| UCDP candidate conflict events | Candidate dataset is persisted as ucdp_candidate_cache.json with a 24-hour cache window. The current loader limits display to the latest 18 months. | Persistent recent candidate snapshot only; provisional records are not final GED records and this is not a complete historical conflict archive. |
| Our World in Data CO₂ per-capita statistics | Full CSV persisted as owid-co2-per-capita.csv; 24-hour freshness window and stale-cache fallback. | The CSV is cached locally after retrieval. It does not make every Statistics indicator available offline. |
| NASA EONET natural events | Successful responses persisted as natural-events-cache.json; 15-minute freshness window; last successful payload is served as stale if verified TLS/provider refresh fails. | Open/current EONET events only, not a complete historical natural-event archive. TLS verification remains enabled. |
| CelesTrak orbital objects | Per-group OMM JSON files in celestrak-cache; 2-hour-5-minute freshness window; fetched on demand and retained for stale fallback. | Last-known orbital elements are cached per requested group. This is not a historical orbital-observation archive or a one-click download of every group. |
| OpenHistoricalMap Empire boundaries | OHM boundary vector tiles are cached as requested by the map; the live Chromium smoke test retrieved real tiles and rendered three distinct dated boundary polygons before and after timeline scrubbing; four raw tile render instances were deduplicated by OSM ID. | Viewport tile cache only. A complete global historical boundary snapshot is not implemented. A direct Python tile request receives HTTP 403 on the hosted runner, while the application's Chromium/browser path succeeds. |
| Basemap, glyph and terrain tiles | MapLibre requests public vector, glyph and terrain resources as required by the current viewport; cache/revalidation is source-specific. | Previously viewed tiles can be reused; the whole world is not pre-downloaded. |
| Aircraft positions | Explicit user-initiated ADS-B.lol query, limited to the configured 250 NM radius and local daily request budget. | Live observations, not a global static dataset. No bulk aircraft-history download. |
| Weather, currency, cryptocurrency and news | Live or periodically refreshed provider observations and query results. | Not full offline archives. Any retained observation must be interpreted with its source timestamp and freshness. |
| World Bank and other indicator statistics | Indicator/country API requests rather than a full WDI mirror. | Selected results may be cached by the application, but a complete offline statistical library is not included. |
| Domain Query / RDAP | User-saved domain-query records are stored in the local SQLite application database. | Saved investigations only; not a bulk RDAP dataset. |

## What 1.2.2 provides

- A catalogue of top-level Geofabrik extracts and measured PBF payload sizes.
- Explicit extract selection and a separate confirmation before any transfer.
- Available-disk preflight and a configured safety margin.
- Resumable HTTP Range downloads, optional provider MD5 verification and local SHA-256.
- PyOsmium streaming import using disk-backed sparse node locations and bounded feature batches.
- Local SQLite/RTree query storage, regional feature ownership, safe snapshot pruning, progress and pause/resume.
- No automatic acquisition merely from opening Data or moving the map.
- No PBF data files bundled in CI or desktop artefacts.

## Remaining offline work / suggested optimisation

1. Build a unified Offline Data Manager that inventories all source adapters, displays source licence, format, measured payload size where available, cache age, refresh policy and required disk space, and lets the user select which sources to prefetch.
2. Integrate existing persistent caches (OurAirports, EIA, UCDP, OWID, EONET and CelesTrak) into a controlled prefetch/refresh workflow rather than downloading duplicate copies.
3. Keep live feeds distinct: offer a timestamped “save current snapshot” where useful, rather than implying that a dynamic feed can be permanently downloaded in full.
4. Benchmark one small Geofabrik region after the user authorises it. Record compressed PBF size, sparse index peak size, final SQLite/RTree growth, import time and resulting query latency before recommending a full-world download.
5. Assess a complete OHM historical boundary dataset only if a public downloadable format, licence and update mechanism are verified. Otherwise retain viewport tile caching.

No paid APIs, subscriptions or API keys are introduced by this register. User acceptance and release approval remain pending.
