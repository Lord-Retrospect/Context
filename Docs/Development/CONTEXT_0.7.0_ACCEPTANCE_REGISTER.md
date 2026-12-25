# Context 0.7.0 — acceptance register

Status: approved development candidate; automated validation pending; user acceptance pending.

| ID | Requirement | Validation |
|---|---|---|
| 070-01 | Basemap styles are a single-choice control, separate from orientation and overlays. | Edge/Chromium UI test |
| 070-02 | Orientation is a single-choice control: Default, 3D Buildings, Globe Projection. | Camera/projection transition tests |
| 070-03 | Overlays are mutually exclusive: None, Satellite, Terrain Shading, GEBCO. | Four-state source/layer test |
| 070-04 | Terrain shading is hillshade only and does not enable terrain geometry or change orientation. | MapLibre state assertion |
| 070-05 | Event cluster circle and label are clickable; summary includes selectable event records. | Multi-event fixture and popup interaction |
| 070-06 | Individual event markers render after the cluster zoom threshold. | Close-zoom rendered-feature assertion |
| 070-07 | Aircraft query refreshes after a meaningful map-area change and retains last good positions on errors. | Fixture refresh/error tests and live smoke check |
| 070-08 | Satellite.js 7.2.0 is bundled locally; no runtime CDN dependency. | Browser request audit and OMM/SGP4 test |
| 070-09 | Map style transitions preserve orientation/overlay state and reuse valid cache. | Style-transition and IndexedDB tests |
| 070-10 | Console font 404s from custom cluster labels are removed. | Browser console/resource audit |
| 070-11 | Local API `ERR_CONNECTION_REFUSED` is distinguished from remote provider failure. | API error diagnostics and documented server requirement |
| 070-12 | Core event, aircraft and space layers remain independent of style/orientation/overlay choices. | Fixture feed/source assertions |
| 070-13 | Existing IndexedDB cache, SQLite data, origin and Edge profile are preserved. | Source checks and user-machine installation procedure |
| 070-14 | No infrastructure acquisition or full-world sync is introduced. | Python/source regression and request audit |
| 070-15 | Candidate ZIP integrity, required files and SHA-256 are verified. | CI package gate |

## User verification still required

- Confirm map styles and map orientation on the user's Edge installation.
- Confirm live NASA imagery, terrain hillshade and GEBCO overlay visibility individually.
- Confirm 3D building extrusion where compatible building data exists and Globe Projection.
- Confirm aircraft positions update while the local server remains running and the selected map area has receiver coverage.
- Confirm live CelesTrak station/visual catalogue loading from the user's network.

No candidate is a final release until the user tests and accepts it.
