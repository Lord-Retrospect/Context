# Context 0.8.5 — Build specification

Baseline: accepted Context 0.8.4 commit `98f838aa2ed1d55e74167b2ca9905c179e781a9d`, carried forward on `context-0.8.5-dev`.

## Approved scope

### Map layer hierarchy
1. Conflict Records — standalone selectable layer.
2. Terrestrial Events — parent checkbox with 14 independently selectable event categories:
   - Snow
   - Floods
   - Drought
   - Manmade
   - Tsunamis
   - Volcanoes
   - Wildfires
   - Landslides
   - Earthquakes
   - Water Color
   - Dust and Haze
   - Severe Storms
   - Sea and Lake Ice
   - Temperature Extremes
3. Aerospace — parent checkbox with:
   - Aircraft
     - Commercial
     - Private
     - Military
       - Cargo / Transport
       - Bomber
       - Fighter
       - Drone
       - Other / Special Mission
     - Unknown
   - Tracked Orbital Objects
     - Space Stations
     - Spacecraft
     - Satellites
       - Navigation
       - Communications
       - Military / Defence
       - Other / Unclassified
       - Science / Technology
       - Weather / Earth Observation

Terrestrial and satellite categories retain the approved shortest-to-longest ordering. Parent checkboxes select/deselect descendants; partial selections use the native indeterminate state. The separate Select All / Deselect All buttons are removed. Group headings do not have icons; selectable leaf categories do.

### Event classification and source attribution
- Natural-event records are classified by their source category and event metadata.
- Weather alerts from Uganda DMS CAP, GDACS and NOAA / NWS are classified by event type, not by provider.
- Each alert's information panel retains and displays its issuing source, area, severity, headline and available validity times.
- Icebergs are grouped under Sea and Lake Ice.
- Alerts that cannot be reliably assigned to one of the approved categories are not silently relabelled as another hazard. The source record remains in the event feed; its map-layer classification is unassigned until a supported event type is available.

### Iconography
- Retain existing approved Floods, Earthquakes, Volcanoes, Wildfires and Severe Storms artwork.
- Add original vector icons in the established restrained map-icon style for Snow, Drought, Manmade, Tsunamis, Landslides, Water Color (red droplet), Dust and Haze, Sea and Lake Ice (ice cube) and Temperature Extremes (thermometer).
- Keep the existing icon atlas and unrelated asset iconography intact.

### Persistence and preservation
- Migrate legacy 0.8.4 layer selections to the new event-type keys without clearing unrelated preferences.
- Persist military aircraft subtype and orbital subtype selections.
- Do not clear IndexedDB, browser cache, SQLite, user data, pins or map preferences.
- Preserve deferred infrastructure cache records and keep infrastructure acquisition disabled.

## Radius-circle address entry
- Provide exactly one address-geocoding input in the radius-circle controls.
- Use the concise placeholder `Paste address`.
- Keep coordinate export separate and label it explicitly as coordinates to export, not as another address field.
- Verify that entering an address triggers one geocoding request and places the radius circle at the returned coordinates.

## Validation requirements
- Python compilation and full Python regression suite.
- JavaScript syntax and terrestrial-event classification tests.
- Browser interaction tests in Microsoft Edge and Chromium, including parent/child selection, partial selection, icon registration, weather-alert classification and source attribution.
- Existing map display, cache, orbital and satellite propagation acceptance checks.
- Live public-provider smoke checks, reported separately from deterministic application tests.
- Candidate package required-file checks, ZIP integrity and SHA-256.
- User acceptance remains pending until the user tests the candidate.
