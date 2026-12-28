# Context — Map Icon Asset Register (updated for 0.8.9)

**Status:** Replacement branding and map icon atlas integrated into the 0.8.9 candidate.

## Application branding
- Primary logo: `Source/App/assets/context-logo-new.webp`
- Favicon: `Source/App/assets/context-favicon.png`
- The primary logo is referenced by the application header/sidebar and favicon declaration.

## Map marker atlas
- File: `Source/App/assets/context-map-icons.png`
- Dimensions: 120 × 288 pixels.
- Grid: 5 columns × 12 rows; 24 × 24 pixels per cell.
- Registration: `registerApprovedMapIcons()` in `Source/App/app.js`.
- Mapping: `APPROVED_MAP_ICON_NAMES` and `APPROVED_MAP_ICON_INDEX`.
- Atlas cell order and full category register: `Docs/Design/CONTEXT_MASTER_ICON_CATALOGUE.md`.

## Rendering convention
- Individual markers use the unframed category icon.
- Single-category clusters use the same icon and live count inside one circular container.
- Mixed-category clusters do not use a misleading single-category icon.
- Pipelines and submarine cables are line geometry, not point-marker assets.

## Verification
The 0.8.9 acceptance suite verifies the logo WebP signature, atlas PNG signature, dimensions, PNG chunk CRCs, decompression and required catalogue mappings. The build workflow also verifies that both binary assets are present in the packaged candidate.

Do not substitute generated or visually similar artwork for these approved assets. When changing the atlas, update its exact cell order, the JavaScript mapping and the tests together.
