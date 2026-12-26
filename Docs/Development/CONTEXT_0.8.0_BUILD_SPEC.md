# Context 0.8.0 — Approved build specification

## Release purpose
Complete the final Situation Map corrections before the full application-wide minimum viable product audit. The development branch is `context-0.8.0-dev`, based on Context 0.7.2. This is not the MVP release branch; the later MVP branch is `1.0`.

## Approved scope

### 1. Pin aircraft and orbital objects
- Expose pin/unpin actions in the selected-object detail panel for aircraft, satellites and space stations.
- Use explicit asset-type labels.
- Keep pinning independent from active tracking.
- Persist pinned identities and snapshots using the existing local storage.
- Do not let asynchronous reverse-geocoding overwrite the selected-object controls.
- Refresh pinned counts and pinned-only controls after changes.
- Preserve existing Show Only Pinned, Clear Unpinned and Clear All Pins behaviour.

### 2. Correct Map Configuration sizing
- Remove the obsolete 230px maximum-width restriction on the map controls body.
- Make the controls fill the allocated right-hand panel.
- Preserve the map-first 9/12 and controls 3/12 default desktop layout.
- Preserve responsive behaviour and widget resizing.

### 3. Remove manual layer-colour controls
- Remove manual colour pickers for event layers.
- Remove aircraft-class colour pickers.
- Remove satellite and space-station colour pickers.
- Keep the approved fixed colour palette and supplied icon artwork.
- Migrate old manual colour overrides to the approved palette once.
- Retain layer visibility and opacity controls.

### 4. Improve style and orientation responsiveness
- Avoid redundant MapLibre source/layer/cluster/marker restoration after a basemap style change.
- Use one style-load restoration path.
- Avoid duplicate map rendering and language application.
- Preserve camera position, zoom, bearing and pitch.
- Reuse valid cached styles, tiles and assets; obey provider cache rules, expiry and attribution.
- Preserve live intelligence datasets in memory across style changes when still valid.
- Avoid unnecessary reacquisition of event, aircraft or orbital data when only basemap or projection changes.
- Instrument style and projection transition timings.
- Distinguish style-load readiness from subsequent tile-idle completion.

Targets are performance goals, not guarantees: warm style switch under 3 seconds; uncached switch under 8 seconds; restoration of already-loaded overlays within 2 seconds after basemap readiness. Actual results depend on network, hardware and provider availability.

### 5. Correct NASA GIBS zoom-zero requests
- Probe VIIRS and Blue Marble with a valid zoom-one tile.
- Set the NASA imagery source minimum zoom to one.
- Clamp imagery prefetch to zoom one or higher.
- Retain recent-date fallback and Blue Marble fallback.
- Preserve attribution and existing persistent cache.
- Do not interpret an unavailable date as a general provider outage.

## Preservation constraints
Do not remove or replace approved icon assets. Preserve category-specific transparent clusters, counts, zoom-dependent icon sizing, aircraft multi-area acquisition and classification filters, event layers, satellites, space stations, existing map styles and projections, satellite imagery, terrain shading, GEBCO, geographic/raster caches, SQLite data, IndexedDB records, local preferences, local-first operation, and all working pages.

Do not clear caches, run a full-world sync, enable deferred infrastructure acquisition, merge into `main`, or create the `1.0` MVP branch before explicit user acceptance.

## Acceptance and release gates
1. Automated static, Python regression, Edge and Chromium checks must pass.
2. Live public-provider checks are best-effort and must be reported with their limitations.
3. Deliver a separate 0.8.0 validation candidate and checksums.
4. The user tests the candidate and identifies immediate amendments.
5. After immediate amendments are closed, use `CONTEXT_0.8.0_ACCEPTANCE_REGISTER.md` for the complete page-by-page audit.
6. Only after all checklist items are verified and the user explicitly approves MVP readiness should a separate `1.0` branch be created.
