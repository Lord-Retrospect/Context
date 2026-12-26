# Context 0.8.1 — Focused acceptance register

Status: pending automated and user verification. Passing static checks does not constitute user acceptance.

| ID | Requirement | Verification |
|---|---|---|
| 081-01 | NASA WMTS DescribeDomains is used to select advertised dates | Source + live provider test |
| 081-02 | Selected NASA date is probed at current map centre | Network inspection |
| 081-03 | No guessed fixed-tile rolling-date loop remains | Source inspection |
| 081-04 | VIIRS tile 404 triggers same-area Blue Marble fallback | Network + browser test |
| 081-05 | Fallback diagnostics record source and fallback URLs | Browser console inspection |
| 081-06 | Satellite imagery has no unexplained black holes where fallback tiles are available | Visual map test |
| 081-07 | Commercial aircraft class shows approved commercial icon | Visual test |
| 081-08 | Private/general aircraft class shows approved private icon | Visual test |
| 081-09 | Military aircraft class shows approved military icon | Visual test |
| 081-10 | Unknown aircraft class shows approved unknown icon | Visual test |
| 081-11 | Satellite and space-station controls show approved icons | Visual test |
| 081-12 | Earthquake, natural-event, conflict and weather layer labels show approved icons | Visual test |
| 081-13 | Existing checkboxes, filters and opacity controls remain functional | Browser interaction |
| 081-14 | Map render requests coalesce per animation frame | Instrumented browser test |
| 081-15 | Icon work is deduplicated by icon kind | Source + performance test |
| 081-16 | Pinned snapshots are not repeatedly serialised when unchanged | Source + storage test |
| 081-17 | Projection changes do not run the previous 350ms pitch animation | Timed browser test |
| 081-18 | Existing 0.8.0 pinning, clusters, styles and caches remain intact | Regression tests |
| 081-19 | Edge and Chromium checks pass | CI |
| 081-20 | No deferred infrastructure acquisition is activated | State + network inspection |

## User-reported issues to recheck

- Satellite imagery still contains black/missing regions.
- Style changes, zoom changes and feature selection still have perceptible delays.
- The approved icons are absent from expanded map layer controls.

## Release gate

Deliver the 0.8.1 validation candidate for user testing. Keep the full 0.8.0 application acceptance register for the planned application-wide audit. Do not merge into main or create 1.0 until the user has completed the full audit and explicitly accepted MVP readiness.

| 081-21 | NASA temporal-domain check: on 26 Dec 2026, seven dates were advertised in the 60-day range, latest 2026-11-02; recent 19–25 Dec dates were not advertised | Live provider report |
