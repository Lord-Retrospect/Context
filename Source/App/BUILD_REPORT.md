# Context 0.8.5 — Build report

Status: implementation committed; automated validation pending. User acceptance pending.

## Delivered
- New map hierarchy: Conflict Records, Terrestrial Events and Aerospace.
- Fourteen terrestrial event-type layers, with parent and child checkbox selection and indeterminate partial states.
- Aircraft hierarchy with Military subtypes and Tracked Orbital Objects hierarchy with six ordered satellite categories.
- Event-type classification across NASA/EONET natural events and weather alerts from Uganda DMS CAP, GDACS and NOAA / NWS.
- Weather-alert details identify event type and issuing source.
- Icebergs are classified under Sea and Lake Ice.
- New vector event icons include snowflake, heat-wave, industrial hazard, tsunami wave, falling rocks, red water droplet, dust cloud, ice cube and thermometer.
- Existing Floods, Earthquakes, Volcanoes, Wildfires and Severe Storms artwork retained.
- Legacy selection migration and persistence for military and orbital subtypes.

## Preservation
No cache clearing, IndexedDB deletion, SQLite deletion, pin reset or user-data deletion is introduced. The existing map icon atlas and orbital marker rendering remain. The portable package excludes local data.

## Validation results

- GitHub Actions run #35: **passed** — https://github.com/Lord-Retrospect/Context/actions/runs/51974769470
- JavaScript syntax and focused terrestrial-event/layer-control checks: passed.
- Python regression suite: **105 tests passed**.
- Browser acceptance: **Microsoft Edge passed; Chromium passed**, including map display/cache, event-layer hierarchy and radius-circle address entry.
- Radius-circle address field: exactly one address input, placeholder `Paste address`; browser test confirmed one geocoding request for the entered address. Coordinate export remains a separately labelled longitude/latitude function.
- Live-provider smoke checks: **38 passed, 4 archived indicators** (World Bank CO2-per-capita and commercial-energy-consumption indicators for WLD and UGA). These are unavailable/archived source indicators, not application-test failures. Other checked provider endpoints passed.
- Candidate archive: ZIP integrity passed; SHA-256 generated and verified during packaging. The package excludes local user data.
- User acceptance: **pending** — the user must test this candidate.
