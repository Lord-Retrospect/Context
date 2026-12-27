# Context 0.9.0 — corrective build report

## Objective

Correct the Situation Map layer-control presentation and restore rendering of Ports, Energy Infrastructure and Comms Infrastructure after the 0.8.9 user test exposed map-layer registration errors.

## Confirmed root cause

The supplied browser console reported repeated MapLibre errors of the form:

`filter: Expected 2 arguments, but found 3 instead`

The 0.8.9 implementation used expressions equivalent to:

```js
['in', ['geometry-type'], 'Point', 'MultiPoint']
```

In the installed MapLibre version, the expression form of `in` takes exactly two arguments. The extra geometry-type values caused layer validation to fail. Subsequent `Cannot style non-existing layer` messages were downstream effects: the corresponding layer had not been registered.

The same malformed expression was used for point, line and polygon layers and in the infrastructure symbol layer. This prevented all affected infrastructure categories from displaying, irrespective of whether valid GeoJSON had been returned.

## Implemented corrections

### MapLibre geometry filters
- Replaced point, line and polygon filters with valid two-argument `in` expressions using a literal array of geometry types.
- Applied the correction to the infrastructure line, fill, point and approved-icon symbol layers.
- Preserved geometry semantics: routes remain lines, facility footprints remain polygons, and point assets remain point markers.

### Map controls
- Removed the squeezed two-column arrangement that placed parent checkboxes beside nested disclosure controls.
- Restored a single-column, left-aligned hierarchy.
- Widened the controls popover, constrained it to the available viewport, and disabled horizontal overflow.
- Kept vertical scrolling available for the full layer catalogue.
- Increased control icon size to 30 CSS pixels and aligned checkbox, icon and label in a consistent grid.
- Added approved atlas icons to individual Ports, Energy and Comms layer rows.

### Map marker legibility
- Increased infrastructure symbol size progressively with zoom.
- Increased individual asset marker sizes at low, medium and high zoom.
- Increased cluster icon size while retaining the cluster circle and count.
- Scaled sprite offsets to the atlas cell dimensions after increasing the rendered glyph size.

### Data and cache safety
- Kept the existing persistent cache namespace and infrastructure cache records.
- Kept bounded viewport-based Overpass synchronisation and local GeoJSON/CSV imports.
- Did not clear localStorage, IndexedDB, SQLite, map preferences, imported datasets or user records.
- Did not introduce paid data APIs.

## Infrastructure source behaviour and limitations

The app requests only enabled infrastructure categories for bounded tiles covering the current map viewport. It uses public Overpass providers with fallback/cooldown logic. Empty results can mean no matching OSM objects are mapped in that viewport; they do not prove the physical asset is absent. OSM tag completeness varies, and shared public Overpass providers can rate-limit or become unavailable.

The corrected browser test uses fixture GeoJSON to prove that MapLibre accepts the point/line/fill layer definitions and registers them. This is not a live-provider test and does not establish live geographic coverage. The final CI report will distinguish browser fixture validation from live Overpass availability.

## Console messages outside the root cause

- Satellite API HTTP 502 responses concern the separate satellite data service.
- OpenFreeMap HTTP/2 ping and tile timeout messages concern basemap resource connectivity.
- Nominatim connection closure concerns reverse geocoding.
- Browser asynchronous message-channel errors may originate from extensions; the supplied excerpt does not identify their source.

These are not evidence that the infrastructure filter fix failed. They should be investigated separately if they persist after the infrastructure layers are restored.

## Acceptance criteria

1. No MapLibre geometry-filter validation errors when restoring cached infrastructure layers or adding newly imported infrastructure features.
2. Point, line and polygon infrastructure layers register successfully.
3. Ports, energy and communications leaf rows display their catalogue icons beside the checkbox.
4. Layer controls are left-aligned, single-column, wide enough for labels, and do not introduce horizontal scrolling at desktop or mobile widths.
5. Icons remain legible at the control panel and map zoom levels.
6. Existing geographic cache and user data remain intact.
7. Edge and Chromium browser acceptance, Python regression, package integrity and extracted launch checks pass.
8. Live Overpass availability is reported separately from fixture-based rendering tests.
9. User acceptance remains pending until the user tests the candidate against their own installation and locations.

## Release authority

Version 0.9.0 is a validation candidate only. The development branch is `context-0.9.0-dev`. Main remains unchanged. No merge, deployment or final release designation has been performed.


## Supplemental amendments — 27 December 2026

### Context logo and application palette
- The original supplied `context-logo-new.webp` remains the source artwork and is not overwritten.
- Added `Source/App/tools/prepare_brand_assets.py` to derive a transparent PNG, remove the source black field, crop unused transparent margins and emit `assets/brand-palette.css`.
- The generated palette derives its black value from the source image's corner background samples and applies that exact value to the app's base background and sidebar.
- The sidebar logo is displayed at 68 × 68 CSS px and the header logo at 76 × 76 CSS px on desktop, with responsive sizes on narrow screens. Tight cropping prevents the artwork from appearing undersized within those image boxes.
- The favicon and visible app logos now use the transparent PNG.

### Map-label persistence
- Map label application no longer relies exclusively on the map's `idle` event, which can be delayed by remote tile requests.
- Label language is reapplied after style loading and after application-managed sources and layers are restored.
- The saved language remains authoritative; English remains the default when no saved preference exists.
- Added browser coverage that changes the label language, changes map style, confirms the selected language expression is restored, and then switches back to English.

### Additional validation
- Python acceptance checks verify the generated PNG is RGBA with transparent pixels, the generated palette exists and the logo sizing rules are present.
- Browser acceptance checks verify both logo images load at the expected dimensions and the CSS brand-black and base background values match.
- The new image-generation step requires Pillow in CI and runs before both browser validation and packaging.
- Results for this supplemental scope remain pending until the new workflow run completes. No claim of final validation is made in this report.
