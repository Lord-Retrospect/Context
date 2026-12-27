# Context 0.9.1 — acceptance register

| ID | Requirement | Evidence planned |
|---|---|---|
| SRC-01 | Correct source selectors for ports, pipelines, storage, submarine cables and IXPs | Server query tests and live regional retrieval |
| SRC-02 | Marine Energy removed; historic cache/import data preserved | Catalogue and data-preservation tests |
| PIPE-01 | Gas pipelines use green/orange/neutral status styling | MapLibre expression and browser fixture tests |
| CABLE-01 | Submarine cables render gold and expose route metadata | Browser line-layer and popup tests |
| CLUSTER-01 | Infrastructure points cluster and expand | Browser zoom/cluster tests |
| INFO-01 | Every infrastructure point, line and polygon is selectable | Browser click tests for each geometry |
| INFO-02 | Popups display all available metadata without invented values | Source fixture tests |
| STORAGE-01 | Generic unclassified tanks are excluded | Overpass selector tests |
| SYNC-01 | Single-worker queue and cache fallback limit provider pressure | Sync regression tests and live provider diagnostics |
| ICON-01 | Infrastructure icons are at least 1.3x larger at every zoom stop | Source and browser computed-style tests |
| REG-01 | Existing app behaviour and user data remain intact | Full regression suite and package smoke tests |
