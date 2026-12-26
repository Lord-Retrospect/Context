# Context 0.8.7 — data-source register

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
| World Bank WDI | Global and country indicators, including population and energy use per capita | Public API; CC BY 4.0 and applicable World Bank terms. The CO2-per-capita and total-energy-use series previously used in the app now return archived/deleted-indicator errors from the live API; they are not treated as valid empty series. |\n| Our World in Data / Global Carbon Project (2026) | CO2 emissions per capita | Public CSV; CC BY 4.0 for the Global Carbon Budget data. Territorial fossil-fuel and industrial CO2; land-use change excluded. Per-capita denominators use OWID population estimates; 2024 onward are UN projections. Cite the Global Carbon Project and Our World in Data. |\n| IEA Energy Statistics Data Browser | Energy use per capita | Public data; CC BY 4.0. Cite IEA. Context derives total energy use from same-year per-capita energy use and World Bank population, clearly labelled as derived. |
| GDELT / publisher RSS | News discovery | Public discovery feeds; GDELT rate limits; link to publishers and do not reproduce article text. |
| ADS-B.lol / adsb.fi | Aircraft positions | Public community receiver feeds; provider-specific request limits and use terms; coverage is uneven. |
| CelesTrak | Orbital elements | Public catalogue; positions calculated locally by SGP4/SDP4 and not radar observations. |
| Coinbase / Kraken / Bitfinex | Cryptocurrency market data | Public exchange feeds; no trading credentials or trading operations. Quotes are venue-specific. Coinbase provides selected-pair ticker, trades, level-2 order book and historical candles for the Currency terminal. |
| Open-Meteo Geocoding / Forecast | Point weather location search and forecasts | Public geocoding and weather endpoints; no key; provider limits apply. |
| OpenStreetMap Nominatim | Approximate reverse place-name context for Map Centre | Public geocoding service; usage policy and rate limits apply; place labels are contextual, not authoritative boundary determinations. |
| Blockstream Esplora | Recent confirmed Bitcoin blocks and block details | Public endpoints; no key; fair-use limits and source attribution. |
| Frankfurter v2 | FX and precious-metal reference rates | Public, no key; retain attribution and per-observation date. |
| EIA bulk downloads | Daily energy commodity data | No API key; only explicitly daily, monetary price series whose EIA metadata do not identify third-party copyright are included. |
| Overpass public instances | Legacy infrastructure retrieval retained in code for compatibility | Disabled for the 0.8.7 infrastructure layers. No new infrastructure-layer requests are sent to Overpass. |
| PeeringDB / RIPE RIS Live | Existing network/BGP enrichment features | Public services and APIs; these are not used to populate the new 0.8.7 Comms Infrastructure layers. |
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
- The live World Bank API returns error 175 (indicator deleted or archived) for CO2 per capita (EN.ATM.CO2E.PC) and total energy use (EG.USE.COMM.KT.OE), despite their continued presence in DataBank metadata. CO2 per capita now uses the Global Carbon Budget 2026 series through Our World in Data. Total energy use is derived from the available IEA-sourced per-capita series (EG.USE.PCAP.KG.OE) and same-year World Bank population (SP.POP.TOTL), divided by 1,000,000 to convert kg to kt oil equivalent. The derived metric is explicitly labelled and never represented as a direct WDI observation.
- Frankfurter v2 currency metadata is wrapped as an `items` collection by the local server and normalised by the client.


## 0.6 inherited provider and cache implementation notes

- **OpenStreetMap Overpass:** Only infrastructure layers enabled in Map Controls are eligible for viewport sync. Requests use a shared browser queue, bounded to two active tasks, plus a per-provider server semaphore. The server honours `Retry-After`, applies bounded exponential cooldown/backoff with jitter for throttling and transient errors, and skips providers already cooling down. Public endpoint availability and coverage remain outside Context's control.
- **Overpass response integrity:** Responses above the configured 8 MB or 3,000-element thresholds are subdivided when the geographic tile is large enough. Child tiles are cached independently. Results are never silently truncated and stored as complete. The minimum tile size is 4.5° × 3°; an oversized result at that size is reported as deferred rather than silently omitted.
- **Overpass size diagnostics:** Exact upstream response bytes, provider-declared size, bytes actually received, processed GeoJSON bytes and serialized cache payload estimates are kept distinct. Serialized IndexedDB payload size is not a measurement of physical browser storage allocation.
- **CelesTrak:** Station and visual groups use GP OMM CSV downloads converted into numeric OMM JSON objects for satellite.js `json2satrec` and SGP4 propagation. Each group is stored separately under the local `data/celestrak-cache` directory with a 2-hour-5-minute revalidation interval. The visual catalogue is requested only when the orbital-object layer is enabled. This is a local cache policy; provider policy and availability remain controlling.
- **MapLibre:** The MapLibre GL JS 6.23.0 stylesheet and required SVG controls are hosted locally. The upstream licence is included in `MAPLIBRE-LICENSE.txt`. The JavaScript module remains version-pinned to the external MapLibre distribution.
- **Frankfurter:** Currency catalogue responses are validated for ISO currency codes and measured by response bytes. Provider errors include status and a bounded response excerpt; a built-in currency list remains available if the catalogue is unavailable. Exchange/reference-rate requests remain read-only.


