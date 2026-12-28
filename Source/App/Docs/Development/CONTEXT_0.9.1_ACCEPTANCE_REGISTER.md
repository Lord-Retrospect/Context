# Context 0.9.1 — acceptance register

| ID | Requirement | Implementation | Local validation status |
|---|---|---|---|
| SRC-01 | Correct selectors for ports, pipelines, storage, submarine cables and IXPs | Implemented | Focused source assertions passed; live regional query blocked by DNS resolution failure |
| SRC-02 | Remove Marine Energy from active catalogue and preserve prior data | Implemented; saved state disabled | Source inspection passed; no deletion operation added |
| PIPE-01 | Gas pipeline status colours | Implemented | Source assertions passed; MapLibre browser rendering blocked; not passed |
| CABLE-01 | Gold submarine cables and route metadata | Implemented | Source assertions passed; live route response pending |
| CLUSTER-01 | Cluster points and expand on click | Implemented | Source assertions passed; browser acceptance blocked by environment policy; not passed |
| INFO-01 | Selectable point, line and polygon assets | Implemented | Click handler inspected; browser click tests pending |
| INFO-02 | Show available metadata only | Implemented | Popup and source-property assertions passed |
| STORAGE-01 | Exclude unclassified storage tanks | Implemented | Selector assertions passed |
| SYNC-01 | Reduce Overpass concurrency and retain cache fallback | Implemented | Single-worker setting inspected; provider recovery not tested because DNS unavailable |
| ICON-01 | Increase icon size by at least 1.3x | Implemented | Zoom-stop expression inspected; browser computed size pending |
| REG-01 | Preserve existing behaviour and user data | No destructive migration/reset added | 16 local Python regression tests passed; extracted package import/launch checks passed |

## Validation caveat
GitHub Actions attempts repeatedly failed before runner allocation (`runner_id=0`, no steps). This local candidate is built outside Actions from the 0.9.0 release package plus the reviewed 0.9.1 source changes. It is not a byte-for-byte export of the GitHub branch. Browser acceptance and live provider checks remain pending or blocked where stated.
