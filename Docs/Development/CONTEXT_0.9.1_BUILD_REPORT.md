# Context 0.9.1 — build report

## Objective
Correct infrastructure source selection, synchronisation pressure, asset legibility, clustering and feature inspection while preserving existing application and user data.

## Historical source finding
The 0.4.5-era implementation included submarine-cable layer keys, but the recorded acquisition path was public Overpass endpoints. No prior repository evidence confirms that a separate cable-route dataset was imported successfully.

A legacy Open Undersea Cable Map dataset is available, but its CC BY-NC-SA 3.0 terms are non-commercial. It is not bundled or used as a default source. TeleGeography's current detailed data is commercially licensed. OSM's documented underwater communication-line tags remain the free supplementary route source.

## Data-source strategy
- Gas pipelines: OSM man_made=pipeline filtered to gas/natural-gas substance, supplemented by manually imported Global Gas Infrastructure Tracker GIS files. GEM publishes route data in GeoJSON, GeoPackage and shapefile formats. It focuses on transmission pipelines, not distribution/gathering networks.
- Submarine data cables: OSM communication=line with submarine=yes and/or underwater location, plus seamark:type=cable_submarine. Terrestrial fibre is excluded. Cable name, operator/owner, reference and endpoint details are shown only when supplied by the source.
- Seaports: modern industrial=port plus harbour/seamark classifications.
- Border crossings: remove non-standard highway=border_control; retain barrier=border_control candidates, with community-mapped coverage caveat.
- Internet exchanges: query telecom=internet_exchange, not generic telephone telecom=exchange.
- Energy storage: query only records with explicit stored-resource/content/substance/storage classification. Generic unclassified tanks are excluded. Feedstock/source-of-supply metadata is surfaced when present.
- Marine energy: removed from active layer catalogue. Existing cache/import files are not deleted.

## Rendering and interaction
- Gas pipelines: green for explicitly operational/functional; orange for explicitly damaged, inactive, disused, abandoned or under construction; neutral grey when status is unknown. Unknown is not assumed operational.
- Submarine communications cables render as gold lines.
- Infrastructure point features use clustering and expand on click; individual points, lines and polygons open a common information popup.
- Infrastructure symbol sizes increased to at least 1.3x prior zoom stops.
- Popup fields include name, category, operator, owner, status, stored resource, feedstock source, cable endpoints/connections, length, capacity, service dates, source, dataset date and licence where supplied. Missing fields are omitted, never inferred.
- Infrastructure sync uses one browser worker to reduce simultaneous Overpass pressure; existing provider cooldown, bounded tile requests, cache and request deduplication remain.

## Limitations
OSM completeness varies. A valid empty response does not prove an asset is absent. GEM downloads require the dataset access/download process and local import with provenance/licence; no automatic GEM download or live full-world sync is claimed. The historic cable archive is not used because its licence is non-commercial. TeleGeography detailed route data requires a commercial licence. Full geographic live-provider coverage must be demonstrated through region-based retrieval and user testing, not fixtures.

## Validation status
Updated as 0.9.1 implementation and CI evidence become available. Automated tests, live-provider tests, package integrity and independent user acceptance are reported separately.
