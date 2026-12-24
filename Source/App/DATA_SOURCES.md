# Context 0.5.1 — data-source register

| Source | Use | Access and conditions |
|---|---|---|
| OpenFreeMap / OpenStreetMap | Basemap, names, roads, railways and mapped geographic features | Public styles; OSM attribution and ODbL obligations for data. |
| NASA GIBS | Satellite imagery | Public imagery service; product-specific attribution. |
| GEBCO 2026 | Global bathymetry and elevation overlay | Public WMS; acknowledge GEBCO and DOI; not for navigation or safety at sea. |
| USGS | Earthquake feed | Public GeoJSON. |
| NASA EONET | Natural-event points and polygons | Public event API; retain source references. |
| UCDP | Candidate conflict events | Free dataset downloads; CC BY 4.0 attribution and provisional-data caveat. |
| WMO CAP warning directory | Directory of national warning-feed endpoints | Public CAP feeds; country coverage varies. |
| Uganda Department of Meteorology | Official Uganda CAP warnings | Public unauthenticated CAP endpoints. |
| GDACS | Significant global disaster alerts | Public RSS/API; acknowledge GDACS; alert thresholds are selective. |
| NOAA / NWS | Active US weather warnings | Public API; coverage is United States only. |
| World Bank WDI | Global and country indicators | Public API; CC BY 4.0 and applicable World Bank terms. |
| GDELT / publisher RSS | News discovery | Public discovery feeds; GDELT rate limits; link to publishers and do not reproduce article text. |
| ADS-B.lol / adsb.fi | Aircraft positions | Public community receiver feeds; provider-specific request limits and use terms; coverage is uneven. |
| CelesTrak | Orbital elements | Public catalogue; positions calculated locally by SGP4/SDP4 and not radar observations. |
| Coinbase / Kraken / Bitfinex | Cryptocurrency market data | Public exchange feeds; no trading credentials or trading operations. Quotes are venue-specific. Coinbase provides selected-pair ticker, trades, level-2 order book and historical candles for the Currency terminal. |
| Open-Meteo Geocoding / Forecast | Point weather location search and forecasts | Public geocoding and weather endpoints; no key; provider limits apply. |
| OpenStreetMap Nominatim | Approximate reverse place-name context for Map Centre | Public geocoding service; usage policy and rate limits apply; place labels are contextual, not authoritative boundary determinations. |
| Blockstream Esplora | Recent confirmed Bitcoin blocks and block details | Public endpoints; no key; fair-use limits and source attribution. |
| Frankfurter v2 | FX and precious-metal reference rates | Public, no key; retain attribution and per-observation date. |
| EIA bulk downloads | Daily energy commodity data | No API key; only explicitly daily, monetary price series whose EIA metadata do not identify third-party copyright are included. |
| Overpass public instances | Distinctive mapped infrastructure assets | Public shared endpoints; OSM attribution and ODbL obligations; spatially bounded/cached queries; TLS verification remains enabled. |
| PeeringDB / RIPE RIS Live | Network facilities and BGP information | Public data/API; guest request limits and attribution apply. |
| IANA RDAP bootstrap / authoritative registry RDAP | Domain registration | Public domain registration data; query appropriate authoritative registry. |
| IPWho | Approximate IP/network geolocation | Public free-use limits; an IP location is not confirmed physical location. |

## Infrastructure scope

Roads and railways are available from the selected map styles and are not duplicated as independent Context overlays. Distinct mapped assets remain separately selectable. Operator, owner, brand and network details are displayed only when present in the source record; Context does not infer missing relationships.

## Commodity admission rules

Context inspects EIA PET, NG, COAL and INTL bulk datasets from the public manifest. A series must be explicitly marked daily, price-related, expressed in monetary units and carry no third-party copyright statement to enter the daily EIA catalogue. Frankfurter v2 contributes daily reference rates for XAU, XAG, XPT and XPD where available. Each displayed observation retains its own date, frequency, unit and source. No non-daily series is relabelled as daily.

## Connection diagnostics

The Data Sources page can test TLS certificate verification against the public Overpass endpoints. It reports the trust store that succeeded, TLS version and available certificate issuer/expiry details. The diagnostic performs a verified TLS handshake only; it does not download map data. Certificate verification is never disabled.

## 0.4.2 market terminal

The Currency terminal reads public Coinbase Exchange market data for selected USD pairs. Ticker, matches and level-2 order-book messages are venue-specific. Historical OHLCV candles are retrieved from Coinbase public REST endpoints. Context is read-only and does not place or manage orders. Historical coverage and refresh rates are subject to Coinbase endpoint availability, product listing history and rate limits.


