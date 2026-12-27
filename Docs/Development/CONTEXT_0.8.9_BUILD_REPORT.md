# Context 0.8.9 — build report

**State:** Implementation in progress; automated validation not yet confirmed.
**Branch:** `context-0.8.9-dev`
**Baseline:** `context-0.8.8-dev` commit `6ea0beb0d5f687d0c31a2fb548077ba6290f9302`

## Diagnosis
Source inspection confirmed that the 0.8.8 manual Sync Now workflow ended after map style, vector tile, raster overlay and cache stages, explicitly reporting that infrastructure remained excluded. This contradicted the enabled infrastructure feature flag and the checkbox-triggered scheduler. The 0.8.9 manual sync now calls the infrastructure scheduler for enabled layers.

Other source-level corrections include duplicate drag-handle prevention, full terrestrial event subtype filtering, combined conflict filters, popup theme, workspace layout and additional OSM storage/comms selectors.

## Changes made
- Manual synchronisation invokes enabled infrastructure layers.
- Server preserves additional OSM tags and expands storage/comms selectors.
- Events filters use terrestrial subtype classification.
- Conflict Monitoring filters by location, type and time while retaining grouping/newest-first sorting.
- Dashboard drag-handle deduplication includes subwidget handles.
- Workspace and popup CSS amended.
- Map language readiness helper retries label application after style settlement.
- Application title, server health version and VERSION.txt set to 0.8.9.

## Visual assets
The exact supplied logo and master icon catalogue are available in the working session, but their binary inclusion in the GitHub source/package has not yet been verified. Do not treat branding acceptance as passed until the two exact assets are present in the repository and package. The build workflow must fail if required assets are missing.

## Testing status
Pending GitHub Actions execution on the 0.8.9 branch. Live Overpass coverage and user installation testing remain separate acceptance steps.
