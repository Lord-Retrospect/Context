# Context 0.7.1 — acceptance register

Status: implementation complete; Edge and Chromium acceptance, Python regression, orbital and provider checks passed; user acceptance pending.

| ID | Requirement | Validation |
|---|---|---|
| 071-01 | Individual map objects use approved icon artwork without circles. | Browser rendered-image and DOM/source checks |
| 071-02 | Cluster circles contain approved category icon and exact count. | Multi-category fixture and rendered-feature assertions |
| 071-03 | Mixed clusters do not misrepresent one category; count and circle both clickable. | Mixed fixture and popup interaction |
| 071-04 | Conflict marker uses approved crossed-swords artwork. | Asset/render check |
| 071-05 | Aircraft query area derives from viewport; no manual radius/load controls. | UI and request-bound tests |
| 071-06 | Aircraft refreshes on layer activation, meaningful map movement and periodic cadence. | Browser/API fixture |
| 071-07 | Last successful aircraft positions survive transient API/provider errors. | Failure-injection fixture |
| 071-08 | Local API, provider failure, empty coverage and rendering failure are distinguishable; the Data page reports plotted versus returned aircraft counts. | Diagnostics fixture |
| 071-09 | Aircraft results/status and orbital catalogue/status appear on Data page. | UI assertions |
| 071-10 | Aircraft class visibility remains in map layer controls. | UI assertions |
| 071-11 | Basemap list/order includes Satellite Imagery; satellite is a basemap, not overlay. | UI and map-source assertions |
| 071-12 | Overlay list is None, Terrain Shading, GEBCO only. | UI assertions |
| 071-13 | Satellite imagery retains attribution, date selection and valid cache behaviour. | Provider/cache fixture |
| 071-14 | 3D Buildings removed from UI; Default and Globe retained. | UI and camera tests |
| 071-15 | Style transitions preserve independent layers and reuse eligible cache. | Browser transition and IndexedDB tests |
| 071-16 | Missing changeMapLanguage handler is implemented and language selector works. | Browser interaction test |
| 071-17 | Road-shield expressions corrected only where semantics are established. | Open: live style-expression review; no speculative rewrite made |
| 071-18 | Map controls width reduced and expanded dashboard windows arranged horizontally. | Responsive browser layout |
| 071-19 | Station navigation scrolls map into view before/while flying to target. | Browser navigation test |
| 071-20 | Existing geographic/raster caches and local user data are preserved. | Cache-preservation regression test and source checks; local upgrade verification remains with user |
| 071-21 | Other pages and existing functionality regressions pass. | Full Python and browser suites |
| 071-22 | Candidate ZIP, required files and SHA-256 verified. | CI package gate |

## User verification still required
- Live basemap rendering and style switching in the user's Edge installation.
- NASA GIBS imagery, terrain shading and GEBCO on the user's network.
- Aircraft refresh in areas with ADS-B receiver coverage while the local server is running.
- Station and satellite catalogue availability from the user's network.
- Cache/data continuity after installing over the existing local installation.

No candidate is a final release until the user tests and accepts it.
