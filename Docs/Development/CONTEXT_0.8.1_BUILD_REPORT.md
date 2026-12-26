# Context 0.8.1 — Correction build report

Status: implementation committed; automated validation pending. This is a development candidate, not a user-accepted release.

Base: `context-0.8.0-dev` at the accepted 0.8.0 candidate baseline.
Development branch: `context-0.8.1-dev`.
Scope: NASA GIBS imagery reliability, approved icon labels in map controls, and further interaction/render performance.

## User-reported observations

- NASA VIIRS Corrected Reflectance requests still return HTTP 404 for the recent daily dates, now at zoom-one tile paths.
- Satellite imagery appears in some areas but remains black/missing in others.
- Aircraft class controls (commercial, private/general, military, unknown) do not visually identify their corresponding approved icons.
- Event layer controls (earthquakes, natural events, conflict records, global weather) likewise need their approved icons beside their labels.
- Zooming, selecting map features, switching styles and switching projection still feel slower than desired.
- The informational message about deferred infrastructure cache records is not itself an error; infrastructure acquisition remains intentionally disabled.

## Workstream A — NASA GIBS time-domain diagnosis and tile fallback

- Replace guessed rolling seven-day date probes with NASA WMTS DescribeDomains, which reports the actual available temporal periods for the selected layer.
- Select the most recent dates actually advertised by the provider.
- Probe a tile corresponding to the current map centre rather than a fixed tile at the opposite side of the world.
- Retain default-date and Blue Marble fallback paths.
- If an individual VIIRS tile returns HTTP 404, request the matching Blue Marble tile at a supported zoom and return that image to MapLibre instead of leaving a black hole.
- Record per-tile fallback diagnostics (original URL, fallback URL, status and time) in a bounded in-memory diagnostic list.
- Preserve the existing persistent tile cache and NASA attribution. Do not purge any cache.
- Distinguish an unavailable temporal date from a tile-specific spatial gap and from a general provider/network failure.

NASA documentation confirms that WMTS has a time dimension, that current-date coverage may be incomplete, and that DescribeDomains returns available periods. It also documents that out-of-range tile requests return errors.

## Workstream B — approved icon indicators in layer controls

Use the exact existing project asset `Source/App/assets/context-map-icons.png`; do not redraw or approximate the icons.

- Add the commercial, private, military and unknown aircraft icons to the corresponding class filters.
- Add satellite and space-station icons to their orbital subtype controls.
- Add earthquake, natural-event, conflict and weather icons to the matching event layer labels.
- Preserve all existing checkboxes, filters, opacity controls, layer identities and approved map artwork.
- Use the atlas's existing 5-column, 32px-cell sprite layout scaled for the compact controls.

## Workstream C — map interaction and render responsiveness

- Coalesce repeated map render requests into one animation-frame render.
- Resolve approved icons once per distinct icon kind per render rather than scheduling a promise for every individual feature.
- Avoid serialising pinned-object snapshots to local storage on every map render when the snapshots have not changed.
- Make Flat / Globe projection pitch changes immediate rather than adding an avoidable 350ms pitch animation.
- Preserve the camera, filters, pin state, cluster grouping, source data and map preferences.
- Retain style-transition and long-task performance diagnostics.

These changes reduce redundant client-side work; actual responsiveness still depends on feature volume, browser, hardware, network and provider response times. No fixed latency is guaranteed.

## Preservation requirements

Preserve all 0.8.0 behaviour, including aircraft/orbital pinning, the corrected Map Configuration panel, removal of manual layer-colour pickers, existing approved icons and category-specific clusters, multi-area aircraft acquisition, satellite/space tracking, existing styles/projections, terrain, GEBCO, cache records, SQLite, IndexedDB, local-first operation and all other pages.

Do not activate deferred infrastructure acquisition, clear existing caches, run a full-world sync, merge into `main`, or create the later `1.0` MVP branch.

## Validation plan

- Python regression tests for 0.8.0 and 0.8.1.
- JavaScript syntax and static source checks.
- Microsoft Edge and Chromium browser checks.
- NASA DescribeDomains and representative WMTS tile probes where network access permits.
- Verify fallback behaviour and icon layout in a real browser.
- Report provider checks separately from application tests; a provider outage must not be misreported as an application pass.

The 0.8.1 candidate remains subject to user testing. The full application acceptance register remains scheduled for the later 1.0 MVP decision.

## Live NASA GIBS diagnosis — 26 December 2026

The live DescribeDomains smoke test returned HTTP 200 and advertised seven daily VIIRS dates within the queried 60-day interval. The latest advertised date was **2026-11-02**. The requested dates 2026-12-19 through 2026-12-25 were therefore outside the provider's advertised time domain at the time of testing. Their HTTP 404 responses do not demonstrate a geographical coverage gap or an application tile-coordinate defect.

A representative VIIRS tile for the latest advertised date returned HTTP 200, image/jpeg, 13,033 bytes at zoom one for the test viewport. NASA's default product endpoint also returned HTTP 200. The test establishes that the service currently advertises older imagery; it does not establish why newer dates are absent or when the provider will publish them.

The app now queries the advertised temporal domain instead of requesting guessed recent calendar dates. If an individual tile still returns 404, the custom tile protocol attempts a same-area Blue Marble fallback. Blue Marble is a static background and must not be described as current satellite observation.
