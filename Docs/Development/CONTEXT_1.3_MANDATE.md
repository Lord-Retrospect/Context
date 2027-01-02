# CONTEXT BUILD 1.3 – AMALGAMATED DEVELOPMENT MANDATE

**Project:** Context  
**Target version:** 1.3  
**Development scope:** Naval Assets, Offline Data Manager improvements, Empire dataset architecture and interface corrections, global infrastructure coverage, spaceport icon composition and outstanding provider defects.

**Development authority:** Implementation and validation are authorised. Protected-branch merges, publication, deployment and final-release designation require separate explicit approval.

---

# PART 1 – SOURCE OF TRUTH, BASELINE AND DEVELOPMENT RULES

## 1.1 Repository and baseline

Use the connected GitHub repository as the authoritative source:

- Repository: `Lord-Retrospect/Context`
- Previous version: 1.2.3.4
- Previous development branch: `context-1.2.3.4-dev`
- Recorded baseline commit: `974def2cb7dc994439361a70a37b89596f6977fb`
- New target: Build 1.3

Before making changes:

1. Verify that the recorded branch and commit remain available and establish the actual current branch HEAD.
2. Inspect the existing application source, dependencies, configuration and architecture.
3. Inspect existing workflows and Actions results.
4. Inspect previous build artefacts and validation reports.
5. Read the master design, current-state document, changelog, handover, implementation briefs, correction registers and acceptance criteria.
6. Inspect the existing Offline Data Manager, Empire page, Situation Map, infrastructure data acquisition, spaceport markers and Asset Tracker.
7. Locate the attached naval icon package and the attached default spaceport icon ZIP.
8. Establish which earlier requirements have already been implemented, which are incomplete and which are defective.

Continue the existing architecture. Do not restart the application or replace working components unnecessarily.

Create an updated Build 1.3 correction register and testable acceptance criteria.

## 1.2 Version identity

The application-facing version must be exactly **1.3** throughout:

- Browser title and visible application version.
- Local server health information.
- Desktop application metadata.
- Installer and portable package metadata.
- Build manifests and validation reports.

Use valid Cargo/Tauri semantic-version metadata while preserving the exact user-facing version.

## 1.3 Preservation

Preserve:

- Existing infrastructure cache records.
- Existing imported datasets.
- Existing map preferences.
- Existing offline data.
- Existing user profiles.
- Existing Empire records and historical metadata.
- Existing aircraft and orbital tracking.
- Existing accepted map-layer hierarchies.

No destructive migrations, database resets or unnecessary reacquisition.

---

# PART 2 – NAVAL ASSETS MAP LAYER

## 2.1 Placement

Introduce a dedicated expandable group named:

**Naval Assets**

It must appear immediately beneath **Conflict Records** in the Situation Map's Map Controls hierarchy.

It must have:
- Main group checkbox.
- Expandable vessel categories.
- Individual subgroup checkboxes.
- Independent visibility controls.
- Persistent visibility preferences.

It must follow the existing map-layer architecture.

## 2.2 Vessel classification

Implement the following classification hierarchy.

**1. Aircraft Carriers**
- Aircraft Carriers.

**2. Surface Combatants**
- Cruisers.
- Destroyers.
- Frigates.
- Corvettes.

**3. Amphibious Warfare**
- Amphibious Assault Ships.
- Landing Helicopter Docks.
- Landing Platform Docks.
- Landing Ships.

**4. Patrol and Coastal Warfare**
- Offshore Patrol Vessels.
- Patrol Boats.
- Fast Attack Craft.
- Missile Boats.
- Coastal Defence Vessels.

**5. Mine Warfare**
- Minehunters.
- Minesweepers.
- Minelayers.
- Mine Countermeasure Support Vessels.

**6. Naval Auxiliary and Logistics**
- Fleet Replenishment Ships.
- Naval Oilers / Fuel Tankers.
- Naval Cargo / Supply Ships.
- Repair and Maintenance Vessels.
- Salvage Vessels.
- Naval Tugs.
- Submarine Support Vessels.

**7. Special-purpose Naval Vessels**
- Intelligence Vessels.
- Signals Intelligence Vessels.
- Hydrographic Survey Vessels.
- Oceanographic Research Vessels.
- Training Vessels.
- Hospital Ships.
- Icebreakers.

