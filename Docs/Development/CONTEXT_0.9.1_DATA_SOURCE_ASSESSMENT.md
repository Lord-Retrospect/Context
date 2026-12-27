# Context 0.9.1 — infrastructure data-source assessment

| Layer | Primary source | Supplement | Coverage / caveat | 0.9.1 handling |
|---|---|---|---|---|
| Airports / airfields | OurAirports downloadable public data | OSM | Global dataset; local import preferred | Retain; current runtime OSM sync also available |
| Seaports | OSM industrial=port, harbour and seamark tags | Licensed port datasets where available | Community mapping varies | Retain; corrected selectors |
| Land border crossings | OSM barrier=border_control | None confirmed | May include internal checkpoints; no complete global source established | Retain as provisional, inspect returned tags and coverage |
| Wind / solar / hydro / bioenergy / geothermal | Global Energy Monitor trackers | OSM | Strong major-facility coverage; not a complete census of small assets | Retain; local dataset import plus OSM |
| Oil / gas / coal / nuclear facilities | Relevant GEM trackers | OSM | Tracker scope and geographic completeness vary | Retain; distinguish extraction from generation |
| Gas pipelines | GEM Global Gas Infrastructure Tracker | OSM gas-substance pipeline routes | Transmission focus; route precision varies | Retain; line-only and status-coloured |
| Refineries / LNG terminals | GEM oil/gas infrastructure trackers | OSM | Dataset access/download and licence must be recorded | Retain |
| Substations | OSM power=substation | Regional open utility data | Community-mapped; incomplete in many areas | Retain with coverage caveat |
| Resource-identified storage | GEM oil/gas facility data | OSM explicit content/substance/storage tags | Generic tanks excluded; feedstock metadata often unavailable | Retain only identified resource records |
| Data centres / telecom towers | OSM documented telecom / man_made tags | Open facility datasets where licensed | Mapping completeness varies | Retain with source-health diagnostics |
| Submarine cables | OSM communication=line, submarine=yes, underwater location, seamark cable tags | Historical Open Undersea Cable Map archive (CC BY-NC-SA 3.0) | Historical archive is non-commercial; TeleGeography current dataset is annual commercial licence | Retain OSM routes; do not bundle non-commercial archive |
| Cable landing stations | OSM telecom=cable_landing_station | Open regional datasets | Mapping completeness varies | Retain |
| Internet exchange points | OSM telecom=internet_exchange | PeeringDB subject to its acceptable-use terms | Do not query generic telephone exchanges; PeeringDB commercial-use restriction must be checked | Retain corrected OSM selector |
| Marine energy | No dependable comprehensive source established in this assessment | None | Insufficient global source confidence | Remove from active catalogue |

## Licence and acquisition controls
- Global Energy Monitor datasets are downloadable through its data portal. Confirm each dataset's licence and attribution requirements before redistribution or bundling. Use the app's local GeoJSON/CSV import workflow and retain provenance metadata.
- OurAirports publishes downloadable airport data under a public-domain dedication; retain attribution/source URL and retrieval date in the import metadata.
- OpenStreetMap data is ODbL. Preserve attribution and assess share-alike obligations for any distributed derived database.
- The Open Undersea Cable Map GitHub archive republishes historical TeleGeography data under CC BY-NC-SA 3.0. It is excluded from the default application data path because the licence is non-commercial.
- TeleGeography's current geocoded cable data is available under an annual licence; do not scrape or redistribute it without a licence.
- PeeringDB's acceptable-use policy restricts commercial use; do not make it a required commercial data dependency without policy clearance.

## Verification standard
A source is considered operational for a layer only after a real response is obtained for a representative geographic query, parsed into the expected geometry, validated for required identifying metadata, cached and rendered. Fixture tests establish code behaviour, not live source availability or geographic completeness.