## 0.4.3 geographic coverage behaviour
Infrastructure retrieval now enumerates the geographic 18° × 12° tiles intersecting the visible MapLibre viewport rather than requesting only the tile containing the map centre. Tiles are requested and cached separately per infrastructure category, merged for rendering and reused across zoom levels. Public Overpass endpoints may rate-limit or time out on large zoomed-out viewports; failed tiles remain incomplete and are visible in Data Synchronisation coverage reporting. This does not constitute a complete global infrastructure download.


## 0.4.5 persistent raster-tile cache
- NASA GIBS satellite imagery: exact date/product/tile URL is the cache key; 24-hour local freshness window; imagery acknowledgement is displayed.
- Mapzen Terrain Tiles (AWS Open Data): exact Terrarium XYZ URL is the cache key; 30-day local freshness window; retain Mapzen dataset credits and underlying-source attribution.
- GEBCO 2026 WMS: exact WMS request including its bounding box is the cache key; 30-day local freshness window; retain GEBCO 2026 grid citation and DOI.
- These periods are local revalidation choices, not provider-mandated expiry periods. When a response supplies `Cache-Control: max-age` or `Expires`, the earlier expiry is used; `no-store` and `no-cache` responses are not persisted. Expired entries are not treated as valid cache hits. The application retains the cached bytes in IndexedDB until replaced or the user clears browser storage; it does not distribute the cached tiles.
- Raster tile records share the existing `context-local-cache-v1` IndexedDB database and `datasets` object store. No database reset or origin change is part of the upgrade.

## 0.4.5 geographic cache diagnostics and retry behaviour
Infrastructure data remains keyed by category and geographic tile. A synchronisation run queues missing records only; successful infrastructure records are retained and skipped regardless of age. The public Overpass queries used for these categories do not provide a general delta feed, so the scheduled 24-hour check does not re-download successful records. Failed checks are retained as a list and retried on the next run. Cache replacement occurs only after a valid GeoJSON FeatureCollection response. Cache payload size is calculated from stored records; browser-origin usage/quota is reported separately because it includes all storage for the origin.


## Context 0.5 changes
- World Bank WDI source 2 is requested explicitly first for indicator retrieval; default source selection is a fallback. Indicator observations are displayed with their reporting year; unavailable values must not be invented.
- Added total energy use (EG.USE.COMM.KT.OE) alongside energy use per capita (EG.USE.PCAP.KG.OE). The total energy-use series is sourced from IEA Statistics and carries its applicable IEA terms; do not assume it is unrestricted merely because the World Bank API is public.
- Frankfurter v2 currency metadata is wrapped as an `items` collection by the local server and normalised by the client.


## 0.5.1 provider and cache implementation notes

- **OpenStreetMap Overpass:** Only infrastructure layers enabled in Map Controls are eligible for viewport sync. Requests use a shared browser queue, bounded to two active tasks, plus a per-provider server semaphore. The server honours `Retry-After`, applies bounded exponential cooldown/backoff with jitter for throttling and transient errors, and skips providers already cooling down. Public endpoint availability and coverage remain outside Context's control.
- **Overpass response integrity:** Responses above the configured 8 MB or 3,000-element thresholds are subdivided when the geographic tile is large enough. Child tiles are cached independently. Results are never silently truncated and stored as complete. The minimum tile size is 4.5° × 3°; an oversized result at that size is reported as deferred rather than silently omitted.
- **Overpass size diagnostics:** Exact upstream response bytes, provider-declared size, bytes actually received, processed GeoJSON bytes and serialized cache payload estimates are kept distinct. Serialized IndexedDB payload size is not a measurement of physical browser storage allocation.
- **CelesTrak:** Station and visual groups use the GP OMM CSV format and satellite.js CSV propagation. Each group is stored separately under the local `data/celestrak-cache` directory with a 2-hour-5-minute revalidation interval. The visual catalogue is requested only when the orbital-object layer is enabled. This is a local cache policy; provider policy and availability remain controlling.
- **MapLibre:** The MapLibre GL JS 6.23.0 stylesheet and required SVG controls are hosted locally. The upstream licence is included in `MAPLIBRE-LICENSE.txt`. The JavaScript module remains version-pinned to the external MapLibre distribution.
- **Frankfurter:** Currency catalogue responses are validated for ISO currency codes and measured by response bytes. Provider errors include status and a bounded response excerpt; a built-in currency list remains available if the catalogue is unavailable. Exchange/reference-rate requests remain read-only.
