# Context 0.8.5 — Build report

Status: implementation committed to `context-0.8.5-dev`; automated validation pending. This is not yet a user-accepted release.

## Delivered in this candidate
- Replaced the Events / Aircraft & Space menu with Conflict Records, Terrestrial Events and Aerospace.
- Added the 14 approved terrestrial event categories and hierarchical parent/child checkboxes with indeterminate partial-selection states.
- Reordered satellite subcategories from shortest label to longest label.
- Added independent military aircraft subtype filters.
- Added event-type classification for NASA/EONET natural events and weather alerts from Uganda DMS CAP, GDACS and NOAA / NWS.
- Added source attribution and event-type details to weather-alert information panels.
- Classified iceberg events under Sea and Lake Ice.
- Added original vector icons for the new terrestrial categories, including an ice cube for Sea and Lake Ice and a red water droplet for Water Color.
- Retained existing Floods, Earthquakes, Volcanoes, Wildfires and Severe Storms icon assets.
- Added legacy layer-selection migration and persistence for military aircraft and orbital subcategories.

## Preservation
- No IndexedDB deletion, localStorage clearing, SQLite reset or user-data deletion was introduced.
- Existing map icon atlas, orbital marker treatment, deferred infrastructure cache records and unrelated application functionality are retained.
- Candidate packaging excludes the local data directory.

## Validation status

- GitHub Actions run #35: **passed** — https://github.com/Lord-Retrospect/Context/actions/runs/51974769470
- JavaScript syntax and focused terrestrial-event/layer-control checks: passed.
- Python regression suite: **105 tests passed**.
- Browser acceptance: **Microsoft Edge passed; Chromium passed**, including map display/cache, event-layer hierarchy and radius-circle address entry.
- Radius-circle address field: exactly one address input, placeholder `Paste address`; browser test confirmed one geocoding request for the entered address. Coordinate export remains a separately labelled longitude/latitude function.
- Live-provider smoke checks: **38 passed, 4 archived indicators** (World Bank CO2-per-capita and commercial-energy-consumption indicators for WLD and UGA). These are unavailable/archived source indicators, not application-test failures. Other checked provider endpoints passed.
- Candidate archive: ZIP integrity passed; SHA-256 generated and verified during packaging. The package excludes local user data.
- User acceptance: **pending** — the user must test this candidate.

Do not treat the candidate as user-accepted until the user has tested it.
