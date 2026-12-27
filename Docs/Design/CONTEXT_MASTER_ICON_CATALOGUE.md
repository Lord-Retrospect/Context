# Context — Master Icon Catalogue

**Authoritative implementation assets**
- Replacement application logo: `Source/App/assets/context-logo-new.webp`
- Favicon asset: `Source/App/assets/context-favicon.png`
- Replacement map icon atlas: `Source/App/assets/context-map-icons.png`
- Atlas dimensions: 120 × 288 pixels; 5 columns × 12 rows; 24 × 24 pixels per icon cell.
- The exact PNG atlas is used by the map marker renderer. Individual icons are unframed. Single-category clusters reuse the same category icon inside one circular container with the live count; mixed-category clusters are not represented by this convention.
- Workspace navigation icons remain unchanged in this build.

## Atlas cell order

The atlas order is the `APPROVED_MAP_ICON_NAMES` array in `Source/App/app.js`. The order below is authoritative and must not be alphabetically rearranged without changing the renderer's index mapping.

| Group | Atlas entries, in cell order |
|---|---|
| Aircraft | commercial, private, military, unknown, cargo, bomber, fighter, drone, special-mission |
| Space assets | satellite, space-station, satellite-navigation, satellite-communications, satellite-military, satellite-science, satellite-weather, satellite-earth-observation, satellite-unknown |
| Events | conflict, earthquake, wildfire, volcano, flood, natural-event, weather, event-snow, event-drought, event-tsunami, event-landslide, event-manmade, event-water-colour, event-dust-haze, event-sea-lake-ice, event-temperature-hot, event-temperature-cold |
| Energy infrastructure | energy-nuclear, energy-bioenergy, energy-geothermal, energy-marine, energy-solar, energy-wind, energy-hydro, energy-substations, energy-oil-fields, energy-gas-fields, energy-coal-mines, energy-refineries, energy-lng-terminals, energy-storage-facilities |
| Ports | ports-seaports, ports-airports, ports-border-crossings |
| Communications | comms-cable-landing-stations, comms-internet-exchanges, comms-data-centres, comms-telecom-towers |

## Visual convention

- **Individual marker:** one category icon without a surrounding frame or circular container.
- **Cluster marker:** the matching category icon and current numerical count centred together inside one circular container.
- **Mixed-category cluster:** excluded from the single-category marker convention.
- Numeric examples in the supplied visual reference are explanatory only. Runtime counts must always be calculated from the current cluster contents.
- Asset categories and labels must be derived from source records; do not infer a facility type from a generic icon alone.

## Energy and infrastructure distinctions

- Oil fields, gas fields and coal mines represent extraction; power-generation facilities represent generation and must not be conflated with extraction assets.
- LNG terminals, refineries, substations, pipelines and storage facilities belong to Energy Transfer Infrastructure.
- Storage facility details should display the stored resource only when supplied by source metadata.
- Submarine cables and pipelines are geographic line features, not point markers.
- Airports include airfields; seaports include major harbours; land border crossings remain a separate ports subcategory.

## Maintenance

When replacing the atlas, update the PNG, this catalogue, the `APPROVED_MAP_ICON_NAMES` mapping, and the atlas-dimension/CRC acceptance checks together. Do not use generated approximations or visually similar substitutes for the user-approved assets.
