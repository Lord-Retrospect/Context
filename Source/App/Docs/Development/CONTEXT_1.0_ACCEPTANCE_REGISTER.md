# Context 1.0 — acceptance register

| ID | Requirement | Implementation | Validation |
|---|---|---|---|
| VER-01 | Exact 1.0 identity across app, launcher, health endpoint and archive | Implemented | Server health smoke test and static checks |
| LAY-01 | Active map contains Conflict Records, Terrestrial Events and Aerospace | Implemented | Source/UI assertions |
| INFRA-01 | Remove active infrastructure acquisition, controls, imports and diagnostics | Implemented; retained cache/import files | 18 Python tests; API GET/POST returned 410 |
| ICON-01 | Maintain a 56-entry atlas with stable cell mapping | Implemented with replacement artwork; 600 × 1440 px, 120 × 120 px cells | Atlas dimensions and 56/56 non-empty cell checks |
| ICON-02 | Category-specific terrestrial markers; no generic fallback | Implemented | Python and Node assertions |
| ICON-03 | Severe Storms canonical ID | Implemented | Source assertions |
| ICON-04 | Hot and cold temperature markers/clusters are disjoint | Implemented | Node classification tests and separate source assertions |
| ICON-05 | Unknown orbital objects and spacecraft map to satellite-unknown | Implemented | Source assertions |
| ICON-06 | Crop transparent margins and register icons at a legible base size | Implemented at 48 × 48 px; high-resolution source cells are smoothly downsampled; pixelRatio 1 | Source checks; runtime screenshot pending |
| CLUSTER-01 | Category icon, outline circle and count remain one cluster marker | Implemented | Style/source assertions; browser rendering pending |
| ZOOM-01 | Match or exceed 0.8.5 icon legibility reference | Corrected 48 CSS-pixel registration, enlarged cluster rings and count labels | Visual comparison pending |
| REG-01 | Preserve accepted 0.9.1 functionality and user data | No destructive migration/reset introduced | Regression tests; user acceptance pending |

## Outstanding acceptance
- Browser screenshot comparison at zoom 1–3, 4–8, 9–12 and 13–16 against the 0.8.5 reference.
- Live-provider checks where network access permits.
- User's local upgrade and acceptance testing.

### Icon legibility correction
- 48 × 48 registered atlas output now uses pixel ratio 1, so MapLibre displays it at 48 CSS pixels instead of 24.
- Terrestrial SVGs, orbital icons and fallbacks use a matching 48 × 48 CSS-pixel base.
- Cluster circle radii are now 32 / 36 / 40 / 44 px by point count.
- Cluster count text is now 11–15 px.
- The 0.8.5 reference is still the target; browser comparison remains outstanding.


## Additional console corrections

| ID | Requirement | Implementation | Validation |
|---|---|---|---|
| SAT-01 | Specialist-group failure must not abort other orbital catalogues or discard prior records | Structured per-group unavailable status; independent merge; retained in-memory and persistent cached records | Python API/cooldown tests; Node client regression checks |
| SAT-02 | Avoid repeated requests to an unavailable CelesTrak group | Five-minute per-group in-process cooldown; successful fetch clears cooldown | Python cooldown test |
| MAP-STYLE-01 | Prevent null numeric filter values from invalidating interstate shield layer | Correct only malformed `highway-shield-us-interstate` filter; version style cache | Node filter regression test; browser rendering pending |
| ICON-07 | Replace broken icons with a unified category iconography across map, legend and controls | Implemented with 56 distinct category pictograms; user visual acceptance pending | Atlas cell check, source assertions and build tests; browser screenshot pending |

### Unified icon replacement — 28 December 2026
- Replaced the defective raster artwork and updated the authoritative cell dimensions/order.
- Corrected the 30-pixel layer-control sprite offsets and 18-pixel legend sprite offsets.
- Added matching icons to group controls and individual aerospace/terrestrial subcategory toggles.
- Browser-rendered visual comparison and user acceptance remain outstanding.