**8. Submarines**
- Nuclear Attack Submarines.
- Ballistic Missile Submarines.
- Guided Missile Submarines.
- Diesel-electric Submarines.
- Air-independent Propulsion Submarines.

## 2.3 Supplied icon assets

Use the naval icons supplied in the attached package.

Inspect the actual archive contents and filenames before integration.

Create an explicit mapping between each vessel classification and its corresponding icon.

Do not regenerate, redesign or substitute the supplied icons.

Individual vessels must display:
- Their unique vessel-type icon.
- Their associated country's national flag above the icon.

Examples:
- American aircraft carrier: aircraft carrier icon with United States flag.
- British destroyer: destroyer icon with United Kingdom flag.
- French frigate: frigate icon with French flag.

The flag must be a badge overlaid above the vessel icon, not a separate marker.

Preserve the existing Context icon conventions:
- No decorative filled circle around individual icons.
- Correct icon sizing.
- Transparent backgrounds.
- Consistent selection and pinning behaviour.

If nationality cannot be verified, do not invent a flag.

## 2.4 Free public-source data

The naval integration must not introduce paid providers, API keys, subscriptions or commercial licensing requirements.

Prioritise the following sources.

**A. US Naval Vessel Register**

https://www.nvr.navy.mil/nvr/

Use publicly accessible official records for:
- Vessel names.
- Hull numbers.
- Vessel classes.
- Naval classification.
- Home ports.
- Service status.
- Fleet assignments where documented.

Use accessible public records and downloadable material. Do not assume an undocumented bulk-download interface.

**B. NOAA AccessAIS / MarineCadastre**

https://coast.noaa.gov/accessais/

Use downloadable historical AIS records where applicable.

Relevant properties:
- Historical position observations.
- Military vessel classification.
- CSV and GeoParquet downloads.
- CC0 1.0 public-domain data.
- US geographic coverage rather than global coverage.

Do not present historical observations as current positions.

**C. Official national naval registers and publications**

Research publicly accessible official national sources.

Use them for vessel identities, classifications, home ports and documented naval assignments where the information and permitted use can be verified.

Where a country does not provide structured downloadable records, document that limitation rather than inventing a data feed.

**D. Copernicus Sentinel-1 – future research**

https://dataspace.copernicus.eu/browser/

Potential future use for independent historical vessel-presence observations.

Do not implement automated military vessel identification from satellite imagery as part of this build.

### Excluded sources

Do not introduce:
- AISHub as an approved API dependency.
- Global Fishing Watch API.
- AISstream.
- Paid maritime tracking providers.
- Commercial vessel databases.

Do not assume that free website access grants permission to redistribute its underlying records.

### Acquisition method

Use permitted direct downloads, official public records and static datasets.

No new API keys or mandatory user registrations.

Maintain a source register documenting source, licence, coverage, retrieval method, update frequency and limitations.

## 2.5 Vessel information panels

Selecting a vessel must open the existing-style information panel.

Display available information:

**Identification**
- Vessel name.
- Country and national flag.
- Hull number.
- Vessel category.
- Vessel class.
- Naval operator.
- Service status.
- Commissioning date.

**Assignment**
- Home port.
- Naval base.
- Fleet assignment.
- Operational command, where documented.

**Formation**
- Associated strike group or naval formation.
- Formation type.
- Vessel's role.
- Other documented members.

**Position**
- Latitude and longitude where an appropriately delayed or historical public observation exists.
- Observation timestamp.
- Source.
- Data age.

**Provenance**
- Identification source.
- Last verification.
- Confidence or uncertainty.
- Conflicting-source warnings.

Unknown information must remain explicitly unknown.

## 2.6 Strike Group Tracker and Finder

Preserve the previously approved Strike Group functionality.

The Asset Tracker must include:
- Aircraft Tracker.
- Orbital / Space Station Tracker.
- Strike Group Tracker.

The Strike Group Tracker must have a dynamically populated dropdown of documented formations.

Supported formation types:
- Carrier Strike Groups.
- Amphibious Ready Groups.
- Expeditionary Strike Groups.
- Surface Action Groups.
- Naval Task Groups.
- Naval Task Forces.

