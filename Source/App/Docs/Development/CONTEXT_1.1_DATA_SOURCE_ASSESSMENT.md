# Context 1.1 — public data-source assessment

**Status:** Initial evidence review; implementation gates remain open.  
**Baseline:** Context 1.0, release archive SHA-256 `fed0b50a6d3d54ad93195bb062ace952679b995c1b327c8937e078cecb909172`.  
**Policy:** No paid APIs, subscriptions, mandatory user accounts, API keys, or non-commercial-only datasets. Public access does not by itself establish a reusable licence.

## Findings

| Domain | Candidate | Access / licence evidence | Coverage and limitations | Decision |
|---|---|---|---|---|
| Airports and airfields | OurAirports daily CSV | Public-domain data; no account required for downloads. | Global community-maintained airport/aerodrome records; explicitly not guaranteed accurate or fit for purpose. Runways/frequencies are separate datasets. | **Admit**, with provenance, date and community-data caveat. Use OSM for tags/geometry not present in the CSV. |
| Seaports and land border crossings | OpenStreetMap via bounded Overpass queries | OSM data under ODbL; attribution and database obligations apply. Public Overpass instances are shared community services with fair-use/rate constraints. | Global mapped coverage varies. Port/harbour and border-control tags are not uniformly complete. | **Admit**, classify only explicit qualifying tags; retain exact geometry and source IDs. |
| Energy facilities | OpenStreetMap; Global Energy Monitor downloads; IEA Africa GIS catalogue / World Bank Africa Electricity Grids Explorer | GEM describes its downloads as open-access, but each dataset's own terms must be checked before redistribution. IEA catalogue states CC BY 4.0; catalogue page updated 27 Mar 2024. | GEM offers global facility/resource trackers; update cadence and geometry differ by tracker. IEA/World Bank grids focus on Africa/Middle East and some datasets date to 2020. | **Conditional admit** by dataset after licence and file-level metadata verification. OSM can be used immediately under ODbL. No extrapolation to missing areas. |
| Submarine fibre cables | OpenStreetMap cable routes/landing stations | OSM/ODbL is admissible where mapped geometry and tags exist. | Global coverage likely incomplete; routes may be absent or only partially represented. | **Admit only verified OSM features**. Do not use TeleGeography-derived public repositories under CC BY-NC-SA 3.0 in this product. |
| Submarine cable reference datasets | Historical TeleGeography exports mirrored on GitHub | Identified repositories state CC BY-NC-SA 3.0. | Historical and stylised routes; not precise cable routes. | **Reject**: non-commercial restriction conflicts with the no-assumed-commercial-rights rule; route geometry is stylised. |
| Data centres / IXPs / telecom towers | OpenStreetMap | ODbL; public Overpass, no app key. | Data centre, exchange and tower tagging is uneven; owner/operator fields may be missing. | **Admit** explicit OSM features only. |
| PeeringDB | Public guest API | PeeringDB describes itself as public but its acceptable-use policy prohibits commercial use. | Facility and network records are useful, but the use restriction is disqualifying absent written permission. | **Do not integrate** as a Context data dependency. Do not use to populate commercial service. |
| Aircraft positions | ADS-B.lol | ODbL 1.0; no-key access currently documented at 500 requests/day/IP; 429 responses include Retry-After. | Community receiver coverage; uneven, especially oceans/remote areas. ADS-B/MLAT/TIS-B data quality differs. Not global guaranteed coverage. | **Admit with strict daily budget, caching, attribution and transparent partial coverage.** No claim of full-world live coverage. |
| Aircraft metadata | ADS-B.lol decoded fields; national civil aviation registries; FAA downloadable registry | ADS-B.lol feed includes registration/type/operator/description fields when received. FAA registry is a free daily CSV/ZIP, but covers US registrations and may contain personal data. OpenSky aircraft database page says the dataset is unlicensed and supplied as-is. | No single verified, globally complete, consistently licensed aircraft registry was established. Tail numbers may be absent or masked; military metadata may be incomplete. | **Use feed-provided metadata first**. Add country registry datasets only after licence, privacy and field mapping checks. Do not use OpenSky's unlicensed database as a production dependency. Unknown stays unknown. |
| Aircraft role/type enrichment | Open-aircraft type references and official public references | Each source requires independent licence/provenance review. | Type designators do not establish the specific operator, military status, or operating country. | **Conditional**. Classification must be supported by explicit type/model/description evidence; retain confidence and source. |
| Natural events | Existing USGS, NASA EONET, WMO/CAP, GDACS and national feeds | Existing 1.0 source register and provider terms retained. | Different event schemas, spatial accuracy and update cadences. | Preserve current acquisition and record provenance; add composite presentation only, not synthetic records. |

