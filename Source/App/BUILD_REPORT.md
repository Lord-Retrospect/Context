# Context 0.5 — build report

## Baseline
- Built from the previously tested Context 0.4.5 archive.
- Historical release archives remain unchanged.
- Geographic IndexedDB store and raster-tile cache implementation are retained; no cache reset is included.
- This is a test build. Browser/Edge runtime behaviour and live provider responses still require acceptance testing.

## Implemented in this build
- Consolidated Country Profiles into Statistics; removed the separate page and corrected navigation order.
- Unified country/World selection for all indicator cards and historical chart.
- Added country search and country metadata to Statistics.
- Added chart year/value hover details and labelled axes with units.
- Added total energy use and retained energy use per capita indicators; exposed both in the chart selector.
- Changed World Bank indicator retrieval to request WDI source 2 first, with the default source as fallback.
- Declared the map movement timer in shared scope to address the observed `infraMoveTimer` ReferenceError.
- Renamed map layer groups to Energy and Internet & Telecoms Infrastructure.
- Enabled native independent vertical resizing for the four report panels.
- Normalised the Frankfurter currency-list response envelope and updated the client parser.
- Suspends and resumes the Coinbase, Kraken and Bitfinex ticker streams on browser page hide/show.
- Preserved the existing map layout, persistent cache code, map overlays, data sources and other pages.

## Automated validation
- GitHub Actions workflow performs JavaScript syntax validation, Python syntax validation, HTML parsing and structural regression assertions.
- Archive packaging and SHA-256 generation are automated.
- The latest completed GitHub Actions run passed JavaScript syntax validation, Python syntax validation, HTML parsing and all structural assertions. It also generated the release ZIP and a separate SHA-256 manifest in `Source/Releases`. This verifies static checks and packaging only; it does not verify live-provider or browser interaction behaviour.

## Scope items not fully implemented in this test build
- Geographic synchronisation retains the 0.4.5 selective-cache implementation. The requested broader provider-health/cooldown, bounded retry/backoff, detailed per-tile diagnostics and measured optimisation work is not complete. No faster end-to-end sync time is claimed.
- The four report panels now support native vertical resizing; they remain inside the movable Event Reports dashboard widget. Independent drag/reordering of each report panel is not implemented.
- The existing infrastructure request concurrency and provider behaviour have not been comprehensively reworked. Do not assume the 0.5 build resolves public Overpass throttling or timeouts.
- Live World Bank, Frankfurter, commodity and exchange-stream provider responses have not been exercised in the user's Edge environment.

## Known limitations / acceptance tests still required
- Confirm actual World Bank observations for World, Uganda and other selected countries, especially CO₂ emissions, total energy use and energy use per capita. A valid no-observation result must remain distinct from a provider error.
- Confirm map pan, zoom, resize and dashboard widget movement no longer trigger `infraMoveTimer` errors.
- Confirm each report window can be resized in the target browser.
- Confirm saved dashboard layout and existing IndexedDB cache survive the upgrade on the same browser profile and `http://127.0.0.1:8787` origin.
- Measure geographic synchronisation on the user's existing cache. Minutes are a target, not a verified result.
- Confirm Frankfurter currency list loads and currency conversion works.
- Confirm exchange streams suspend/resume correctly after tab navigation and browser back-forward cache restoration.
- Re-run the established Domain Query checks and smoke-test Commodities, Currency, News and Data.
- Verify live data-source availability, provider quotas, attribution and caching conditions on the target machine.

## Release status
**Static validation and packaging passed. Local acceptance testing remains outstanding.**
