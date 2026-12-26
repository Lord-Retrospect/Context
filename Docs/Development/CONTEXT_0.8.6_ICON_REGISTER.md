# Context 0.8.6 — provisional icon register

**Status:** Existing artwork only. Replacement icons will be integrated in a later asset-only update after the user supplies the new icon pack.

## Existing raster atlas

- File: `Source/App/assets/context-map-icons.png`
- Current branch blob: `f06c402affb4b43ec5e20ef400b40fe5c180986e`
- File size: 6,120 bytes.
- Atlas registration expects 160×96 pixels, arranged as 32×32 cells in a five-column grid.
- Existing cells, in registration order: Commercial aircraft, Private aircraft, Military aircraft, Unknown aircraft, Satellite, Space Station, Conflict, Earthquake, Wildfire, Volcano, Flood, Natural Event, Weather.

## Existing inline vector icons

- Terrestrial SVG artwork is embedded in `TERRESTRIAL_ICON_SVGS`: Snow, Drought, Manmade, Tsunami, Landslide, Water Colour, Dust and Haze, Sea and Lake Ice, Temperature Extremes.
- Spacecraft uses a dedicated SVG/canvas rendering path.
- Satellite subtype markers are generated from the existing satellite atlas image with subtype-specific accents.
- Military subtype paths already existed in `svgIcon()`; 0.8.6 routes individual military subtype markers through unique MapLibre image IDs instead of reusing atlas cell 2.

## Current military mapping

| Subtype | Individual marker identity | Cluster marker |
|---|---|---|
| Cargo / Transport | `ctx-aircraftMilitaryCargo` | General military atlas icon |
| Bomber | `ctx-aircraftMilitaryBomber` | General military atlas icon |
| Fighter | `ctx-aircraftMilitaryFighter` | General military atlas icon |
| Drone | `ctx-aircraftMilitaryDrone` | General military atlas icon |
| Other / Special Mission | `ctx-aircraftMilitaryOther` | General military atlas icon |

The general Military class retains the existing general military atlas icon. Cluster count and click behaviour require browser acceptance.

## Geometry and visual treatment

- Terrestrial icons use a 32×32 viewBox and are registered from SVG data URIs.
- Military aircraft SVG artwork uses a 52×52 outer canvas with the existing 48-unit artwork translated inward to keep path strokes inside the image bounds.
- The new common SVG registration path records icon ID, category, asset, stage, error and elapsed time. Fallback marker behaviour remains active.
- Visual equivalence, apparent-size parity, anchors, zoom transitions and Edge/Chromium rendering remain pending browser verification.

## Replacement pack handover

When supplied, inspect every asset's actual dimensions, format, transparency, visual bounds and intended category before mapping it. Keep stable semantic marker IDs so artwork can be swapped without changing event/asset classification or persisted data. Do not substitute a merely similar image for a requested exact asset.
