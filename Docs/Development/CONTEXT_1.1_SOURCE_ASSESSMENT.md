# Context 1.1.1 — data-source and licensing assessment

**Assessment status:** Updated for Context 1.1.1 layer decisions and aircraft access. Public-source terms were checked against provider documentation on 29 December 2026. Terms and availability can change; live provider tests are recorded separately by Actions. No claim of complete global coverage is made.

## 1. Source selection rule

A source is accepted only where the data can be accessed without a paid API, mandatory registration or key, and the applicable licence/terms permit the intended use. Publicly reachable does not automatically mean open, free for commercial reuse or suitable for redistribution.

## 2. Integrated sources

| Source | Current use | Access / licence | Coverage and limitations |
|---|---|---|---|
| OpenStreetMap via public Overpass instances | Infrastructure points and actual mapped ways/relations for energy, communications and transport | No key or registration. Open Database License (ODbL) 1.0; attribution and share-alike obligations apply. | Global mapped coverage, but feature completeness varies substantially by country and asset type. Public Overpass instances are best-effort, rate-limited and governed by instance policies. |
| OurAirports `airports.csv` | Supplemental airport/airfield/heliport/seaplane-base points merged into the OSM airport layer | Daily public CSV, no key or registration; public-domain data. | Worldwide community-maintained records. Completeness and accuracy are not guaranteed. Point records only; it does not provide full runway or airport-boundary geometry. Context caches the CSV for 24 hours and can fall back to a stale local copy if refresh fails. |
| ADS-B.lol | Live aircraft positions for one explicit 250 NM map-centre query; exact registration lookup for an explicitly entered tail number | Public keyless API; ODbL 1.0 data. Official provider documentation states 500 requests per IP in a fixed 24-hour window, not a midnight-UTC reset; service is best-effort and has no commercial service-level guarantee. | Volunteer receiver network; coverage depends on receiver locations and aircraft transmission. General queries are one 250 NM area, not a global viewport scan. Context enforces a persistent rolling 400-request/24h client and server budget; client accounting is stored in browser local storage and server request/cooldown accounting in SQLite. |
| FAA aircraft type designator reference (JO 7360.1J) | Static cross-check for known type designators, including F-5 and KC-135 variants | Public FAA reference document; no API or key. | Type-code reference only. It is not a tail-number registry and does not supply live aircraft positions or global registration data. |

### OpenStreetMap / Overpass

- Retained infrastructure geometry is sourced from actual OSM nodes, ways and relations returned by Overpass. The application does not create straight-line routes to fill missing pipeline geometry.
- OSM features carry source and ODbL licence metadata. Map attribution includes OpenStreetMap contributors.
- Current Overpass failover endpoints are Kumi, overpass-api.de and Private.Coffee. These are public community services, not a guaranteed SLA. Endpoint-specific policies and availability may change.
- The app uses bounded queries, caching and provider failover. Requests may still fail, be throttled or return incomplete data. A live query result is not evidence that the whole region or world is complete.
- Pipeline colour derives only from source status tags: operational is green; decommissioned/disused/inactive/under-construction variants are orange; unknown is neutral.
- Submarine cable routes and landing points are removed from the 1.1.1 scope and are not queried or rendered.

### OurAirports

- The application downloads the public-domain CSV from the OurAirports data repository and caches it under the configured local data directory.
- The dataset is used only as a point supplement to the OSM airport/airfield layer. Duplicate records are filtered using available identifiers and name/location matching.
- The dataset's community-maintained status is displayed. Closed records are marked closed; unknown operational status is not presented as operational.
- Binary tile data is not included in profile exports. OurAirports' structured feature records are JSON-compatible and can be included in profile transfer.

### ADS-B.lol and aircraft metadata

- Aircraft positions are sourced from ADS-B.lol only. The ADS-B.fi fallback was removed because its published terms restrict the service to personal/non-commercial use.
- The application uses the documented `GET /v2/reg/{registration}` endpoint only after an explicit Asset Finder registration search. Opening Asset Finder, changing its tab or hovering the map Aircraft control makes no civilian-aircraft request. Civil/private aircraft are not bulk-loaded from the viewport. The endpoint returns only aircraft currently seen by ADS-B.lol receivers; it is not a global registry. No match does not prove a registration is invalid or that the aircraft does not exist.
- The application classifies known F-5 and KC-135/K35R/K35E type designators from the aircraft type/description fields and the FAA type-designator reference. A confirmed F-5 uses the existing fighter icon. A Stratotanker is described as an aerial-refuelling tanker and mapped to the existing military-other/special-mission icon because the approved icon set has no dedicated refuelling-tanker icon.
- Unknown military aircraft remain Unknown. A missing military flag is not treated as proof that a known military type is civilian.
- Operating-country flags are shown only when explicit operating-country metadata is available. Registration country is displayed separately. The app does not infer a flag from tail number, callsign or aircraft type.
- ADS-B.lol data is ODbL 1.0. Attribution is retained. Any redistribution of derived database material must be reviewed against ODbL share-alike obligations.