Selecting a formation should display its documented members, flagship, country, formation type, sources and verification dates.

The Strike Group Finder must allow searching by vessel name or hull number.

Example: searching for **Washington** should identify USS George Washington (CVN-73), then retrieve its documented formation membership where available.

The user must be able to navigate between the individual vessel and its associated formation.

Do not assume formation membership from geographic proximity.

Historical membership must not automatically be treated as current membership.

Group tracking must use the geographic distribution of its identified members, not an invented single position.

## 2.7 Map clustering

At closer zoom levels:
- Display individual vessels with unique icons and national flags.
- Selecting a vessel opens its information panel.

At wider zoom levels:
- Use the established clustering architecture.
- Use the supplied Strike Group icon for appropriate geographically coherent formation clusters.
- Display the number of represented vessels.
- Preserve individual vessel identities.

Do not collapse geographically distant formation members into one artificial marker.

Do not obscure icons with opaque cluster backgrounds.

For this implementation, use historical or appropriately delayed public position observations, not real-time military operational tracking.

---

# PART 3 – OFFLINE DATA MANAGER: SIZE ESTIMATION

## 3.1 Existing defect

In the Offline Data Manager, some dataset groups display size estimates while others do not.

This makes it difficult to determine the total storage requirements before downloading.

Correct the underlying issue rather than merely hiding missing values.

## 3.2 Estimate Size button

Introduce an **Estimate Size** button above the existing size column on the right-hand side of the Offline Data Manager.

When activated, it should attempt to determine the downloadable size of every listed dataset.

Use appropriate non-API methods, including:
- HTTP HEAD requests where permitted.
- Public file metadata.
- Content-Length headers.
- Existing source manifests.
- Direct download catalogue metadata.

Do not download entire datasets merely to determine their size.

Where a source does not expose a reliable size:
- Display Unknown or Estimate Unavailable.
- Do not display zero as though the dataset were empty.
- Do not fabricate a precise value.

Show the estimation status for each dataset.

## 3.3 Individual and cumulative estimates

Every dataset should display its estimated download size.

When a user selects one dataset, show the expected download size.

When several datasets are selected, calculate their cumulative size.

The interface must distinguish:

1. Individual dataset size.
2. Total selected download size.
3. Existing locally cached size.
4. Additional storage required.
5. Uncertain or unavailable estimates.

Avoid double-counting shared files or packets used by multiple datasets.

Where compressed download size and extracted/imported storage size differ, show them separately.

## 3.4 Dynamic selection updates

The cumulative estimate must update automatically whenever the user:
- Selects a dataset.
- Deselects a dataset.
- Selects an entire category.
- Uses Select All.
- Uses Select None.
- Uses Select All Not Local.

Provide a clearly visible total for the selected datasets.

Do not require the user to reopen the manager to see the updated total.

## 3.5 Estimation status

The Estimate Size operation must:
- Show which datasets are being checked.
- Indicate completed, unavailable and failed checks.
- Handle timeouts and provider failures.
- Avoid blocking the entire interface while checking multiple sources.
- Preserve existing estimates where a later refresh fails.
- Allow retrying unavailable estimates.

The size-estimation operation must not initiate dataset downloads.

## 3.6 Download preflight

Before acquisition, show:
- Total selected download payload.
- Estimated extracted/imported size where known.
- Existing cached size.
- Additional free disk space required.
- Available disk space.
- Shared-file reuse.
- Uncertain estimates.

Require explicit confirmation before a substantial acquisition.

Preserve the existing selected-only acquisition, cancellation, pause/resume and progress architecture.

Do not automatically initiate a full-world infrastructure download.

---

# PART 4 – EMPIRE PAGE

This workstream has several outstanding functional and presentation defects.

## 4.1 Polity details button overlap

The Empire page currently has a chevron button used to open polity details.

It overlaps the map zoom-in and zoom-out controls.

Correct its positioning.

Move the polity-details chevron below the zoom-in and zoom-out controls.

Requirements:
- No overlapping controls.
- No obstruction of map interaction.
- Consistent spacing.
- Correct behaviour at different window sizes.
- Preserve the existing polity-details functionality.

Do not unnecessarily reposition the map's other established controls.

## 4.2 Empire page dataset architecture

The current Empire dataset window does not clearly communicate what data is required to operate the page.

