# Context 1.2 — Source and Licence Assessment

**Assessment date:** 29 December 2026  
**Scope:** Sources currently used or proposed by Context 1.2.  
**Download boundary:** No full-world geometry acquisition is authorised or included in the 1.2 candidate.

## 1. OpenFreeMap basemap tiles

**Source:** https://openfreemap.org/  
**Terms:** https://openfreemap.org/tos/

- The public vector-tile instance is documented as free, with no registration, API keys or request/view count limits advertised.
- Commercial use is permitted by the provider's FAQ. The public service is supplied as-is without an SLA.
- Offline downloads are subject to the provider's published per-download limits; Context 1.2 does not prefetch or bulk-download basemap tiles.
- Attribution is required: `OpenFreeMap © OpenMapTiles Data from OpenStreetMap`. The application map attribution has been updated to include OpenMapTiles and OpenStreetMap.
- The basemap style URLs currently use OpenFreeMap Liberty/Dark/Bright/Positron/Fiord styles.

## 2. OpenStreetMap and Overpass

**Source**
- Data: https://www.openstreetmap.org/
- Licence: https://www.openstreetmap.org/copyright
- Taginfo API documentation: https://taginfo.openstreetmap.org/taginfo/apidoc
- Overpass API documentation and public-instance policies: https://wiki.openstreetmap.org/wiki/Overpass_API

**Terms and constraints**
- OSM data is ODbL 1.0. Attribution is required; a derivative database may carry share-alike obligations. The application must preserve provenance and show appropriate map/data attribution.
- OSM data itself is available without a registration requirement or data licence fee. This does not mean that every OSM-hosted tile service is free for third-party use.
- Taginfo `/api/4/tags/list` accepts grouped tag filters and reports `count_all`, node/way/relation counts and `data_until`. These are counts of OSM objects carrying tags, not unique Context assets and not geometry byte estimates.
- Public Overpass instances have usage policies and may be overloaded. The documented FOSSGIS main instance policy includes daily query/data/time limits. It must not be treated as an unlimited bulk-download service.
- The spaceport selector uses `aeroway=spaceport` plus `disused:`, `abandoned:`, `construction:`, `proposed:` and `planned:` lifecycle variants. `aeroway=launchpad` and launch-complex/supporting features are not separate spaceport records.
- Context 1.2 uses Taginfo for global per-tag metadata and a manual, bounded sample preflight across four small regions (Kampala, Rotterdam, Houston and Cape Canaveral). The sample requests use Overpass JSON with full geometry and measure response bytes per stored feature plus SQLite/RTree growth in temporary databases.
- Sample-derived size and disk figures are explicitly low-confidence scenarios: the high-overlap scenario assumes tags overlap heavily; the no-overlap scenario sums returned tag counts. Tag counts are not unique asset counts, may be incomplete, and some tags are broader than final layer selectors. The payload estimate is uncompressed Overpass JSON, not the eventual compressed global extract. It is an indicative planning measure, not a guaranteed download size.
- The daily freshness check queries Taginfo metadata only; it does not repeat geometry samples. The manual sample preflight never writes to the persistent global cache. Existing OSM/Overpass feature selectors remain in source, but the 1.2 local-only map path does not call them for viewport acquisition.
- No full-world feature dataset is downloaded or bundled in the 1.2 candidate. The full acquisition endpoint remains fail-closed pending a later implementation and explicit user approval.
- No full-world Overpass query or geometry download has been started.

**Implementation controls**
- Preserve OSM type/ID, tags, source, timestamps and geometry.
- Query nodes, ways and relations where the category supports them.
- Preserve closed ways as polygons and multipolygon relations as Polygon/MultiPolygon, not arbitrary lines.
- Attribute OSM/ODbL clearly in the application and distributed database documentation.
- Do not use OSM standard raster tiles as a free third-party tile API.

## 3. Taginfo metadata

**Endpoint:** https://taginfo.openstreetmap.org/api/4/tags/list

- Public JSON API; no API key is configured in Context.
- The request groups values as `key1=value1a,value1b,...,key2=value2a,...`.
- `count_all` counts OSM objects carrying each tag. Counts can overlap across the Context tag register and must not be summed as unique assets.
- `data_until` identifies the latest OSM changes reflected in the returned Taginfo result.
- Taginfo does not provide the geometry payload, final database size, spatial-index overhead or update headroom. Context therefore reports those values as unknown until a representative extraction/database calibration is run.
- Automatic 24-hour refresh in the 1.2 candidate is metadata-only; it does not download geometry.

## 4. OurAirports

**Source:** https://ourairports.com/data/

- The provider states that its datasets are released to the Public Domain.
- The airport CSV is updated nightly.
- Spaceport tag semantics: https://wiki.openstreetmap.org/wiki/Tag:aeroway=spaceport (a spaceport is the site; launchpads/launch complexes are separate constituent features).
- The provider gives no guarantee of accuracy or fitness for use.
- The airport dataset is a candidate for the Ports/Air layer; validate field mappings, data freshness and duplicates against OSM before merging records.
- Only the airports dataset is relevant to Context; frequencies, comments, runways and navaids are not automatically included.
- The current source listing shows an airports CSV of roughly 12.8 MB, but this is a changing published file size and is not a Context filtered download estimate.

## 5. OpenHistoricalMap

**Reuse guidance:** https://wiki.openstreetmap.org/wiki/OpenHistoricalMap/Reuse  
**Boundary TileJSON:** https://vtiles.openhistoricalmap.org/maps/ohm_admin.json  
**OHM Overpass:** https://overpass-api.openhistoricalmap.org/api/interpreter

