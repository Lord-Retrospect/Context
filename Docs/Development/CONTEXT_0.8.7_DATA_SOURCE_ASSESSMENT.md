# Context 0.8.7 — infrastructure data source assessment

## Acquisition model
The new infrastructure layers are populated from local user-imported files. Context does not make third-party infrastructure API requests for these layers. Public data must be downloaded separately, checked for licence and coverage, and imported through the Data workspace. This avoids paid API dependencies and runtime API calls; it does not mean every public dataset is complete or unrestricted.

## Layer-to-source mapping

| Layer | Preferred public download source | Coverage/qualification |
|---|---|---|
| Airports | OurAirports CSV; Geofabrik/OSM extracts | Global public-domain airport/airfield records; local completeness varies |
| Seaports | Geofabrik/OSM extracts | Mapped seaports and major harbours; variable coverage |
| Land Border Crossings | Geofabrik/OSM extracts | Border-control features require filtering and validation |
| Wind | GEM Global Wind Power Tracker | Utility-scale facilities; tracker thresholds apply |
| Solar | GEM Global Solar Power Tracker | Utility-scale facility data; some underlying records may carry non-commercial terms |
| Hydro | GEM Global Hydropower Tracker | Major documented projects; status/technology attributes vary |
| Bioenergy | GEM Global Bioenergy Power Tracker | Tracked generation facilities |
| Geothermal | GEM Global Geothermal Power Tracker | Tracked generation facilities |
| Marine Energy | Public project records where available | Limited global coverage; no complete source identified |
| Oil | GEM oil/gas extraction and plant trackers | Keep oil fields distinct from oil-fired plants |
| Gas | GEM oil/gas extraction and plant trackers | Keep gas fields distinct from gas-fired plants |
| Coal | GEM coal mine and coal plant trackers | Mines and generation facilities are distinct datasets |
| Nuclear | GEM Global Nuclear Power Tracker | Major tracked facilities |
| Pipelines | GEM Global Oil Infrastructure Tracker and Global Gas Infrastructure Tracker | Downloadable route records where geometry is supplied |
| Refineries | Geofabrik/OSM extracts | Partial mapped coverage |
| Substations | Geofabrik/OSM extracts | Partial mapped coverage |
| LNG Terminals | GEM Global Gas Infrastructure Tracker | Major tracked import/export terminals |
| Storage Facilities | Geofabrik/OSM extracts and suitable GEM records | Resource stored is shown only when explicitly supplied |
| Data Centers | Geofabrik/OSM extracts | Partial coverage |
| Telecom Towers | Geofabrik/OSM extracts | Partial coverage |
| Submarine Cables | Geofabrik/OSM extracts and verified public route files | Require line geometry and underwater/submarine classification |
| Cable Landing Stations | Geofabrik/OSM extracts | Partial coverage |
| Internet Exchange Points | Geofabrik/OSM extracts | Partial coverage; no PeeringDB runtime API is used by these layers |

## Source locations
- Global Energy Monitor download catalogue: https://globalenergymonitor.org/download-data
- Geofabrik regional OSM downloads: https://download.geofabrik.de/
- OurAirports data: https://ourairports.com/data/
- OpenStreetMap licence and attribution: https://www.openstreetmap.org/copyright

## Import formats and limitations
- GeoJSON FeatureCollection and single Feature are accepted.
- CSV is accepted when it contains recognised latitude/longitude columns or a WKT Point/LineString geometry column. XLSX downloads are not parsed directly by the app; export the relevant worksheet to CSV or GeoJSON before import.
- CSV rows with no usable geographic geometry are rejected, not plotted at guessed coordinates.
- Point-only records cannot produce pipeline or submarine-cable routes; those two layers accept line geometry only and discard no point assets into marker layers.
- Imports are limited by the browser/server upload limits and feature-count cap.
- Source name and licence are mandatory. Dataset date is optional.
- Imported files are stored locally under `data/infrastructure-imports`, not bundled into the release ZIP.
- The app records feature count and geometry counts but does not independently certify dataset correctness or licensing.

## Licensing
GEM datasets are generally CC BY 4.0, but each tracker and its underlying source must be checked individually. Some solar records have CC BY-NC conditions. OpenStreetMap data is ODbL 1.0 and carries attribution/share-alike requirements. OurAirports publishes public-domain data. A free download does not imply unrestricted commercial redistribution.

## Coverage and verification
No global completeness claim is made. Each imported file should be checked for date, coverage, duplicate records, coordinate validity, missing attributes, geometry quality and licence before use. Data-source diagnostics must distinguish imported dataset presence from provider availability or geographic completeness.


**OurAirports import-size consideration:** the official global `airports.csv` download was approximately 12.8 MB at the time of source review and is updated nightly. The browser importer therefore allows files up to 16 MB, while the local JSON import endpoint and combined layer storage have higher limits to accommodate CSV-to-GeoJSON expansion. If the source grows beyond that limit, use regional extracts or split the file before import. [OurAirports data download](https://ourairports.com/data/).
