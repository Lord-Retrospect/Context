# Context 1.2.3 — implementation brief

Continue the existing 1.2.3 development branch; do not restart the application or replace the architecture.

## Recovered baseline

- Repository: `Lord-Retrospect/Context`
- Branch: `context-1.2.3-dev`
- Starting branch HEAD at the beginning of this work: `2f0dd00d734ea183924e456e5a5595ca016b7e5b`
- Previous 1.2.2 application source: `04274dddf445f42d54c37ec298d3f1e2f12fcdbf`
- The initial 1.2.3 branch work generated a separate Empire relation register but did not integrate it into the application.
- Previous register runs 52686583463 and 52686831168 failed; run 52687102611 succeeded and produced 1,220 records from 11,183 OHM relations.

## Requested scope

The full user-requested scope is recorded in:
- `CONTEXT_1.2.3_CORRECTION_REGISTER.md`
- `CONTEXT_1.2.3_ACCEPTANCE_CRITERIA.md`
- `CONTEXT_1.2.3_OFFLINE_DATASET_READINESS.md`

Priority corrections:
1. Ports/Energy deselection must hide every already-loaded feature.
2. Infrastructure pointer and click behaviour must match established map layers.
3. Individual and cluster icon scales must match the established map system.
4. Cluster ring colour must match the category icon palette.
5. Spaceports and Land Border Crossings must be verified live, not merely present in a tag map.
6. Empire historical overlays must actually render for multiple historical years.
7. Portable launch must open the default browser automatically after health check.
8. Situation Map must reclaim space; timestamp moves into map header; controls and sidebar collapse independently.
9. Remove only the specified duplicate white headings.
10. Unified Offline Data Manager, 9 GB limit, visible transfer progress and catalogue/cache optimisations.

## Current source implementation

The current branch includes:
- Infrastructure visibility state propagation, cached reactivation and late-response guard.
- Dynamic infrastructure pointer detection and extended click handling for spaceport neutral/logo layers.
- Shared individual and cluster icon-size expressions.
- Category-specific cluster ring colours.
- Empire register loading and relation-ID filtering with Polygon/MultiPolygon support and a fallback filter.
- Portable exact-version health check and browser invocation marker.
- Situation Map header/layout changes, floating Map Configuration collapse and full-width map widget.
- Redundant heading removals.
- Offline cache inventory, browser IndexedDB inventory and selective refresh for supported sources.
- 9,000,000,000-byte PBF acquisition cap and total/downloaded/remaining/ETA progress bar.
- Four-worker Geofabrik metadata probes with bounded retries.

These source changes are not acceptance evidence until the current 1.2.3 Actions workflows finish.

## Known incomplete items

- Incremental Geofabrik replication is not implemented; current updates use checksum-aware regional snapshot replacement.
- A real regional PBF import has not been run to measure temporary index and final database growth.
- The Offline Data Manager does not yet expose a universal refresh/download action for every persistent cache.
- Spaceport and Land Border Crossing live rendering remains to be verified.
- Empire multi-year overlay test remains to be verified.
- User acceptance is pending.

## Validation workflows

- `.github/workflows/validate-123.yml`
- `.github/workflows/desktop-123.yml`

Inspect all job logs and step outcomes. Live provider smoke steps are allowed to report unavailable; do not mark those requirements complete unless their tests pass. Build success alone does not prove feature acceptance.

## Release authority

Do not merge protected branches, publish, deploy or designate a final release. Deliver a validation candidate for user testing only after build and artefact verification.