## 3. Candidate sources not integrated

| Source | Potential contribution | Reason not integrated in 1.1 |
|---|---|---|
| Global Energy Monitor (GEM) | Power stations, mines, steel/cement, oil/gas and other energy infrastructure trackers | Public downloads exist, but each tracker and underlying dataset can have different scope, inclusion thresholds and terms. The Global Solar Power Tracker page states CC BY 4.0 applies to qualifying data but explicitly identifies TransitionZero-sourced rows (TZ ID) as CC BY-NC 4.0. No mixed-license dataset has been imported until restricted rows can be reliably excluded and all attribution fields retained. |
| IEA Africa Electricity Grids Explorer | African grid assets and possibly substations | Public GIS explorer, but underlying dataset availability, exact asset coverage and reuse/redistribution terms were not verified for this build. Not integrated. |
| Geofabrik OSM regional extracts | Offline or regional OSM infrastructure data | Candidate for future offline acquisition. Current implementation uses live Overpass queries and cache; no extract is downloaded in 1.1. ODbL obligations still apply. |
| Infrapedia / TeleGeography | Submarine cable routes, landing stations, data centres and connectivity metadata | Not integrated. Public accessibility does not establish free redistribution or commercial reuse rights; licensing, access and redistribution conditions were not verified as compatible. |
| CAIDA | Internet topology and research datasets | Not integrated. Logical AS/BGP relationships are not physical cable routes, and dataset-specific access/reuse terms require separate review. |
| PeeringDB | Data-centre and internet-exchange metadata | Removed from the implementation. Its terms are not suitable for assuming unrestricted commercial use. Context uses OSM-mapped physical assets only; coverage is incomplete. |
| ADS-B.fi | Alternate live aircraft feed and registration-related search | Removed. Published terms restrict use to personal/non-commercial activity, which is incompatible with assuming unrestricted commercial use of Context. |
| OpenSky Network aircraft database/API | Aircraft metadata and positions | Not integrated. Access and data reuse conditions have not been established as compatible with the project's no-registration/no-paid-service and intended-use constraints. |
| FAA civil aircraft registry | US civil registration/manufacturer/model fields | Candidate for a future US-only lookup after a privacy and data-field review. It is not a global registry and does not cover all military/foreign aircraft. Context 1.1 does not claim to query it. |


### Global Energy Monitor — specific solar tracker finding

The official Global Solar Power Tracker page reports a February 2026 dataset release and worldwide facility-level solar records. It states that operating utility-scale solar coverage is comprehensive down to 1 MW, while non-operating/prospective coverage has higher inclusion thresholds. The page also distinguishes exact from approximate locations and explicitly states that rows with a TransitionZero `TZ ID` are distributed under CC BY-NC 4.0, while CC BY 4.0 applies where the GEM licence applies. This is a mixed-licence dataset. Context 1.1 does not import it until the download format and a reliable exclusion of all CC BY-NC rows can be verified; the app must not accidentally redistribute non-commercial records. Reference: https://globalenergymonitor.org/projects/global-solar-power-tracker

## 4. Coverage by requested infrastructure class

| Class | Context 1.1 source | Current confidence / gap |
|---|---|---|
| Airports and airfields | OSM + OurAirports | Wider point coverage than OSM alone; community data is not guaranteed complete or current. |
| Seaports and major harbours | OSM | Depends on mapped `industrial=port`, `landuse=port`, harbour and related tags. No complete global port dataset integrated. |
| Land border crossings | OSM | Only explicit mapped border-control/crossing features. Not all physical crossing points are mapped. |
| Solar, wind, hydro, bioenergy, geothermal | OSM | Coverage depends on local mapping and tags. GEM candidate not integrated. |
| Oil, gas, coal, nuclear facilities | OSM | Coverage depends on local mapping and tags. GEM candidate not integrated. |
| Pipelines, refineries, substations, LNG terminals, storage facilities | OSM | Actual mapped features only. Status, resource and capacity metadata are frequently absent. No inferred route or facility link is created. |
| Data centres | OSM only | Sparse and uneven coverage. Data Centres are the only current Comms Infrastructure sublayer; no complete open global source verified. |
| IXPs, telecom towers, submarine fibre cables and cable landing points | Removed from 1.1.1 | Not queried, acquired, cached or rendered. No substitute source is to be introduced. |

## 5. Access, rate limits and operating assumptions

