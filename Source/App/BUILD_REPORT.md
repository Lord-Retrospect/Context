# Context 0.9.0 — application build notes

**Status:** Validation candidate; automated validation in progress; independent user acceptance testing pending.

- **Branch:** `context-0.9.0-dev`
- **Baseline:** `context-0.8.9-dev` at `cdee460c50d3a7bc7f9a923e2fc633955d977586`
- **Scope:** Map controls layout, layer catalogue icons, map marker legibility and infrastructure rendering.
- **Main branch:** unchanged. No merge, deployment or final release has been performed.

## Corrections

- Corrected invalid MapLibre geometry filters. The previous three-argument `in` expressions were rejected by MapLibre, preventing infrastructure line, polygon and point layers from registering. The filters now use a literal geometry-type array.
- Prevented dependent symbol-layer registration from referencing invalid geometry filters.
- Restored a single-column, left-aligned layer hierarchy. Parent checkboxes and disclosure controls are no longer squeezed into competing columns.
- Expanded the map-controls popover, removed horizontal overflow, and increased checkbox/icon/label spacing.
- Added the approved icon-atlas glyph to each ports, energy and communications leaf layer.
- Enlarged the icon atlas glyphs in the controls and adjusted sprite-cell offsets to match.
- Increased individual and clustered map icon sizes across zoom levels.
- Preserved existing cache namespaces, local imports, geographic records, preferences and user data. No destructive cache/database reset was introduced.

## Infrastructure data behaviour

The application continues to synchronise enabled infrastructure layers using bounded, viewport-based public OpenStreetMap/Overpass requests. Local GeoJSON/CSV imports remain supported. Provider rate limits, OSM tagging completeness and geographic coverage remain variable. Browser fixture tests verify that valid point/line/polygon GeoJSON can register as MapLibre layers; they do not prove that every real-world region has mapped features or that every public Overpass provider is currently reachable.

## Validation

The dedicated 0.9.0 GitHub Actions workflow runs syntax/regression tests, Edge browser acceptance, package checks and extracted-package launch tests. The final run ID, job results, package checksum and remaining limitations will be recorded after successful completion.

## User acceptance

Independent testing remains pending. Test the candidate in a separate extracted folder first, preserve the existing `data` directory and browser profile, and verify ports, energy and communications layers at a known mapped location and multiple zoom levels.