## Important provider constraints

### ADS-B aircraft coverage
The current 1.0 backend clamps each query to 250 NM and the browser samples a small fixed grid. This is an application limitation layered on top of provider constraints. ADS-B.lol currently documents 500 keyless requests/day/IP and volunteer-receiver coverage; therefore removing the app's fixed sampling limit does not create global coverage or unlimited query capacity. The 1.1 implementation must:
- Tile the visible viewport into overlapping requests no larger than the provider's documented radius.
- Cache successful tiles and avoid repeat requests.
- Maintain a daily request budget and respect Retry-After/cooldown.
- Report requested, cached, fetched, failed and unqueried tiles separately.
- Never describe unsampled or receiver-empty areas as confirmed empty.
- Use the source's actual receiver coverage; no inference that an aircraft is absent.

### Submarine cables
The accessible historical TeleGeography-derived GeoJSON repositories identify CC BY-NC-SA 3.0 terms and stylised rather than actual route paths. They are excluded. Context will show only cable geometries with an admissible licence and source provenance. If OSM does not provide sufficient route coverage, the correct result is a documented data gap, not invented straight-line paths or an unlicensed copy.

### Energy data
GEM's catalogue describes open-access downloads, but the top-level download page does not itself settle the licence for every individual tracker. Each file's licence, update date, field definitions and redistribution conditions must be recorded before inclusion. The IEA Africa GIS catalogue identifies CC BY 4.0, but its latest listed update is March 2024 and some component datasets have older temporal coverage. Static regional datasets must display source date and cannot be presented as live.

## Source links and evidence

- ADS-B.lol API and limits: https://www.adsb.lol/docs/open-data/api
- ADS-B.lol free access and ODbL: https://www.adsb.lol/docs/open-data/free-adsb-api
- ADS-B.lol coverage and accuracy caveats: https://www.adsb.lol/docs/ads-b-faq
- OpenStreetMap API policy: https://operations.osmfoundation.org/policies/api/
- Overpass instance guidance: https://wiki.openstreetmap.org/wiki/Overpass_API
- OurAirports public-domain data: https://ourairports.com/data/
- Global Energy Monitor downloads: https://globalenergymonitor.org/download-data
- IEA Africa GIS catalogue and CC BY 4.0: https://www.iea.org/data-and-statistics/data-tools/africa-gis-catalogue-for-energy-planning
- Historical TeleGeography-derived dataset licence: https://github.com/stevesong/open_undersea_cable_map
- PeeringDB acceptable-use statement: https://docs.peeringdb.com/
- FAA releasable aircraft database: https://www.faa.gov/licenses_certificates/aircraft_certification/aircraft_registry/releasable_aircraft_download/
- OpenSky aircraft database licence caveat: https://opensky-network.org/data/aircraft

## Outstanding research gates
1. Inspect the individual GEM tracker download pages and verify each file's licence, date, schema and download URL.
2. Verify the exact OSM tags and geometry handling for pipelines, submarine cables, cable landing stations, substations, storage, LNG, seaports and border crossings against current OSM data.
3. Verify whether a suitable global aircraft metadata source exists with a clear reusable licence; otherwise use provider-supplied fields and public references with explicit uncertainty.
4. Test live public endpoints from GitHub Actions and record current status/coverage. CI access is not proof of sustained provider availability.
5. Do not enable PeeringDB or non-commercial submarine cable data without a new documented rights basis.
