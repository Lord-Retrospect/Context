# Context 0.8.8 — Build Specification

## Scope
- Restore the existing bounded, viewport-driven infrastructure acquisition scheduler for the approved 23 Ports, Energy Infrastructure and Comms Infrastructure layers.
- Map the new layer identifiers to server-side Overpass query selectors while retaining local GeoJSON/CSV import and existing caches.
- Correct initial map-label application across first launch, style changes and language changes.
- Right-align map and conflict headings; remove duplicate drag handles; right-align map controls and make their height follow expanded content, with a viewport-constrained scrolling fallback.
- Replace separate Events report windows with one event stream, category selector and rolling 7/30/365-day filters.
- Add newest-first conflict sorting, optional location grouping and first-seen-aware in-app notifications.
- Apply a consistent dark Context visual treatment to selection details.
- Use the supplied logo and map-icon catalogue as source assets; do not substitute newly invented artwork.

## Infrastructure limitations
Runtime acquisition uses public OpenStreetMap data through the existing multi-provider Overpass client. Queries are limited to bounded visible map tiles. Provider rate limits, mapping completeness and source outages remain constraints. Specialist public datasets may be imported locally; automatic GEM downloads are not part of this implementation. No paid API, key or subscription is introduced.

## Release authority
Validation candidate only. No merge to main, deployment or final release without explicit approval.
