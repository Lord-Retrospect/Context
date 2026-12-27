# Context 0.8.9 — acceptance register

| ID | Requirement | Verification |
|---|---|---|
| 089-01 | Manual Sync Now includes enabled infrastructure layers | Source assertion and browser/CI test |
| 089-02 | Per-layer infrastructure results expose tile, feature and failure counts | Sync result and live-provider smoke |
| 089-03 | Energy storage retains resource/content metadata | Server selector/property tests |
| 089-04 | Data centre, telecom tower and IXP selectors include alternate OSM tags | Server query tests |
| 089-05 | English/default labels are applied after initial style readiness | Browser test; user acceptance remains required |
| 089-06 | No duplicate drag handles in dashboard widgets | DOM assertion and browser test |
| 089-07 | Workspace expands to available viewport width | CSS and browser viewport test |
| 089-08 | Map controls and window headers are left-aligned | CSS and browser inspection |
| 089-09 | Events dropdown exposes all terrestrial categories | HTML assertion |
| 089-10 | Events category/time filters combine correctly | Browser/data fixture test |
| 089-11 | Conflict location/type/time filters combine correctly | Browser/data fixture test |
| 089-12 | Conflict records remain newest first and location grouping remains available | Regression test |
| 089-13 | Cluster and individual MapLibre pop-ups use black/gold theme | CSS and browser inspection |
| 089-14 | Exact supplied Context logo is present in application and favicon | Required asset check and browser inspection |
| 089-15 | Exact supplied master icon catalogue and replacement marker assets are packaged | Required asset check and visual inspection |
| 089-16 | Existing caches/imports are preserved | No destructive reset; upgrade test |
| 089-17 | Edge and Chromium acceptance pass | GitHub Actions |
| 089-18 | Python and JavaScript checks pass | GitHub Actions |
| 089-19 | Package integrity and extracted launch pass | GitHub Actions |

Visual asset acceptance is not complete until the supplied binary logo and catalogue files are committed and included in the candidate package.
