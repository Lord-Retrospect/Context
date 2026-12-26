# Context 0.7.1 — approved corrective build specification

Status: implementation complete on `context-0.7.1-dev`; automated validation passed. Road-shield style inspection remains open. The 0.7.0 branch and `main` are preserved.

## Scope source
This specification implements the user's attached 0.7.1 evaluation and the approved icon reference. It is a corrective release, not a redesign.

## 1. Approved map icon treatment
- Use the supplied Map Layers Icon Legend artwork as the visual source of truth; use the existing Aircraft Classification Icon Guide for aircraft subtype artwork where applicable.
- Individual event, aircraft, satellite and station markers are unframed icons only.
- Cluster markers use the relevant approved icon inside a circular cluster marker and display the exact number of records represented.
- Homogeneous clusters use their category icon. Mixed clusters use an explicit mixed-category treatment and must not imply a single category.
- Both the cluster circle and numeric count are clickable and retain existing popup, category breakdown and record-selection behaviour.
- Conflict uses the approved crossed-swords design, not the old crossed-blade approximation.
- Military subtypes are assigned only when metadata supports them; otherwise use the general military icon.
- Individual marker legibility is increased without introducing circles around individual objects.

## 2. Aircraft tracking
- Remove the manual radius selector and manual map-centre load button from the map controls.
- Derive a bounded ADS-B query area internally from the current map viewport; provider limits remain respected.
- Automatically load when the aircraft layer is enabled and refresh on meaningful viewport changes and the existing periodic schedule.
- Preserve last successful aircraft positions on transient local API/provider errors.
- Report local API availability, provider status, returned count, last successful update, coverage/query status and errors distinctly.
- Retain commercial, private, military and unknown filters, callsign/details, and pin/unpin behaviour.
- Never imply universal global aircraft coverage or fabricate/interpolate positions.

## 3. Data page
- Move aircraft query/status/results and provider diagnostics out of Situation Map controls into Data.
- Move the orbital catalogue and update status into Data.
- Keep aircraft class visibility controls with map layer visibility controls.
- Preserve station finder and map navigation behaviour.

## 4. Basemap and overlays
- Basemap order: Dark, Light, Bright, Standard, Field (Fiord), Satellite Imagery.
- Satellite imagery becomes a basemap mode using NASA GIBS, not a raster overlay stacked over another basemap.
- Retain compatible geographic labels/boundaries over imagery where practical.
- Overlay selector contains only None, Terrain Shading and Depth/Elevation (GEBCO).
- Terrain shading remains hillshade-only and does not enable 3D terrain geometry.
- Preserve the existing GIBS date selection, tile cache, attribution, provider terms and cache expiry rules.
- Preserve existing geographic, raster, style and tile cache records. Do not clear IndexedDB or local user data.

## 5. Orientation
- Keep Default flat orientation and Globe Projection.
- Temporarily remove 3D Buildings from the user interface due to reported performance problems.
- Retain the underlying implementation and documentation for later profiling/optimisation.

## 6. Performance and controls
- Evaluate MapLibre style-diff switching where compatible; do not force a full style replacement without evidence it is required.
- Reuse eligible cached style/resource data; avoid duplicate custom source/layer installation.
- Restore independent data layers after style definition is ready, without waiting for all tiles to become idle.
- Debounce rapid style/overlay changes and measure cold/warm transition times and main-thread blocking.
- Reduce the map controls panel default width to approximately half its current rendered width while retaining a usable minimum and responsive layout.
- Dashboard windows previously requested horizontally should remain arranged horizontally when expanded.

## 7. Defect corrections
- Implement the missing `changeMapLanguage()` handler using existing `applyMapLanguage()` logic; persist the selection and test English/local-name modes.
- Inspect the provider road-shield filter expressions. Correct only verified type/null defects; do not replace null with zero without proving intended semantics.
- Improve Space Station Finder navigation: switch to Situation Map, scroll the map into view, resize, then fly to selected coordinates.
- Investigate and fix the reported base-map loading failure, including style schema, glyph/font and provider resource errors. Do not mask errors or misreport provider failures as empty data.

## 8. Preservation constraints
- Preserve IndexedDB `context-local-cache-v1` / `datasets`, localStorage preferences, SQLite data, `data` directory, browser origin `http://127.0.0.1:8787`, and existing Edge profile.
- No `indexedDB.deleteDatabase`, full cache clear, forced full-world sync or infrastructure acquisition.
- Preserve other pages and accepted functionality.

## 9. Acceptance
- JavaScript/Python syntax, Python regression suite and focused 0.7.1 tests pass.
- Microsoft Edge and Chromium acceptance covers icons, cluster clicks/counts, aircraft refresh/error retention, Data-page relocation, basemap/overlay exclusivity, style switching, language switching, station navigation and responsive controls.
- Map style/resource failures are surfaced with diagnostic detail.
- Live provider checks are reported separately; CI fixtures do not prove provider availability on the user's network.
- ZIP integrity, required files, version identity and SHA-256 are verified.
- User-machine Edge verification remains required for live NASA imagery, map styles, overlays and aircraft receiver coverage.

## Branch and release policy
Development branch: `context-0.7.1-dev`. Do not update `main`, merge, tag or describe the candidate as a final release until the user has tested and accepted it.
