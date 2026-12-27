# Context 0.9.0 — infrastructure source assessment

## Primary source
OpenStreetMap via public Overpass instances. Requests are generated for selected layer identifiers and bounded geographic tiles covering the visible map viewport.

## Corrective selector coverage
- Energy storage: storage tanks, industrial storage, tagged oil/gas/LNG storage and tank-farm objects.
- Data centres: telecom=data_center, building=data_center and man_made=data_centre.
- Telecom towers: communications towers and tagged mobile-phone masts.
- Internet exchange points: telecom=exchange and internet_exchange=yes.
- Submarine cables: underwater/undersea communication lines and submarine cable seamark classifications.
- Cable landing stations: telecom=cable_landing_station.

## Metadata
The response retains content, resource, storage, plant:source, man_made, building and internet_exchange tags where supplied by OSM. Storage resource descriptions are only as reliable as the source tags.

## Constraints
- No paid API key or subscription is required.
- Overpass instances are shared community services with provider-specific capacity, cooldowns and rate limits.
- OSM mapping completeness and tag quality vary by geography.
- Line geometry is required for pipelines and submarine cables; a point-only import cannot represent a route.
- A successful request with zero features means only that no matching objects were returned for that query and viewport.
- Global Energy Monitor and Geofabrik downloads may supplement local imports, subject to dataset-specific licensing and ODbL attribution/share-alike requirements.


## 0.9.0 map-rendering correction

Version 0.9.0 does not change the public infrastructure data providers or their licence terms. It corrects MapLibre geometry filters that prevented valid infrastructure GeoJSON from being registered as map layers. The data path remains bounded viewport-based OpenStreetMap/Overpass synchronisation plus local GeoJSON/CSV import. Live provider availability and mapped feature coverage must be tested independently from MapLibre fixture rendering.
