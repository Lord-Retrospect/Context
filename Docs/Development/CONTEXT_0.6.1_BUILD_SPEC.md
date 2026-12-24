# Context 0.6.1 — Corrective Build Specification

Status: implementation approved; development in progress.
Base: `context-0.6-dev` at `83a5d174a1398a949b9bf7c7bdfd5545f439b9cb`.
Working branch: `context-0.6.1-dev`.
Release archive target: `Context_0.6.1.zip`.
The `main` branch is not a target for this work and must remain unchanged pending user acceptance.

## Scope and invariants

- Correct the 0.6 core MVP without reintroducing infrastructure acquisition or controls.
- Preserve the existing browser origin (`http://127.0.0.1:8787`), Edge profile, IndexedDB geographic cache, raster tile cache, local settings and accepted data.
- No indiscriminate cache clearing and no full-world tile download.
- Preserve existing accepted Domain Query, Commodities, Currency and News functionality.
- Keep infrastructure source code and deferred requirements intact.

## Map resources and synchronization

- Repair NASA GIBS satellite imagery, terrain shading and GEBCO bathymetry/elevation overlays.
- Retain the existing raster tile cache and cache policies; add missing cache coverage only where provider terms and browser behaviour permit.
- Investigate all map styles, including 3D buildings. Cache style documents and eligible dependent resources where permitted; surface concrete load failures.
- Add a visible Sync Now action.
- Synchronize enabled core live datasets and prepare supported map styles/overlays for the current map area and a controlled adjacent zoom range. Do not fetch the entire world at all zooms.
- Report progress and separate completed, reused, refreshed, skipped, failed and deferred resources.
- Honour provider cache directives, expiry, attribution, licensing, rate limits and quotas.

## Map markers, clusters and tracking

- Individual point markers are unframed icons; cluster markers use a contained symbol with count.
- Apply clustering to aircraft, satellites, space stations and event point layers.
- Cluster symbol and colour must reflect homogeneous category composition. Mixed clusters must expose a category breakdown rather than misleadingly displaying one category.
- Selecting a cluster displays count/composition and supports inspection of individual records; zooming in progressively separates members.
- Pin/unpin aircraft and space objects; clearing unpinned objects must retain pinned objects.
- Automatically refresh visible-area aircraft positions while the aircraft layer is enabled, with bounded polling and provider backoff. Preserve map-centred coverage and report provider freshness/coverage honestly.
- Keep space-station finder functional.

## Icon design and classification

- Approved visual direction: first reviewed icon set, without circles around individual markers. Circles/contained treatments are reserved for clusters.
- Commercial: passenger-airliner icon; private: business-jet icon; unknown: UFO icon; general military: general military-aircraft icon.
- Military subtype icons: cargo/transport, bomber, fighter, drone, and other/special-mission (e.g. surveillance/early-warning).
- Use a military subtype only when the available aircraft metadata and reference-catalogue match support it reliably. If military status is known but subtype is not, use general military. Do not infer a subtype from location, route or appearance.
- Commercial and private retain their single default icons.
- Aircraft filters: commercial, private, military, unknown. Independent colours per classification; remove the generic aircraft colour selector.
- Satellite and space-station icons should be recognisable silhouettes.
- Conflict icon: crossed swords.
- Natural events use subtype-specific icons: wildfire and volcano fiery orange; flood blue; remaining event categories retain their approved colours/symbols.
- Earthquake and global-weather symbols retain their approved designs/colours.

## Event details and reporting

- Event clusters are selectable and show count, composition, geography, severity/magnitude where available, and individual records.
- Event detail panels show available title/category, location, time, magnitude/severity/status, description, source and original provider link.
- Related reporting links may be shown only when demonstrably relevant to the specific event. If no relevant reporting is found, say so; do not invent or substitute generic articles.

## Data synchronization UI

- Restore a visible Sync Now action.
- Scope it to enabled core datasets and map resources; infrastructure remains excluded.
- Show progress, completion, cache reuse, errors, provider limits and deferred work.

## Statistics

- Show the chart crosshair/value tooltip only when the pointer is over a real data point with an available value.

## Verification and release gates

- Deterministic fixture tests for icon classification, event categories, cluster composition, click/inspect/zoom behaviour, pin retention, filters and cache logic.
- Browser tests in Edge and Chromium for map rendering, style switching, overlays, sync UI and existing accepted pages.
- Verify existing cache records and browser origin remain intact.
- Separate deterministic CI from live provider smoke checks; transient provider outages must be reported distinctly.
- Verify all changes with actual test results. Do not describe untested functionality as passed.
- Produce a build report, release manifest, checksums and `Context_0.6.1.zip` only after the build and validation are complete.
- Do not merge into `main` until the user has tested and accepted 0.6.1.
