# Context — Master Icon Catalogue

- Source artwork: `Docs/Design/icon-sources/` (four user-approved Nano Banana sheets).
- Individual transparent icons: `assets/icons/<key>.png`.
- Runtime atlas: `assets/context-map-icons.png`, 640 × 1536 px, 5 × 12 cells of 128 px.
- Map images: 96 px registered at pixelRatio 2 (48 CSS px).
- Individual markers are unframed. Single-category clusters show the icon and live count inside an unfilled ring in the icon colour.
- Military subtypes cluster together under the general military icon.
- Weather and Earth Observation satellites share one class in the app, so the `satellite-earth-observation` icon is stored but not shown on the map.
- Infrastructure icons are stored; infrastructure layers remain deferred.

## Atlas cell order (`APPROVED_MAP_ICON_NAMES`; do not reorder without updating the code)

| Index | Row | Column | Key |
|---|---|---|---|
| 0 | 1 | 1 | commercial |
| 1 | 1 | 2 | private |
| 2 | 1 | 3 | military |
| 3 | 1 | 4 | unknown |
| 4 | 1 | 5 | cargo |
| 5 | 2 | 1 | bomber |
| 6 | 2 | 2 | fighter |
| 7 | 2 | 3 | drone |
| 8 | 2 | 4 | special-mission |
| 9 | 2 | 5 | satellite |
| 10 | 3 | 1 | space-station |
| 11 | 3 | 2 | satellite-navigation |
| 12 | 3 | 3 | satellite-communications |
| 13 | 3 | 4 | satellite-military |
| 14 | 3 | 5 | satellite-science |
| 15 | 4 | 1 | satellite-weather |
| 16 | 4 | 2 | satellite-earth-observation |
| 17 | 4 | 3 | satellite-unknown |
| 18 | 4 | 4 | conflict |
| 19 | 4 | 5 | earthquake |
| 20 | 5 | 1 | wildfire |
| 21 | 5 | 2 | volcano |
| 22 | 5 | 3 | flood |
| 23 | 5 | 4 | spacecraft |
| 24 | 5 | 5 | weather |
| 25 | 6 | 1 | event-snow |
| 26 | 6 | 2 | event-drought |
| 27 | 6 | 3 | event-tsunami |
| 28 | 6 | 4 | event-landslide |
| 29 | 6 | 5 | event-manmade |
| 30 | 7 | 1 | event-water-colour |
| 31 | 7 | 2 | event-dust-haze |
| 32 | 7 | 3 | event-sea-lake-ice |
| 33 | 7 | 4 | event-temperature-hot |
| 34 | 7 | 5 | event-temperature-cold |
| 35 | 8 | 1 | energy-nuclear |
| 36 | 8 | 2 | energy-bioenergy |
| 37 | 8 | 3 | energy-geothermal |
| 38 | 8 | 4 | energy-marine |
| 39 | 8 | 5 | energy-solar |
| 40 | 9 | 1 | energy-wind |
| 41 | 9 | 2 | energy-hydro |
| 42 | 9 | 3 | energy-substations |
| 43 | 9 | 4 | energy-oil-fields |
| 44 | 9 | 5 | energy-gas-fields |
| 45 | 10 | 1 | energy-coal-mines |
| 46 | 10 | 2 | energy-refineries |
| 47 | 10 | 3 | energy-lng-terminals |
| 48 | 10 | 4 | energy-storage-facilities |
| 49 | 10 | 5 | ports-seaports |
| 50 | 11 | 1 | ports-airports |
| 51 | 11 | 2 | ports-border-crossings |
| 52 | 11 | 3 | comms-cable-landing-stations |
| 53 | 11 | 4 | comms-internet-exchanges |
| 54 | 11 | 5 | comms-data-centres |
| 55 | 12 | 1 | comms-telecom-towers |
