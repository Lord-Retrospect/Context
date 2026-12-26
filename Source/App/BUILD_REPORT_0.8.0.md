# Context 0.8.0 — Build report

Status: implementation started; user has authorised implementation. Release acceptance remains pending.

Base: `context-0.7.2-dev` at `e5bd5570fca9b6c6871b7132d8be9b7de5461273`.
Development branch: `context-0.8.0-dev`.
Scope: aircraft/orbital pinning, map-controls sizing and simplification, map responsiveness, NASA GIBS tile handling, and full application acceptance preparation.

## 1. Confirmed user observations entering 0.8.0

- Category-specific clusters, their selection details, and individual event markers are provisionally accepted by the user.
- Aircraft are now visible at multiple zoom levels; the previous 250-nautical-mile limitation was removed in the preceding release and should not be reintroduced.
- Satellite imagery now loads, but the browser console reports HTTP 404 requests for NASA GIBS VIIRS tiles at dates 2026-12-19 through 2026-12-25 using matrix zoom 0.
- The user cannot access pin/unpin controls when selecting aircraft and orbital objects.
- The Map Configuration window is wider than its actual controls, leaving unused space.
- Layer-specific manual colour selection is no longer required because approved icon artwork and fixed visual identities are used.
- Changing basemap styles and orientation is unacceptably slow and sometimes causes visible freezing.

## 2. Workstream A — aircraft and orbital-object pinning

- Make PIN / UNPIN actions visible in the selected-object detail panel for individual aircraft and orbital objects.
- Use clear action labels that distinguish aircraft, satellites and space stations.
- Keep pinning separate from active tracking.
- Keep pinned-object data persistent using the existing local storage keys.
- Ensure the selected-object detail panel is not overwritten by asynchronous reverse-geocoding of the map centre.
- Update the pinned count and pinned-only controls immediately after pin/unpin/clear actions.
- Preserve stale pinned snapshots if an object temporarily disappears from the live provider feed.
- Preserve Show Only Pinned, Clear Unpinned and Clear All Pins.

## 3. Workstream B — Map Configuration layout

- Remove the obsolete 230px maximum-width cap on the map-control body.
- Make the controls body fill the actual allocated Map Configuration panel width.
- Preserve the map's larger workspace allocation and right-hand placement.
- Avoid empty space between the panel border and the controls it contains.
- Preserve responsive stacking on narrower viewports.

## 4. Workstream C — remove manual layer-colour controls

- Remove per-layer colour inputs.
- Remove aircraft class colour inputs.
- Remove satellite / space-station colour inputs.
- Retain the approved fixed palette, icon artwork, layer identity and cluster styling.
- Migrate old user-customised colour values to the approved palette once, using a versioned local preference key.
- Retain opacity sliders and visibility controls; these are separate functions and remain useful.
- Retain internal colour values required by rendering. Only user-facing colour customisation is removed.

## 5. Workstream D — map responsiveness

- Avoid repeated custom-source, custom-layer, cluster and marker restoration after a style load.
- Use the single MapLibre style-load restoration path.
- Avoid redundant map renders and duplicate language application.
- Preserve the camera position, zoom, bearing and pitch across style changes.
- Keep cached style definitions, tiles and assets; respect cache-control, expiry, attribution and provider rules.
- Keep event, aircraft and orbital datasets in memory across basemap changes where valid.
- Avoid reacquiring unchanged live data solely because the basemap or projection changed.
- Instrument style and projection transition durations, including failures and long tasks.
- Measure style-load completion separately from later network tile-idle time; do not misrepresent one as the other.
- Test both cold and warm style changes, and repeated Flat / Globe Projection switching.

Performance targets remain goals, not guaranteed results: warm style changes under 3 seconds; uncached style changes under 8 seconds; restoration of existing intelligence overlays within 2 seconds after basemap readiness. Hardware, network and provider response times affect actual results.

## 6. Workstream E — NASA GIBS 404 diagnostics

The supplied errors request Web Mercator zoom level 0 tiles. NASA GIBS documentation and examples identify a known issue with blank Web Mercator imagery at zoom 0; requests outside tile-matrix bounds can also return errors.

- Probe VIIRS and Blue Marble at a valid zoom-1 tile rather than zoom 0.
- Set the NASA raster source minimum zoom to 1.
- Clamp imagery prefetch to zoom 1 or higher.
- Retain recent-date fallback and Blue Marble fallback.
- Avoid generating known-invalid zoom-0 requests.
- Preserve NASA GIBS attribution and the existing persistent tile cache.
- Do not treat a missing date as a general provider outage; record the actual date and tile failure.

References:
- https://nasa-gibs.github.io/gibs-api-docs/access-basics/
- https://github.com/nasa-gibs/gibs-web-examples

## 7. Preservation requirements

Preserve the approved layer icon artwork; category-specific clusters; transparent cluster interiors; cluster counts; zoom-dependent icon sizing; aircraft multi-area acquisition; aircraft classification filters; satellite and station tracking; all existing event layers; map styles and projections; terrain shading; GEBCO; satellite imagery; existing geographic/raster cache records; SQLite data; IndexedDB data; local-first operation; and all other working pages and functions.

Do not merge this development branch into `main` or create the later MVP `1.0` branch before user acceptance.

## 8. Full application acceptance

The detailed acceptance register is maintained in `Docs/Development/CONTEXT_0.8.0_ACCEPTANCE_REGISTER.md`. It is intentionally retained for the later user-requested full application audit. A feature is not accepted merely because a build or static test passes.

The planned audit covers Dashboard, Situation Map, Statistics, Data, all remaining pages, navigation, forms, search, persistence, browser compatibility, live sources, cache behaviour, and regression checks.

## 9. Release gate

Deliver 0.8.0 as a separate development candidate. The user will test it and identify any immediate amendments. Once immediate amendments are closed, retrieve the acceptance register and conduct the full application audit. Only after all checklist items are verified and user-approved should a separate `1.0` MVP branch be considered.
