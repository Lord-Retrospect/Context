# Context 0.7.2 — Acceptance register

Status: implementation complete; automated acceptance passed; awaiting user testing and release approval.

| ID | Requirement | Verification |
|---|---|---|
| 072-01 | Map occupies 9/12 desktop columns | Browser geometry |
| 072-02 | Controls occupy rightmost 3/12 columns | Browser geometry |
| 072-03 | No artificial gap between map and controls | Bounding-box comparison |
| 072-04 | Widgets stretch and auto-place densely | CSS/source and browser checks |
| 072-05 | Reset restores map-first arrangement | Browser reset test |
| 072-06 | Orientation labels exactly Flat and Globe Projection | DOM assertion |
| 072-07 | Cluster interiors transparent | MapLibre paint-property assertion |
| 072-08 | Cluster outline uses category colour | MapLibre paint-property assertion |
| 072-09 | Approved category icon and count visible | Rendered-feature acceptance |
| 072-10 | Event categories use independent sources | Category mapping and source checks |
| 072-11 | Aircraft classifications use independent sources | Category mapping and source checks |
| 072-12 | Satellites and stations remain separate | Category mapping and source checks |
| 072-13 | Individual icons scale with zoom | Style-expression regression |
| 072-14 | Aircraft viewport sampling is 3x3 / 2x2 / 1 by zoom | Unit and browser tests |
| 072-15 | Each ADS-B query is at most 250 NM | Unit and browser tests |
| 072-16 | Fresh aircraft results deduplicate and merge | Regression tests |
| 072-17 | Successful aircraft positions survive zoom changes/provider failures | Browser test |
| 072-18 | NASA GIBS VIIRS WMTS tiles load as JPEG, with default-date/Blue Marble fallback | Provider and browser tests |
| 072-19 | NASA imagery cache is reused | IndexedDB cache test; viewport centre tile prefetch |
| 072-20 | Existing map, overlay and orbital behaviour regresses cleanly | Browser suite |
| 072-21 | Local data and caches remain untouched | Source regression and package inspection |
| 072-22 | ZIP and SHA-256 validate | Passed — GitHub Actions packaging |

## Automated result
- Microsoft Edge and Chromium browser acceptance: passed.
- Python regression suite: 75 passed.
- Satellite.js OMM/SGP4: passed.
- Live map-provider checks: 14 passed, 0 failed on the final validation run. The earlier transient GEBCO WMS connection refusal did not reproduce.
- NASA GIBS WMTS default-date VIIRS tile: valid JPEG response confirmed; Blue Marble fallback retained.
- ZIP integrity and required-file checks: passed.
- SHA-256: `2bf176a30cd108361d483d7a4a2710c89caaec7ae84f0c246016043112c7801f`.

User acceptance remains pending.

## Known boundaries
- ADS-B receiver coverage is not complete worldwide coverage.
- Natural-event subtype separation depends on provider metadata.
- NASA imagery resolution is limited by the selected WMTS product.
- Live provider availability depends on the user's network and upstream service status.