Redesign its presentation and underlying dataset management.

**The Empire page must be treated as ONE complete, indivisible dataset.**

It must not be distributed into independently selectable datasets because the page depends on the combined historical records.

The dataset must contain all required information for the Empire page to operate offline to the intended extent, including:

1. Historical timeline and date metadata.
2. Historical polity and territorial boundary data required for the map.
3. Heraldry and icon assets for all supported polities.
4. Heraldry variations associated with the different periods in the timeline.
5. Polity names and identification records.
6. Polity briefs and summaries.
7. Wikipedia URLs or equivalent source links for each polity.
8. Capital information and historical metadata where available.
9. Required local indexes and relationships connecting the historical records.
10. All supporting assets necessary to display the historical timeline and polity information without separately downloading individual components.

The dataset must be acquired and managed as one complete package.

Do not expose separate download checkboxes for heraldry, polity briefs, boundary records or individual historical periods.

Do not mark the Empire dataset complete until all required components have been acquired, validated and stored.

If a component is unavailable or cannot legally be redistributed, identify it and document the limitation rather than silently omitting it.

Wikipedia links must be stored locally as part of the records. The links themselves may require internet access; offline polity briefs and locally stored heraldry must remain available independently.

## 4.3 Empire dataset presentation

In the Empire page's dataset window, display one clear dataset entry:

**Empire – Complete Historical Polity Dataset**

Show:
- What the dataset contains.
- Number of polities where known.
- Historical coverage.
- Estimated total download size.
- Expected local storage requirements where known.
- Current download status.
- Last successful update.
- Local availability.

The download action must apply to the entire dataset.

## 4.4 Download progress

When the Empire dataset is downloaded, display a clear progress interface.

Include:
- Overall progress bar.
- Percentage completed.
- Total expected size.
- Downloaded bytes.
- Remaining bytes.
- Download speed.
- Estimated remaining time.
- Current acquisition or validation stage.
- Success or failure status.

Where the provider does not expose a reliable total, use an indeterminate progress indicator and clearly explain the status.

Do not display fabricated percentages or completion times.

After successful acquisition:
- Validate the complete dataset.
- Store it in the established persistent local cache.
- Make it available to the Empire page.
- Register it as one dataset in the Offline Data Manager.

## 4.5 Offline Data Manager integration

The complete Empire dataset must appear in its corresponding position in the Offline Data Manager.

It must appear as ONE selectable dataset entry.

The entry must report:
- Complete dataset size.
- Local storage size.
- Acquisition status.
- Last update.
- Whether the complete dataset is available locally.

Do not split the Empire dataset into individual polities, icons or historical periods.

The dataset must be independently manageable through the Offline Data Manager while preserving the requirement that its internal components remain one complete package.

## 4.6 Dataset window UI redesign

The current dataset windows contain too much dead space and place information in narrow columns on the right.

Improve the presentation.

Requirements:
- Use the available window width effectively.
- Avoid excessive empty space.
- Avoid unnecessarily narrow right-hand columns.
- Use readable dataset cards or full-width rows.
- Group related information logically.
- Make size, status and progress immediately understandable.
- Use clear labels rather than technical metadata as the primary interface.
- Preserve access to detailed technical information where necessary without overwhelming the normal interface.

Apply the same presentation principles to other dataset windows where appropriate.

Do not introduce unnecessary new windows or duplicate dataset-management interfaces.

---

# PART 5 – EMPIRE PAGE: HISTORICAL TIMELINE PROVIDER ERRORS

The following errors were reported in the Context 1.2.3.4 browser console.

They must be explicitly diagnosed and corrected.

## 5.1 Reported errors

```text
8787/api/empire/cliopatria-timeline:1
Failed to load resource: the server responded with a status of 502 (Bad Gateway)

app.js:3500
Dominant-polity timeline unavailable: Error:
Historical metadata provider returned HTTP 404

at getJSON (app.js:352:15)
at async loadEmpireTimelineBar (app.js:3490:14)

loadEmpireTimelineBar @ app.js:3500
```

## 5.2 Required diagnosis

Trace the complete request path.

Inspect:
- Browser request.
- Local `/api/empire/cliopatria-timeline` route.
- Server-side provider selection.
- Upstream historical metadata request.
- Response handling.
- Cache lookup.
- Fallback provider.
- Browser timeline rendering.

