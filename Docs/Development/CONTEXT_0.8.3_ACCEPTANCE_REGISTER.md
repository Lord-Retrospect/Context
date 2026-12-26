# Context 0.8.3 — Acceptance register

Status: development candidate; automated and user acceptance pending.

## Approved visual system
- Preserve the existing approved space-station icon and base satellite icon.
- Use the approved capsule-form spacecraft icon.
- Satellite functional groups retain the base satellite silhouette and use a subordinate colour/accent: communications, weather/Earth observation, navigation, science/technology, military/defence, and other/unclassified.
- Aircraft labels: Commercial, Private, Military, Unknown. The Private label must not say “Private / general”.

## Functional acceptance
- [ ] Aircraft and all orbital object types can be selected from map markers, clusters and catalogues.
- [ ] Selected aircraft, stations, spacecraft and satellites expose visible Pin/Unpin and Track/Stop Tracking controls.
- [ ] Pinned-only mode retains pinned aircraft and all orbital categories; pin state persists across reloads.
- [ ] Permanent station complexes and their modules are classified separately from visiting spacecraft.
- [ ] Docked/visiting spacecraft remain independent map objects and are not merged into the station marker/cluster.
- [ ] Satellite categories have independent controls and category-coloured map markers/clusters.
- [ ] CelesTrak records are deduplicated by NORAD catalogue number, preferring the most specific source group.
- [ ] The selected-object inspector shows category, NORAD ID, calculated altitude, element age, explanatory text and credible source links where available.
- [ ] DUPLEX is identified as the Dual Propulsion Experiment 6U CubeSat and links to NASA Ames' mission report and CU Aerospace.
- [ ] Fresh browser profiles default to Standard map style, Flat orientation, Terrain shading and Native/local labels; saved explicit preferences remain unchanged.
- [ ] Existing IndexedDB, map/raster caches, SQLite user data, pins and saved preferences are preserved.

## Data classification caveats
- CelesTrak source groups are cataloguing scopes, not authoritative object-type labels. The application classifies by known object names and specialist group membership; unmatched records remain Other / unclassified.
- “Military / defence” means the record appears in a public CelesTrak military group or has a matching public designation. It does not assert classified mission capability.
- Docking status is not inferred from proximity or co-orbital position. Where a current authoritative docking manifest is unavailable, the inspector must not assert a live docked status.
- Station module relationships are catalogue-name relationships and should be displayed as such, not as real-time docking telemetry.
- Orbital positions are propagated locally from public GP/OMM elements with SGP4/SDP4. They are calculated positions, not radar observations.

## Test record
Automated results and browser acceptance results are recorded in the 0.8.3 build report included with the validation candidate. Any failing or skipped test must be stated explicitly.
