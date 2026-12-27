# Context 0.9.1 — build specification

## Requirements
1. Keep approved Ports, Energy and Communications layers except Marine Energy, removed from the active catalogue.
2. Retain submarine cables using documented underwater OSM route tags; do not bundle non-commercial TeleGeography-derived archives.
3. Use gas-only pipeline selectors and expose operational status.
4. Render gas pipelines green when explicitly operational, orange when explicitly damaged/inoperable/under construction, and neutral grey when status is unknown.
5. Render submarine communications cables in gold.
6. Cluster infrastructure point features; preserve line and polygon geometry.
7. Make every infrastructure feature selectable, including symbol points, lines and polygons. Cluster clicks expand to underlying features.
8. Display available asset metadata: ownership, operator, stored resource, feedstock source, cable endpoints, length, capacity, status, provenance and licence.
9. Exclude generic storage tanks without an identified stored resource.
10. Correct port, border-crossing and internet-exchange selectors.
11. Reduce simultaneous Overpass requests and preserve cached data during provider outages.
12. Increase infrastructure icon size by at least 1.3x at every prior zoom stop.
13. Preserve existing caches, imports, user preferences, SQLite records and browser data.
14. Run Edge and Chromium browser acceptance, Python regression, JavaScript syntax, package integrity and extracted-launch checks.

## Source policy
Prefer downloadable, redistributable datasets and local imports. Record source, dataset date, licence, retrieval date, feature count and geometry coverage. Never infer missing asset details. Do not use CC BY-NC-SA data as a default for a potentially commercial application.