### Boundary polygons
- The OHM reuse page lists the Boundary polygons tileset as administrative boundary polygons, useful for highlighting territories, and advises filtering it heavily because tiles are heavier/slower.
- The tileset is Public Domain unless otherwise noted.
- The TileJSON exposes vector layer `boundaries` and fields including `osm_id`, `name`, `admin_level`, `start_date`, `end_date`, `start_decdate`, `end_decdate`, `border_type`, `disputed` and `disputed_by`.
- Context filters to polygon geometry and administrative level 2, then applies the selected year against `start_decdate` and `end_decdate`.
- The tileset does not expose a Wikidata QID field in its published TileJSON schema; selected features are resolved by OSM element ID to retrieve tags and any linked Wikidata identifier.
- The current implementation is not yet an empire-only map. It may display other level-2 historical polities/states.

### Terrain reference tiles
- Endpoint: `https://static-tiles.openhistoricalmap.org/{z}/{x}/{y}.png`.
- The reuse guidance states these are modern land-cover/terrain tiles, not OHM historical data, based on Natural Earth, GlobCover and GMTED2010.
- The layer is used only as a modern orientation/terrain reference; it must not be presented as historical land cover.
- Overlaying historical boundaries on modern terrain may be anachronistic.

### Feature licences
- OHM data is generally CC0/Public Domain, but individual features may have additional legal requirements.
- Context checks feature-level `license`, `source:license`, `copyright:license` and related notices. Non-commercial, no-derivatives, proprietary, unknown and copyright-only-without-a-licence records are excluded from Wikidata/heraldry reuse.
- The feature-level licence gate is conservative and requires live validation against representative OHM records.

## 6. Wikidata and Wikimedia Commons — spaceport logos and Empire metadata

**Wikidata entity JSON:** https://www.wikidata.org/wiki/Special:EntityData/  
**Wikimedia Commons API:** https://commons.wikimedia.org/w/api.php  
**Commons machine-readable metadata guidance:** https://commons.wikimedia.org/wiki/Commons:Machine-readable_data

- The spaceport resolver reads the controlling/operating entity QID from OSM `owner:wikidata` and `operator:wikidata` tags.
- It reads Wikidata P154 (logo image), then requests Commons `imageinfo` with `iiprop=extmetadata`.
- The resolver accepts only CC0, Public Domain, CC BY or CC BY-SA with attribution present where required.
- Non-commercial, no-derivatives, proprietary, unlicensed and otherwise unverified images are excluded. Neutral map marker remains.
- Popup displays author/credit and licence text. It does not create external provider navigation links.
- Commons metadata is partly stored as free text/HTML, so the parser is defensive and requires live validation. A file's metadata may be missing or incomplete.
- The Empire map uses OHM administrative boundary polygons with a recorded start date, selecting `admin_level=1` (documented empire/union tier) and explicit imperial/subordinate `border_type` values such as `empire`, `caliphate`, `viceroyalty`, `colony` and `protectorate`. Missing end dates remain uncertain and are labelled in the UI.
- The Empire resolver uses Wikidata historical claims only when time qualifiers match the selected year for capital, head of state, government and coat of arms. P94 heraldry is displayed only after Commons licence/attribution verification; unverified images are withheld. The heraldry pattern is currently applied to the selected boundary; other visible boundaries retain neutral shading.
- The linked Wikipedia lead extract is labelled CC BY-SA 4.0 with Wikipedia-contributor attribution. Wikidata P150 results are described as administrative subentities, not confirmed vassals.
- Public endpoints are used without a paid API key. Availability, request throttling and provider terms still apply; no unlimited quota is assumed.

## 7. Source approval status

| Source | Intended use | Cost/key/registration | Licence / policy | Context 1.2 status |
|---|---|---|---|---|
| OpenFreeMap | Basemap vector tiles | Public instance free; no API key/registration; no SLA | OpenMapTiles/OSM attribution required | Approved; no tile prefetch |
| OSM data | Infrastructure features | No data fee or registration; public Overpass limits apply | ODbL 1.0 | Approved subject to attribution and share-alike review |
| Taginfo | Global tag counts only | Public API; no key configured | Metadata service; counts are not geometry | Approved for metadata-only preflight |
| OurAirports | Airports/airfields | Public download; no key | Public Domain; no accuracy guarantee | Candidate source; field/duplicate validation pending |
| OHM boundary polygons | Historical administrative boundaries | Public vector tiles; no key configured | Public Domain unless feature says otherwise | Approved subject to feature-level checks |
| OHM terrain tiles | Modern terrain reference | Public static tiles; no key configured | Reuse guidance identifies modern-source basis; confirm tile policy | Approved as modern reference only |
| Wikidata | Historical/spaceport entity metadata | Public entity API; no key configured | Item metadata subject to source statements | Approved with date-qualified claim rules |
| Wikimedia Commons | Official entity logos | Public API; no key configured | File-by-file licence and attribution | Approved only after resolver verifies licence and attribution |

## 8. Explicit exclusions and open questions
- No paid APIs, commercial Overpass plans, subscription data, mandatory API keys or registration-dependent data sources.
- No full planet file or unfiltered global OSM extract.
- No full-world geometry download in Context 1.2.
- Public service availability is not guaranteed. If a free endpoint becomes unavailable or imposes incompatible limits, Context must report the failure; it must not silently switch to a paid source.
- The exact filtered global feature count, compressed payload size, temporary processing requirement, final SQLite/RTree size and update headroom remain unmeasured.
