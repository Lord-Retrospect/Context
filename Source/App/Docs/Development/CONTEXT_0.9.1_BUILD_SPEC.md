# Context 0.9.1 — build specification

## Requirements
1. Keep the approved Ports, Energy and Communications layers except Marine Energy, removed from the active catalogue.
2. Use OSM underwater route tags for submarine cables; do not bundle non-commercial TeleGeography-derived archives.
3. Restrict pipelines to natural gas and expose operational status.
4. Render explicitly operational gas pipelines green, damaged/inoperable/under-construction pipelines orange, and unknown status neutral grey.
5. Render submarine communications cables gold.
6. Cluster infrastructure points while preserving line and polygon geometry.
7. Make every infrastructure point, line and polygon selectable; cluster clicks expand to underlying points.
8. Display available ownership, operator, resource, feedstock, cable connections, length, capacity, status, provenance and licence metadata.
9. Exclude storage facilities without an identified stored resource.
10. Correct port, border-crossing and internet-exchange selectors.
11. Reduce simultaneous Overpass requests and preserve cached data during provider outages.
12. Increase infrastructure icon size to at least 1.3x at each previous zoom stop.
13. Preserve caches, imports, preferences, SQLite records and browser data.
14. Validate regression behaviour, browser rendering, live sources, package integrity and extracted launch.

## Source policy
Prefer downloadable, redistributable datasets and local imports. Record source, dataset date, licence, retrieval date, feature count and geometry coverage. Never infer missing asset details. Do not use CC BY-NC-SA data as a default for a potentially commercial application.
