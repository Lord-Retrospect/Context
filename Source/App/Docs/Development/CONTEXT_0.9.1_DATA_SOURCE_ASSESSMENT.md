# Context 0.9.1 — infrastructure data-source assessment

| Layer | Primary source | Supplement | Caveat |
|---|---|---|---|
| Airports / airfields | OurAirports downloads | OSM | Community and extract coverage varies |
| Seaports | OSM industrial=port, harbour and seamark tags | Licensed port datasets | Mapping completeness varies |
| Land border crossings | OSM barrier=border_control | None confirmed | Can include internal checkpoints; no complete global source established |
| Renewable generation | Global Energy Monitor trackers | OSM | Major facilities; not a census of small assets |
| Oil, gas, coal and nuclear facilities | Relevant GEM trackers | OSM | Tracker scope and coverage vary |
| Gas pipelines | GEM Global Gas Infrastructure Tracker | OSM gas-substance pipeline routes | Transmission focus; route precision varies |
| Refineries / LNG terminals | GEM oil and gas trackers | OSM | Dataset-specific licence must be checked |
| Substations | OSM power=substation | Regional open utility data | Community mapped and incomplete |
| Resource-identified storage | GEM oil/gas datasets | OSM content/substance tags | Generic tanks excluded; feedstock metadata often absent |
| Data centres / telecom towers | OSM telecom/man_made tags | Licensed open facility datasets | Mapping completeness varies |
| Submarine cables | OSM communication=line, submarine=yes, underwater location and seamark cable tags | None bundled | Historic Open Undersea Cable Map archive is CC BY-NC-SA 3.0; TeleGeography current data requires annual licence |
| Cable landing stations | OSM telecom=cable_landing_station | Regional open datasets | Mapping completeness varies |
| Internet exchanges | OSM telecom=internet_exchange | PeeringDB subject to acceptable-use terms | Do not query generic telephone exchanges |

## Licence controls
- Global Energy Monitor datasets are downloaded through its data portal; confirm each tracker licence and attribution before redistribution.
- OurAirports data is publicly downloadable; preserve source credit and retrieval date.
- OpenStreetMap is ODbL; retain attribution and assess share-alike obligations for distributed derived databases.
- The Open Undersea Cable Map archive is non-commercial and is not included.
- TeleGeography detailed current data is commercially licensed; do not scrape or redistribute without a licence.
- PeeringDB acceptable-use terms should be reviewed before use as a commercial data dependency.

A source is considered operational only after a real response is received, parsed, cached and rendered for a representative query. Empty responses do not establish absence.
