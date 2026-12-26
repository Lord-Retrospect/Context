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

## Validation
Automated JavaScript, Python, event-classification, browser, provider-smoke and archive-integrity results are pending the 0.8.5 validation workflow. User acceptance remains pending.
