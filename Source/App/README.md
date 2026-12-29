# Context 1.1.1 — local OSINT application

**Status:** Development and validation candidate. Not a final release. User acceptance remains pending.

## Application identity
- Exact version: **Context 1.1.1**.
- Local browser origin: `http://127.0.0.1:8787`.
- Windows desktop identity: `com.context.osint` (preserved for in-place upgrade compatibility).
- The application is local-first and does not require a Context account or subscription.

## Primary workspaces
1. Situation Map
2. Domain Query
3. Commodities
4. Currency
5. Statistics
6. News
7. Data

## Map layer hierarchy
- Conflict Records
- Terrestrial Events
- Aerospace: Tracked Orbital Objects, including Space Stations and Satellites
- Energy Infrastructure: Renewable, Non-renewable and Energy Transfer/Support
- Comms Infrastructure: Data Centres only
- Ports: Air (airports and airfields), Sea (seaports and harbours), Land (land border crossings)

Submarine cable routes, cable landing stations, Internet Exchange Points and telecom towers/mobile infrastructure are removed from the 1.1.1 layer taxonomy. Existing records are not deleted where shared with another supported feature. Energy transmission lines are not included.

## Aircraft retrieval
Aircraft are not a persistent Map Controls layer and are not acquired automatically on startup, map movement or Save Now. The dedicated Aircraft map control issues one explicit 250-nautical-mile query around the map centre. General map results include military and unknown classifications only. Commercial/private aircraft discovery is available only through explicit Asset Finder registration/tail-number lookup and user-initiated tracking. Context's local daily request allowance is 400; it is not a provider-guaranteed quota.

## Data and attribution
OpenStreetMap data is subject to ODbL attribution/share-alike obligations and public Overpass instance policies. OurAirports airport/airfield CSV data is public domain. Coverage is uneven; a missing feature is not evidence that the asset does not exist. Provider errors, empty results and partial coverage must remain distinguishable.

## Map interaction conventions
- Individual features use the approved feature icon without a filled marker circle.
- Clusters use an outlined circle with a count and the represented icon(s).
- Feature selection remains in Context and must expose the available source metadata.
- No synthetic route geometry or unverified facility relationships are to be presented as fact.

## Data preservation and desktop upgrades
Preserve the existing application identity, WebView2 profile, local origin, settings, SQLite database, IndexedDB cache, imported infrastructure files and user data during upgrades. Do not clear site data or reset databases. The 1.1.1 upgrade-in-place test remains an acceptance requirement and is not yet reported as passed.

## Release control
A successful build or automated test run is not user acceptance. Do not merge to `main`, publish a GitHub Release, deploy or designate 1.1.1 as final without explicit user approval.