Determine why the local endpoint returns HTTP 502 while the upstream historical metadata provider returns HTTP 404.

Investigate:
- Incorrect or obsolete provider endpoint.
- Incorrect polity slug or resource identifier.
- Missing historical resource.
- Upstream service changes.
- Provider availability.
- Invalid response parsing.
- Incorrect fallback handling.
- Cache-key mismatch.
- Unexpected assumptions about historical coverage.

Do not assume that the 404 is simply a temporary outage.

## 5.3 Required correction

The Empire timeline must remain usable when an optional historical metadata provider is unavailable.

Implement appropriate:
- Provider-specific error handling.
- Retry and backoff.
- Persistent stale-cache preservation.
- Verified fallback data.
- Structured unavailable responses.
- Non-blocking UI behaviour.

An unavailable optional provider must not unnecessarily make the entire Empire timeline unavailable.

Do not blindly convert every 404 into a successful empty response.

Do not suppress errors without addressing the underlying cause.

Where historical data is genuinely unavailable, clearly indicate that limitation.

## 5.4 Validation

Test:
- Valid historical timeline request.
- Missing polity/resource.
- Upstream 404.
- Upstream 502.
- Timeout.
- Rate limiting.
- Stale-cache fallback.
- No-cache fallback.
- Repeated timeline navigation.
- Browser reload and persistence.

Confirm that the timeline and available polity information remain usable under provider failure.

---

# PART 6 – GLOBAL INFRASTRUCTURE DATA COVERAGE AND STREAMING

## 6.1 Reported defect

The Empire page currently displays only limited infrastructure information.

The user reports seeing energy infrastructure and port markers concentrated over Africa, without corresponding information across the other continents.

Investigate and correct this.

Do not assume the absence of markers means that infrastructure does not exist.

## 6.2 Required diagnosis

Inspect:
- Source geographic coverage.
- Global query generation.
- Bounding-box calculations.
- Pagination.
- Geographic filters.
- Category filters.
- Region partitioning.
- Data ingestion.
- Cache storage.
- Cache retrieval.
- Map rendering.
- Zoom-dependent visibility.
- Provider rate limits and errors.

Determine why the available information is concentrated over Africa and why other continents are not displaying corresponding records.

Establish whether the issue is:
- Missing acquisition.
- Incomplete geographic queries.
- Provider coverage.
- Incorrect filtering.
- Failed pagination.
- Cache persistence.
- Rendering or viewport logic.
- Incorrect loading-state handling.

Correct the actual cause.

## 6.3 Global geographic coverage

Ensure that the infrastructure acquisition and display architecture supports all relevant geographic regions, not just Africa.

Validate the relevant categories across:
- Africa.
- Europe.
- Asia.
- North America.
- South America.
- Oceania.

Do not invent features where the underlying source has no records.

Use appropriate regional source queries and pagination.

Respect provider limits and existing acquisition restrictions.

## 6.4 Streaming and loading states

When geographic information has not yet been delivered to the map, the interface should communicate that it is being loaded or streamed in.

Use clear statuses such as:
- Queued.
- Streaming.
- Processing.
- Available.
- Partially available.
- Unavailable.
- Failed – retry available.

While records are being retrieved for a region, show the appropriate streaming status.

Do not leave missing regions looking as though they have been fully loaded.

Do not display a permanent streaming indicator when acquisition has actually stopped or failed.

Show region- and category-specific progress where measurable.

If a source provides no reliable progress denominator, use an indeterminate loading indicator.

## 6.5 Data persistence

Preserve previously acquired valid records.

New regional data must be added without destroying unrelated cached records.

Avoid duplicate records.

Ensure that the map can retrieve cached records after:
- Panning.
- Zooming.
- Switching layers.
- Restarting the application.

Do not automatically reacquire disabled infrastructure.

Do not initiate an unapproved full-world download.

Use the Offline Data Manager and its new size-estimation/preflight functionality for larger acquisitions.

---

# PART 7 – SPACEPORT ICON AND CONTROLLING-ENTITY BADGES

## 7.1 Supplied asset

The user has attached a ZIP containing the approved default Spaceport icon.

