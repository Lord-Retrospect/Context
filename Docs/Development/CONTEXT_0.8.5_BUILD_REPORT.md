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
- JavaScript syntax: pending CI.
- Python compilation and regression suite: pending CI.
- Event-classification unit tests: pending CI.
- Edge and Chromium browser acceptance: pending CI.
- Live-provider smoke checks: pending CI; provider availability will be reported separately.
- Candidate ZIP integrity and SHA-256: pending CI.
- User acceptance: pending user testing.

Do not treat this candidate as a final release until the automated validation report is complete and the user has tested it.