- No integrated source requires an API key, paid plan or mandatory user registration.
- Public Overpass services are shared community infrastructure. The application uses bounded queries, cache reuse and endpoint failover, but users may encounter throttling or temporary unavailability.
- ADS-B.lol's official OpenAPI describes a 500-request per-IP fixed 24-hour provider window, not a midnight-UTC reset. Context applies a lower rolling 400-request/24h allowance in both client and server; client request timestamps persist in browser local storage, and server request timestamps plus provider cooldown persist in SQLite. This remains a per-install local safeguard, not an aggregate counter across separate Context installations sharing one public IP.
- The application must show partial coverage and provider errors rather than silently treating unavailable data as empty.
- No source is represented as globally complete. Missing records are a data-coverage gap, not proof that an asset does not exist.

## 6. Licence and attribution obligations

- OSM-derived database material: retain attribution and comply with ODbL 1.0, including share-alike obligations where applicable.
- OurAirports: public-domain source data; retain source credit.
- ADS-B.lol: retain attribution and review ODbL 1.0 obligations before redistributing derived database material.
- Other candidate sources: do not integrate until the exact dataset licence and reuse conditions are verified.
- The source catalogue in `server.py` and source metadata in map popups are the operational record. This document records why sources were accepted, rejected or deferred.

## 7. Reference links

- OpenStreetMap copyright/licence: https://www.openstreetmap.org/copyright
- Overpass public instances and policies: https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances
- OurAirports downloads and data notes: https://ourairports.com/data/
- OurAirports public dataset repository: https://github.com/davidmegginson/ourairports-data
- ADS-B.lol open data API: https://www.adsb.lol/docs/open-data/api
- ADS-B.lol interactive API schema: https://api.adsb.lol/openapi.json
- ADS-B.fi terms: https://www.adsb.fi/terms
- PeeringDB terms: https://www.peeringdb.com/terms
- Global Energy Monitor downloads: https://globalenergymonitor.org/download-data
- IEA Africa Electricity Grids Explorer: https://www.iea.org/data-and-statistics/data-tools/africa-electricity-grids-explorer
- FAA aircraft type designators: https://www.faa.gov/documentLibrary/media/Order/2024-04-29_FAA_Order_JO_7360.1J_Aircraft_Type_Designators--post.pdf


## 9. Live provider smoke-test evidence — 29 December 2026

GitHub Actions run `52451265170` executed the live provider smoke test successfully. The Overpass endpoint returned HTTP 200 in 1.39 seconds and 266 elements across the deliberately separate representative test boxes:

| Layer | Returned mapped elements |
|---|---:|
| Airports (Uganda test box) | 8 |
| Ports (Kenya coast test box) | 2 |
| Border crossings (Uganda test box) | 11 |
| Gas pipelines (Germany test box) | 133 |
| Energy storage (Germany test box) | 103 |
| Submarine cables (Mozambique Channel test box) | 0 |
| Cable landing stations (Mozambique Channel test box) | 0 |
| Internet exchanges (Nairobi test box) | 0 |
| Data centres (Germany test box) | 9 |

The zero counts mean no matching OSM features were returned in those particular test boxes. They do not establish that the assets do not exist or that OSM has no records elsewhere. The user subsequently removed submarine-cable routes, cable landing points, IXPs and telecom towers from 1.1.1 scope; no further acquisition or substitute source is required for those categories.

The OurAirports CSV endpoint also passed. The public-domain feed returned 52 airport records in the London-area test bounding box and included London Heathrow Airport. This validates the current download and parsing path for that test, not global completeness or an independent operational audit of every record.

The provider results are an availability and sample-coverage snapshot. OSM completeness, data accuracy, provider capacity and future endpoint availability remain variable.

A later validation run (`52451798507`) could not reach Overpass because the GitHub-hosted runner reported `[Errno 101] Network is unreachable`. A subsequent run (`52453610860`) recovered and returned HTTP 200 with 266 elements in the same representative test areas. OurAirports remained live. The temporary runner-network failure was not interpreted as an empty OSM response.


## 8. Outstanding source gaps

1. No complete global tail-number registry is integrated. Asset Finder performs an exact registration query against ADS-B.lol's current receiver observations; coverage remains limited to aircraft currently received by its network.
2. No complete open global dataset for Data Centres was verified; Data Centres remain OSM-only with sparse coverage. Submarine cables, cable landing points, IXPs and telecom towers are removed from 1.1.1 scope.
3. No global completeness claim can be made for energy infrastructure, seaports or land border crossings from OSM.
4. GEM and IEA GIS remain candidates pending exact dataset licence, coverage and update-cadence verification.
5. Provider smoke tests must be read alongside these limitations; a successful request validates endpoint access for that run, not global completeness.
