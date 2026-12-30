# Context changelog

## 1.2.3 — corrective development candidate (30 December 2026)
- Added a unified Offline Data Manager inventory for server-side source caches, browser IndexedDB infrastructure/map tiles, cache sizes, freshness and source status; added selective refresh for supported EIA, UCDP, EONET and CelesTrak snapshots.
- Added a visible bulk-acquisition progress bar and total/downloaded/remaining PBF size with a throughput-based remaining-time estimate.
- Enforced a 9 GiB selected regional PBF payload limit in both the browser and server; explicit disk-space preflight and confirmation remain required.
- Corrected infrastructure layer visibility updates, including deselection after data is loaded, cached reactivation and late provider responses.
- Added dynamic infrastructure pointer detection and expanded existing click/pop-up handling to spaceport neutral/logo layers.
- Applied the established map icon scale to infrastructure symbols and category-specific colours to cluster rings.
- Integrated the generated Empire relation register into the runtime filter when the asset is available; broadened the fallback to dated Polygon and MultiPolygon boundaries.
- Removed the Situation Map heading block, relocated the update timestamp to the map header, made Map Configuration a floating collapsible overlay and expanded the map widget to full width.
- Removed the requested duplicate white headings and updated the portable full-version health check/browser-launch path.
- Automated validation, live provider verification, Windows packaging and user acceptance are pending; unresolved defects must remain recorded until tests prove otherwise.

