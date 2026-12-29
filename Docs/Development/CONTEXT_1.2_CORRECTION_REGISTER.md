# Context 1.2 — Correction Register

| ID | Requirement / correction | Current status | Evidence / remaining work |
|---|---|---|---|
| C12-001 | Completing 1.2 must not start or include a large global download | Implemented in source; CI pending | Bulk start endpoint is fail-closed; candidate has no geometry acquisition pipeline. Verify API and UI in CI. |
| C12-002 | Preflight must report source counts and available disk, without false byte estimates | Partial | Taginfo counts, disk, current DB size/count/index are reported. Actual payload/temp/final DB byte estimates remain unknown. Add representative extraction calibration in a later approved step. |
| C12-003 | Persistent global cache and spatial index | Implemented in source; CI pending | SQLite schema, RTree with B-tree fallback, transactional upsert and local bbox reads. No global records are acquired. |
| C12-004 | Map movement/layer toggles must not call external geographic providers | Implemented in source; CI pending | Local-only viewport reads and external loader guard. Browser/network acceptance still required. |
| C12-005 | Preserve existing browser cache and local data | Implemented in source; CI pending | Local records merge by OSM identity; no destructive cache reset. Upgrade acceptance remains pending. |
| C12-006 | Exact Map Controls order and hierarchy | Implemented in source; UI test pending | Data Centres, Conflict Records, Energy Infrastructure, Terrestrial Events, Orbital Objects, Ports; existing orbital/satellite subgroups retained. |
| C12-007 | Expand OSM infrastructure tags and geometry coverage | Implemented in source; live validation pending | Expanded tag selectors and closed-way/relation geometry parser. Need live provider and geographic coverage tests. |
| C12-008 | Keep removed infrastructure out of the product | Pending validation | Confirm no submarine cables, landing points, IXPs, telecom towers/mobile assets or power transmission lines appear. |
| C12-009 | Spaceports as Ports/Space with capability details | Partial | Tag capture and popup fields implemented. Real source coverage and capability semantics need live verification. |
| C12-010 | Spaceport official owner/operator logo with neutral fallback | Implemented in source; live validation pending | Wikidata P154 + Commons licence check; verified owner preferred, operator fallback, neutral grey otherwise. Marker replacement and CORS must be browser-tested. |
| C12-011 | Empire historical map, timeline and source-backed facts | Partial | OHM dated admin-level-2 polygons, terrain overlay, Wikidata facts and date-qualified heraldry. Not yet empire-only; historical coverage incomplete. |
| C12-012 | Do not display undated ruler/capital/government/heraldry as historical fact | Implemented in source; unit tests pending | Wikidata P35/P36/P122/P94 require date qualifiers; missing values remain blank. |
| C12-013 | Exclude non-commercial/unverified feature and image licences | Partial | Empire feature gate and Commons logo filter implemented. Full source/licence audit remains. |
| C12-014 | Aircraft query constraints and budget | Pending validation | Existing flow retained; full provider, budget persistence and UI acceptance required. |
| C12-015 | Cluster outline colour and mixed-category icon grid | Implemented in source; CI/browser pending | Single-category outline uses category colour and icon is centred; mixed categories use a 4-column icon grid and neutral outline; event man-made groups included. `context_120_cluster.mjs` added. |
| C12-016 | Windows installer clean install and upgrade preservation | Pending | Windows Actions workflow must complete; inspect logs and test artefact. |
| C12-017 | Portable browser ZIP with bundled server, START.bat and visible console | Implemented in workflow; pending | Windows workflow packages console-enabled server and tests launch/health/data path/shutdown. |
| C12-018 | Version branding and Context identity | Implemented in source; CI pending | Product/runtime version remains `1.2`; Tauri/Cargo semver metadata is `1.2.0`; main window title is `Context`; installer/shortcut identity remains Context. |
| C12-019 | User acceptance and separate download approval | Pending | User tests build; large download requires separate explicit approval. |