Inspect the archive and integrate the exact supplied artwork.

Do not regenerate or approximate the icon.

## 7.2 Marker composition

Spaceport markers must use two visual components:

1. The supplied default Spaceport icon as the base marker.
2. A controlling-entity badge displayed over the base icon.

Examples:
- SpaceX-controlled spaceport: default Spaceport icon with verified SpaceX badge.
- NASA-controlled spaceport: default Spaceport icon with verified NASA badge.

The controlling entity's logo must not replace the default Spaceport icon.

This is the same general compositional principle used for Naval Assets:
- Vessel type icon plus national flag badge.
- Spaceport icon plus controlling-entity logo badge.

## 7.3 Entity identification

Use existing verified Wikidata/Commons enrichment and source records where permitted.

Distinguish:
- Owner.
- Operator.
- Controlling entity.

Do not automatically treat all three as interchangeable.

Use the controlling entity where that relationship is documented.

If no verified controlling-entity badge is available:
- Retain the default Spaceport icon.
- Do not display an invented logo.
- Preserve the entity information in the information panel.

## 7.4 Visual requirements

- Preserve the exact supplied base icon.
- Badge must be clearly visible.
- Badge must not obscure the base icon.
- Maintain consistent badge positioning and sizing.
- Preserve existing selection, pinning and clustering behaviour.
- Avoid duplicate markers.
- Do not create a separate marker for the badge.

---

# PART 8 – VALIDATION AND REGRESSION

Implement and validate all requested changes.

## 8.1 Automated tests

Run the established:
- Python syntax and compilation checks.
- Python unit and regression tests.
- JavaScript syntax checks.
- Node regression tests.
- Static analysis and type checks where established.
- Browser acceptance tests.

## 8.2 Naval Assets tests

Verify:
- Correct layer placement.
- Correct hierarchy.
- Correct icon-to-vessel mapping.
- Correct national flags.
- Vessel information panels.
- Home-port information.
- Documented formation membership.
- Strike Group Finder.
- Strike Group Tracker.
- Clustering.
- Pinning.
- Position timestamps.
- Unknown-data handling.

## 8.3 Offline Data Manager tests

Verify:
- Estimate Size button.
- Individual size estimates.
- Cumulative selected size.
- Shared-payload deduplication.
- Unknown size handling.
- Dynamic selection updates.
- Download preflight.
- Progress reporting.
- Cancellation.
- Persistence.

## 8.4 Empire tests

Verify:
- Polity-details button no longer overlaps map zoom controls.
- Complete dataset is represented as one item.
- Dataset includes all required historical components.
- Download and validation progress.
- Dataset appears correctly in Offline Data Manager.
- Offline data remains accessible.
- Timeline provider failure handling.
- Historical timeline navigation.
- Heraldry and polity details.

## 8.5 Global infrastructure tests

Verify:
- Data retrieval across all six geographic regions.
- Regional streaming indicators.
- Correct category filtering.
- Correct map rendering.
- Persistent cache behaviour.
- No duplicate records.
- No unapproved automatic full-world acquisition.

## 8.6 Spaceport tests

Verify:
- Exact default Spaceport icon.
- Correct controlling-entity badge.
- Correct base-icon/badge composition.
- Missing-logo fallback.
- Correct operator/controller distinctions.
- Selection and clustering.

## 8.7 Regression

All previously accepted functionality must remain operational, including:
- Aircraft tracking.
- Orbital tracking.
- Situation Map.
- Conflict Records.
- Terrestrial Events.
- Energy infrastructure.
- Communications infrastructure.
- Transport infrastructure.
- Existing port and spaceport records.
- Currency and other existing application pages.
- Empire timeline and historical map.
- Existing Offline Data Manager functions.

---

# PART 9 – BUILD AND DOCUMENTATION

Use the existing GitHub Actions workflow architecture.

Before pushing changes:
- Inspect the workflow triggers.
- Understand which workflows the push will initiate.
- Avoid unnecessary duplicate runs.

Use standard GitHub-hosted runners. Do not introduce paid runners or chargeable services without approval.

After implementation:

