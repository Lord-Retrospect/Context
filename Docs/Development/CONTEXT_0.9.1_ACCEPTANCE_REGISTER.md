# Context 0.9.1 — acceptance register

| ID | Requirement | Implementation status | Validation status |
|---|---|---|---|
| SRC-01 | Correct source selectors for ports, pipelines, storage, submarine cables and IXPs | Implemented; selectors inspected | Static source assertions passed; live regional retrieval not run |
| SRC-02 | Marine Energy removed; historic cache/import data preserved | Implemented; active catalogue entry removed and saved state disabled | Source inspection passed; no cache/import deletion operation was introduced |
| PIPE-01 | Gas pipelines use green/orange/neutral status styling | Implemented | Colour/status source assertions passed; MapLibre browser rendering not yet tested |
| CABLE-01 | Submarine cables render gold and expose route metadata | Implemented using OSM underwater selectors | Selector/style/popup source assertions passed; no live cable route response verified |
| CLUSTER-01 | Infrastructure points cluster and expand | Implemented | Cluster source configuration inspected; browser interaction not yet tested |
| INFO-01 | Every infrastructure point, line and polygon is selectable | Implemented through common infrastructure click handler | Handler/source inspection passed; point/line/polygon browser clicks not yet tested |
| INFO-02 | Popups display all available metadata without invented values | Implemented; imported provenance is copied to feature properties | Popup field/source inspection passed; real provider records not yet verified |
| STORAGE-01 | Generic unclassified tanks are excluded | Implemented; resource-identifying selector required | Selector source assertion passed; live retrieval not run |
| SYNC-01 | Single-worker queue and cache fallback limit provider pressure | Implemented; one browser worker and existing cooldown/cache controls retained | Source inspection passed; provider load/429 recovery not live-tested |
| ICON-01 | Infrastructure icons are at least 1.3x larger at every zoom stop | Implemented in zoom-stop expression | Source assertion passed; computed browser dimensions not yet tested |
| REG-01 | Existing app behaviour and user data remain intact | Preservation safeguards retained; no data-reset or destructive migration added | Full regression suite and extracted-package smoke tests blocked by GitHub Actions runner startup failure |

## Validation gate
The current 0.9.1 workflow has not executed any test steps. Failed jobs terminate before runner assignment (runner_id=0, empty step list); the package job is skipped. The exact GitHub-side startup cause is not exposed through the available connector. Do not mark any browser, live-provider, full regression, package-integrity, extracted-launch or user-acceptance requirement as passed until the corresponding evidence is available.
