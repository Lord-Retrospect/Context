# Context 1.2 — local OSINT application

**Status:** Development and validation candidate. Not a final release. User acceptance remains pending.

## Application identity
- Exact version: **Context 1.2**.
- Local browser origin: `http://127.0.0.1:8787`.
- Windows desktop identity: `com.context.osint` (preserved for in-place upgrade compatibility).
- Application, window and desktop shortcut name: **Context** (no version suffix).
- Local-first application; no Context account or subscription required.

## Primary workspaces
1. Situation Map
2. Empire
3. Domain Query
4. Commodities
5. Currency
6. Statistics
7. News
8. Data

## Map Controls — approved order
1. **Data Centres** — standalone layer.
2. **Conflict Records** — standalone layer.
3. **Energy Infrastructure** — Renewable; Non-renewable; Energy Transfer/Support.
4. **Terrestrial Events** — preserve the existing event taxonomy.
5. **Orbital Objects** — Space Stations; Spacecraft; Satellites, preserving every existing satellite subgroup.
6. **Ports** — four direct entries: Air, Sea, Land and Space.

Ports/Space is the spaceport layer. It must identify spaceports themselves, not individual launchpads, training buildings or landing structures as separate ports. A neutral marker is used where a verified operator/owner emblem is unavailable.

Submarine cable routes, cable landing stations, Internet Exchange Points, telecom towers/mobile infrastructure and power transmission lines are excluded. Data Centres is standalone; there is no Comms Infrastructure parent group.

## Infrastructure sources and geometry
- Basemap styles use the public OpenFreeMap vector-tile service with OpenMapTiles/OpenStreetMap attribution; no API key is configured.
- OpenStreetMap features are subject to ODbL attribution/share-alike obligations and public Overpass instance policies.
- OurAirports airport/airfield CSV data is public domain.
- Historical boundaries use OpenHistoricalMap vector tiles (Public Domain unless otherwise noted); its terrain overlay is modern reference data, not historical terrain.
- Tag coverage includes nodes, closed ways and relation geometries; the implementation now converts closed ways and multipolygon relations into polygon geometry.
- OSM source coverage is uneven. Missing features do not prove that an asset does not exist.
- Source tags, ownership/operator fields, lifecycle states and feature provenance are retained where present.
- No inferred route geometry or unverified facility relationship is presented as fact.

## Global data acquisition — intentionally not included in this candidate
- Viewport-based infrastructure acquisition is disabled. Map movement, zooming and layer toggles must use existing local cache only.
- The Data page offers a metadata-only Taginfo preflight. It queries matching-tag counts and available disk space.
- Taginfo counts are not unique feature counts and do not establish geometry payload size, temporary processing space, final database size or spatial-index overhead. Those byte estimates remain unavailable until a representative extraction and database/index calibration are measured.
- The 1.2 validation candidate does not include or start a large global feature download. Its global acquisition start endpoint fails closed.
- No preflight action authorises a later download. Any future bulk acquisition requires a separate implementation, measured size report and explicit user approval.
- Existing local data/cache must not be deleted or reset.

## Empire workspace
- Timeline defaults to **1991** and moves backwards to a configurable technical lower bound of 3000 BCE. The lower bound is not a claim that source coverage is complete.
- The map uses OpenHistoricalMap administrative boundary vector tiles filtered by effective dates, with a modern terrain reference overlay.
- Selecting a boundary retrieves its OpenHistoricalMap relation tags and, where linked, Wikidata metadata for historical name/aliases, capital, head of state, government, subordinate administrative entities, summary and references.
- Coat-of-arms/logo imagery is reused only when a linked Wikidata claim supplies it and the feature licence is cleared for reuse.
- The current map filters administrative-level-2 boundaries; it does not yet guarantee that every displayed unit is an empire rather than another historical polity/state.
- Wikidata subordinate-entity claims may not be date-qualified and are not automatically described as vassals. Missing facts remain blank.
- Historical coverage, boundary accuracy and feature-level licence exceptions require further live validation.

## Aircraft retrieval
Aircraft are not a persistent Map Controls layer and are not acquired automatically on startup, map movement or Save Now. The dedicated Aircraft map control issues one explicit 250-nautical-mile query around the map centre. General map results include military and unknown classifications only. Commercial/private aircraft discovery is available only through explicit Asset Finder registration/tail-number lookup and user-initiated tracking. Context's local daily request allowance is 400; it is not a provider-guaranteed quota.

## Desktop and portable distributions
- Windows installer: supports clean installation and in-place upgrade while preserving the application identity and user data.
- Portable browser ZIP: contains `START.bat`, a bundled console-enabled server executable and application resources; it must not require separately installed Python.
- Portable `START.bat` keeps the server console visible and opens the browser after the local health endpoint responds.
- Installed desktop mode keeps the server console hidden and manages only its own server process.
- These workflows are configured for validation; no 1.2 build or user acceptance is claimed until Actions and user testing complete.

## Release control
A successful build or automated test run is not user acceptance. Do not merge to `main`, publish a GitHub Release, deploy or designate 1.2 as final without explicit user approval.