1. Review all changes.
2. Update the correction register.
3. Update acceptance criteria.
4. Update the changelog.
5. Update current-state documentation.
6. Update the handover.
7. Run Linux validation and browser tests.
8. Run Windows desktop build and lifecycle tests.
9. Diagnose failures and rerun necessary checks.
10. Generate the versioned Build 1.3 candidate.
11. Verify installer and portable package contents.
12. Test ZIP integrity and extraction.
13. Generate SHA-256 checksums.
14. Retain workflow evidence and artefacts.
15. Produce a comprehensive validation report.

Record:
- Exact source commit.
- Branch.
- Application version.
- Actions run IDs.
- Test results.
- Live-provider results.
- Artefact locations.
- Checksums.
- Untested requirements.
- Known limitations.
- User-acceptance status.

Do not merge into protected branches, publish, deploy or designate a final release without explicit approval.

---

# PART 10 – IMPLEMENTATION PRIORITIES

Use the following order to organise the work:

**Priority 1 – Baseline and defect diagnosis**
- Verify 1.2.3.4 baseline.
- Diagnose the Empire timeline 502/404 errors.
- Diagnose missing infrastructure coverage outside Africa.
- Inspect current dataset-manager architecture.

**Priority 2 – Offline Data Manager**
- Implement Estimate Size.
- Implement cumulative selected-dataset estimates.
- Improve size and download presentation.
- Implement accurate preflight and progress reporting.

**Priority 3 – Empire**
- Correct the polity-details button overlap.
- Create the single complete Empire dataset.
- Integrate dataset progress and local persistence.
- Improve the dataset window.
- Correct historical provider resilience.

**Priority 4 – Spaceports**
- Integrate the supplied default Spaceport icon.
- Add verified controlling-entity badges.
- Test marker rendering.

**Priority 5 – Naval Assets**
- Integrate the supplied naval icon catalogue.
- Implement the Naval Assets hierarchy.
- Implement national flag badges.
- Implement individual vessel records and panels.
- Implement documented formation relationships.
- Implement Strike Group Tracker and Finder.
- Implement appropriate map clustering.

**Priority 6 – Global infrastructure**
- Correct missing geographic coverage.
- Implement meaningful streaming statuses.
- Validate the six-continent sample.

**Priority 7 – Regression and candidate build**
- Run all required automated and browser tests.
- Run Windows build and lifecycle validation.
- Produce the Build 1.3 candidate.
- Update all documentation and evidence.

The ordering is a planning sequence, not permission to postpone an independent fix unnecessarily. Work may proceed in parallel where dependencies permit.

---

# FINAL DEVELOPMENT INSTRUCTIONS

Implement the approved Build 1.3 scope against the verified Context baseline.

Do not restart the application or duplicate existing functionality.

Do not introduce paid data providers, paid APIs or API-key dependencies.

Use the supplied icon assets exactly.

Do not fabricate missing geographic information, vessel positions, naval formations, nationalities, heraldry or controlling-entity relationships.

Distinguish verified functionality from partially implemented functionality, automated tests from live-provider checks, and development validation from user acceptance.

Preserve existing data and functionality.

Deliver a complete Build 1.3 development/validation candidate with versioned artefacts, checksums, test evidence and updated project documentation.

**No protected-branch merge, publication, deployment or final-release designation without explicit approval.**

---

## 10. Additional user amendment — map-layer validity, pipelines and terrestrial event positions (2027-01-02)

This amendment extends the Build 1.3 mandate without replacing earlier requirements.

### 10.1 Full map-layer diagnosis

- Inspect and test every enabled/available Situation Map layer, not only Conflict Records.
- Verify its source query, provider response handling, geometry conversion, cache persistence, visibility, clustering, zoom behaviour, icon mapping, selection interaction and provenance.
- Distinguish a layer that is enabled but has no cached data from a layer whose provider query, geometry or renderer is broken.
- Run fixture-backed coverage for every approved global infrastructure layer and bounded live regional samples. The six-continent global preflight must report per-layer feature counts where records are found.
- Do not infer global completeness from a successful sample. Report missing coverage and provider limitations.

### 10.2 Oil and gas pipeline layer

