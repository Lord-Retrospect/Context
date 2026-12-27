# Context 0.8.9 — build specification

## Purpose
Correct defects found during independent testing of Context 0.8.8 while preserving the existing local data model, caches and application architecture.

## Approved scope
1. Correct manual synchronisation so enabled infrastructure layers are included.
2. Improve OSM selectors and feature metadata for energy storage and communications assets.
3. Reapply the saved/default English map-label expression after initial map style settlement and style replacement.
4. Remove duplicate window drag handles.
5. Left-align window headers, map controls and layer rows; expand the workspace into available viewport width.
6. Expand Events filtering to all terrestrial event categories, with combined event type and time-window filtering.
7. Add Conflict Monitoring location, conflict type and time-window filters; preserve location grouping and newest-first ordering.
8. Apply black-and-gold styling to MapLibre selection and cluster pop-ups.
9. Replace the application logo and map marker assets with the exact user-supplied logo and icon catalogue.

## Functional requirements
- Manual Sync Now must invoke the infrastructure scheduler for enabled infrastructure layers only.
- Sync reporting must distinguish successful, cached, failed and cooldown tile checks and display per-layer feature counts.
- Infrastructure requests must remain bounded to the current viewport and respect public-provider rate limits.
- No global Overpass query or paid API is introduced.
- Events filters must use the existing terrestrial event classification function.
- Conflict filters must combine without breaking newest-first ordering or location grouping.
- User cache and imported data must be preserved.

## Acceptance criteria
See `CONTEXT_0.8.9_ACCEPTANCE_REGISTER.md`.

## Known constraints
OpenStreetMap coverage and tagging vary by region. An empty response is not proof of absence. Public Overpass services can rate-limit or reject large requests. The full browser console dump was not available; diagnosis uses source inspection and targeted reproduction/CI tests.