## 0.8.7 infrastructure layers — offline file import

The 0.8.7 Ports, Energy Infrastructure and Comms Infrastructure layers are populated only from files imported locally by the user. The new import path does not call third-party infrastructure APIs, does not require API keys, and does not use paid data subscriptions. Existing unrelated Context APIs and feeds are unchanged.

| Source | Intended layers | Download/access | Conditions |
|---|---|---|---|
| Global Energy Monitor | Wind, Solar, Hydro, Bioenergy, Geothermal, Oil, Gas, Coal, Nuclear, Pipelines, LNG Terminals | Public CSV/XLSX tracker downloads: https://globalenergymonitor.org/download-data | Generally CC BY 4.0; inspect each tracker and underlying dataset. Some solar data carries CC BY-NC terms. |
| Geofabrik / OpenStreetMap | Airports, seaports, land border crossings, refineries, substations, storage facilities, data centres, telecom towers, submarine cables, cable landing stations, internet exchange points | Free regional OSM extracts: https://download.geofabrik.de/ | ODbL 1.0; attribution and share-alike obligations. Coverage varies by region and feature type. |
| OurAirports | Airports and airfields | Public CSV downloads: https://ourairports.com/data/ | Public-domain data; credit appreciated. |

Import accepts GeoJSON FeatureCollection/Feature and CSV with recognised latitude/longitude columns or WKT Point/LineString geometry. Source and licence are mandatory import metadata; dataset date is optional. Invalid coordinates, unsupported geometries and oversized uploads are rejected. Point-only CSV data is not rendered as a pipeline or submarine-cable route. The import system records the feature count and geometry types but does not certify source accuracy, completeness or licensing.

Imported datasets are stored under `Source/App/data/infrastructure-imports`. This directory is local user data and is excluded from distributable ZIP files. Copy the installation's data directory during upgrades to preserve imported datasets. No imported dataset is bundled with the application, and an empty layer remains empty until data is imported.

## 0.8.7 coverage and classification caveats

- Airport and airfield records may include different classes of aerodrome; airstrips are included only when explicitly classified by the source.
- Seaport records must not treat every pier as a seaport or major harbour.
- Border-control facilities must be checked to avoid classifying airport immigration controls as land border crossings.
- Energy extraction facilities and generation plants are distinct asset types.
- Storage resource is displayed only where the source explicitly records it.
- Pipeline and submarine cable geometry must be a line geometry. Cable routes must be identified as submarine rather than terrestrial fibre.
- Data Center, Telecom Tower and Internet Exchange Point coverage in OSM is incomplete and country-dependent.
- Marine energy currently has no complete global public tracker identified; imported records may be sparse.
- The import UI is a local file-ingestion mechanism, not a data downloader. Users must retrieve the file from the source and verify its licence before importing.


### Local import merging and validation
Repeated regional imports for the same layer are merged into the existing local GeoJSON dataset. Stable source identifiers (including OSM type/ID and tracker/facility IDs) update matching records; records without stable identifiers are retained and deduplicated by source, geometry and name where possible. Existing files are not overwritten if they cannot be read safely. The combined layer is capped at 100,000 features and 100 MB. Import history, source names, licences and dataset dates are retained in local metadata. This is a conservative merge, not a guarantee of perfect cross-provider entity resolution.

OurAirports CSV columns `latitude_deg` and `longitude_deg` are recognised. GEM XLSX files and Geofabrik PBF/shapefile downloads must be exported or converted to GeoJSON/CSV before import; the application does not parse XLSX, PBF or shapefiles directly.
