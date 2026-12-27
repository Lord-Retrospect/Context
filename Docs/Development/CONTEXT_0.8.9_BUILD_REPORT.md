# Context 0.8.9 — build report

**State:** Corrective implementation complete; candidate validation is being finalised.
**Branch:** `context-0.8.9-dev`
**Baseline:** `context-0.8.8-dev` commit `6ea0beb0d5f687d0c31a2fb548077ba6290f9302`

## Diagnosis
Source inspection found stale 0.8.8 UI copy claiming infrastructure was deferred, despite 0.8.9 enabling infrastructure and the manual Sync Now workflow invoking the bounded infrastructure scheduler for enabled layers. The stale status and description have now been corrected.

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
The repository contains the replacement logo at `Source/App/assets/context-logo-new.webp` and the replacement map icon atlas at `Source/App/assets/context-map-icons.png`. The package workflow requires both files. The visual convention and category register are documented in `Docs/Design/CONTEXT_MASTER_ICON_CATALOGUE.md` and `Docs/Development/CONTEXT_0.8.6_ICON_REGISTER.md`.

## Validation and user testing
The previous workflow failed on three inherited 0.8.3 assertions that still expected 0.8.8 release identity and legacy orbital icon identifiers. Those assertions have been updated to verify 0.8.9 identity and the current satellite classification/icon implementation. The new candidate still requires a fresh workflow run. Live Overpass coverage remains geography- and provider-dependent. Independent installation and visual acceptance are the user's next test stage.