- Retrieve pipelines using documented OpenStreetMap tags across `substance`, `content`, `product`, `commodity`, `resource`, `pipeline` and `pipeline:type`, including supported lifecycle-tagged pipelines.
- Preserve actual LineString/MultiLineString geometry. Do not replace line geometry with point markers or polygon centroids.
- Green is reserved for explicitly documented operational status.
- Orange indicates documented out-of-service, damaged, disused, abandoned, decommissioned or under-construction status.
- Unknown or insufficiently documented status is neutral grey; never assume an asset is operational.
- Pipeline detail/provenance appears only when the user selects a line. Do not add permanent line labels or information clutter.
- Keep status, commodity, name, operator, source, licence and available source attributes in the selected record.

### 10.3 Terrestrial event geographic integrity

- Preserve original source coordinates for Point events.
- Do not calculate polygon or multipolygon marker positions by averaging all vertices.
- Derive a representative point inside the source geometry, respecting concavity, holes, multipolygon components and antimeridian-crossing geometries.
- Preserve and render the original source geometry; the representative point is only for marker placement and clustering.
- Add live EONET diagnostics that report positioning methods, unpositioned geometry-only events and densest geographic cells, to investigate the reported large West African cluster.
- If a source geometry cannot yield a defensible point, do not place a fabricated marker at (0,0) or another fallback coordinate.

### 10.4 Cross-layer zoom and icon reconciliation

- Terrestrial events, aircraft, orbital objects, naval assets and all infrastructure layers must use the same configured individual-icon zoom scale.
- Cluster icon size must use the common cluster scale.
- Preserve the existing class-specific icon art and class zoom behaviour; reconcile proportions rather than replacing icons or simplifying classifications.
- Validate at multiple zoom levels in Chromium and in the Windows candidate.

### 10.5 Acquisition limits and user control

- Restore bounded viewport acquisition for explicitly enabled layers, after restoring existing persistent caches.
- Disabled infrastructure layers must not be reacquired automatically.
- Keep the existing per-run tile/request ceiling and provider backoff.
- No implicit full-world infrastructure download. Global bulk acquisition remains subject to the existing preflight, size estimate, explicit user approval and disk-space safeguards.


---

# AMENDMENT – 2 JANUARY 2027: GLOBAL ACQUISITION, PIPELINE STATUS AND EVENT CLUSTERING

This amendment is part of the Build 1.3 mandate.

## A. Global infrastructure acquisition availability

- Enable user-initiated acquisition of selected global infrastructure extracts through the existing Geofabrik/OSM workflow.
- Remove the arbitrary **cumulative 9 GB selection ceiling**. A selection may exceed 9 GB when its individual packets are within the processing limit and disk preflight passes.
- Retain the **9 GB per-packet processing ceiling**; the whole-globe planner must descend the Geofabrik hierarchy into smaller non-overlapping child extracts when a parent packet exceeds that ceiling.
- Retain published-size measurement, source checksum revalidation, explicit user confirmation, the 50-extract selection batch limit, parent/child overlap rejection, sequential processing, pause/resume, cache preservation and disk-space checks.
- Disk preflight must account for three times the largest sequential packet plus 5 GiB processing headroom, not require the entire cumulative network payload to coexist on disk. Recheck before each packet. Final SQLite/index growth remains unmeasured and must be disclosed.
- Enabling the capability does not authorise this development session or application startup to begin a global download. No bulk acquisition may start without the user's explicit in-app confirmation.

## B. Pipeline importer and map status

- Preserve OSM tags both in the nested provenance object and as top-level feature properties used by map detail and style expressions.
- Normalize documented pipeline lifecycle/operational status into `asset_status`.
- Explicitly operational pipelines render green; out-of-service, damaged, disused, abandoned, proposed, planned or under-construction pipelines render orange; undocumented status remains neutral.
- Preserve actual LineString/MultiLineString geometry. Pipeline details remain selection-triggered, not permanent line labels.
- Do not infer operational status from the mere existence of a pipeline record.

## C. Terrestrial event clusters

- Keep source-faithful event positions: Point/MultiPoint use source coordinates; Polygon/MultiPolygon markers must be interior to their source geometry; line representatives must be derived from their source path.
- Preserve original event geometry and position-method provenance.
- Tighten terrestrial event cluster radius to reduce misleading offshore centroids for geographically broad clusters. Orbital clustering retains its existing radius.
- Live validation must report densest geographic cells and repeated exact coordinates so unusually concentrated event positions can be investigated against the source records.
