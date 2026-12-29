# Context 1.2 — Acceptance Criteria

## A. Acquisition safety and local cache
- [ ] No large global data file or bulk download is included in the 1.2 candidate.
- [ ] Global acquisition start endpoint is blocked and returns a clear non-success response.
- [ ] Preflight reports Taginfo matching-tag count bounds, available disk space, current local DB size/records and spatial-index type.
- [ ] Preflight labels actual download size, temporary storage, final DB size and update headroom as unknown until measured.
- [ ] No viewport movement, zoom, layer toggle or manual cache refresh calls external geographic data providers.
- [ ] Local viewport reads return only features from the persistent SQLite global cache.
- [ ] Existing browser cache is not deleted; global-cache features merge by source identity.
- [ ] SQLite RTree is used where available; fallback index is reported.
- [ ] Incremental upsert is transactional and preserves the previous cache on failure.
- [ ] Daily automatic check is metadata-only; it cannot start geometry acquisition.
- [ ] Manual preflight is metadata-only; no large download begins.
- [ ] Local cache survives application restart and installer upgrade.

## B. Map Controls and infrastructure
- [ ] Exact order: Data Centres; Conflict Records; Energy Infrastructure; Terrestrial Events; Orbital Objects; Ports.
- [ ] Energy groups and all subgroups match the approved hierarchy.
- [ ] Orbital Objects preserves Space Stations, Spacecraft, Satellites and all existing satellite subgroups.
- [ ] Ports contains exactly Air, Sea, Land, Space as direct entries.
- [ ] Removed infrastructure categories do not appear.
- [ ] Data Centres is standalone.
- [ ] Approved OSM tag register covers relevant alternative tags and lifecycle states.
- [ ] Nodes, closed ways, multipolygon relations and route relations retain correct geometry types.
- [ ] Live source tests return valid records in representative geographic regions.
- [ ] Feature counts, coverage and source provenance are visible and not described as complete unless measured.

## C. Spaceports
- [ ] Spaceport itself is the feature; launchpads and supporting facilities are capabilities, not separate port records.
- [ ] Controlling entity and operating entity are distinguished when source data provides both.
- [ ] Launch, landing/re-entry, training, mission control and other capabilities are shown only when source-backed.
- [ ] Official owner logo is preferred; operator logo is fallback.
- [ ] Only Wikidata P154 and Commons metadata verified logos with eligible licences are displayed.
- [ ] Non-commercial, no-derivatives, proprietary and unknown licences are excluded.
- [ ] Neutral grey marker remains when no verified logo is available.
- [ ] Logo image loads and map marker updates without breaking clusters.

## D. Empire
- [ ] Timeline defaults to 1991 and supports movement backwards.
- [ ] Historical boundary polygons are filtered by effective date.
- [ ] Standard basemap and terrain shading are present.
- [ ] Selected territory is identified with source date and boundary type.
- [ ] Capital, head of state and government are shown only when Wikidata qualifiers match the selected year.
- [ ] Subordinate territory claims are clearly distinguished from vassalage and flagged if undated.
- [ ] Historical names, aliases, summary and reference links are sourced.
- [ ] Coat of arms is used only when date-qualified and licence-eligible.
- [ ] Missing/uncertain facts are left blank.
- [ ] Empire-only classification is verified or the UI explicitly identifies the displayed unit as a general historical polity rather than an empire.

## E. Aircraft and clustering
- [ ] Aircraft hover preview draws a 250 nm radius without making a request.
- [ ] Aircraft query runs only on explicit user action.
- [ ] General aircraft results include military and unknown only.
- [ ] Commercial/private results require explicit Asset Finder lookup.
- [ ] Daily 400-request app allowance persists across restart.
- [ ] Query shows loading, progress, result, failure and provider rate-limit states.
- [ ] Single-category cluster outline matches category colour.
- [ ] Mixed cluster displays component icons in a grid and uses neutral outline.
- [ ] Cluster counts remain legible; selection exposes all underlying records.
- [ ] Zoom progressively separates distinct features; no numeric-only dead ends.

## F. Build, packaging and release
- [ ] Python syntax, unit and regression tests pass.
- [ ] Node UI and static tests pass.
- [ ] Chromium and Edge browser acceptance pass.
- [ ] Live provider tests are distinguished from mocked tests.
- [ ] Windows installer clean install and in-place upgrade preserve data/profile/settings.
- [ ] Installed desktop launches without a visible server console and stops only its own server.
- [ ] Portable ZIP extracts, START.bat starts the bundled server without Python, browser opens after health, console remains visible and closing it stops the server.
- [ ] Both packages have SHA-256 checksums and verified contents.
- [ ] Version metadata says 1.2; app/window/shortcuts say Context without version suffix.
- [ ] Validation report and documentation are updated.
- [ ] User personally tests candidate; user acceptance is not inferred from CI.
- [ ] No merge, publication, deployment or final release without separate approval.
