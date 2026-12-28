# Context 1.1 — correction register and acceptance criteria

**Status:** Requirements registered; implementation not yet validated.  
**Development branch:** `context-1.1-dev`  
**Source baseline:** Context 1.0 release archive, SHA-256 `fed0b50a6d3d54ad93195bb062ace952679b995c1b327c8937e078cecb909172`.

| ID | Scope / defect | Acceptance criteria | Evidence required |
|---|---|---|---|
| BASE-01 | Preserve Context 1.0 source, approved artwork, architecture and local data | No destructive migration/reset; existing features, pins, caches, settings and user data retained. | Diff review; migration/regression tests. |
| INF-01 | Restore Ports layers | Airports (including airfields), seaports (including major harbours), land border crossings. No transport transmission lines. | Layer UI, OSM tag fixtures, live-source sample, popups, toggle and cache tests. |
| INF-02 | Energy classification | Renewable: solar, wind, hydro, bioenergy, geothermal. Non-renewable: oil, gas, coal, nuclear. Transfer/support: pipelines, refineries, substations, LNG terminals, storage facilities. Storage labels include resource type only when supplied. | Fixture tests for every subtype; unknown resource/status remains unknown. |
| INF-03 | Communications infrastructure | Data centres, IXPs, telecom/mobile towers, submarine fibre cables and landing stations. Do not substitute BGP/AS relationships for physical assets. | Layer and geometry tests; source metadata and coverage status. |
| INF-04 | Linear infrastructure geometry and status | Render source route geometry; never fabricate straight-line paths. Submarine cables purple. Operational pipelines green; decommissioned/inactive/under-construction orange; unknown neutral. | GeoJSON LineString/MultiLineString tests; legend and status fixtures. |
| INF-05 | Infrastructure detail panels | Cable and pipeline popups show only sourced metadata; distinguish owner/operator/consortium/users; confirmed vs inferred connections explicit. Generic asset popups include verified source fields only. | Field-level provenance tests and missing-field cases. |
| INF-06 | Source and cache integrity | Free/open sources only, no mandatory keys/accounts/subscriptions. Preserve cache and existing imported data; bounded viewport acquisition; report coverage, source date, failures, payload and cache reuse. | Live-provider checks, cache migration and sync diagnostics. |
| EVT-01 | Composite terrestrial-event clusters | Nearby independently clustered terrestrial categories can form a composite multi-icon cluster; selection exposes every represented category and individual records. At closer zoom categories separate. | Earthquake+flood, cyclone+heat, drought+temperature, zoom, selection, data preservation and toggle tests. |
| EVT-02 | Event record preservation | Composite presentation does not merge, duplicate, delete or rewrite underlying records, coordinates, timestamps, IDs or source references. | Stable-ID and payload equality tests. |
| AIR-01 | Remove fixed 250 NM viewport sampling limitation | Query tiles cover the complete visible bounds with overlap, bounded to provider-supported query radius; pan/zoom schedules missing tiles; cache reused. No fixed 250 NM radius around the map centre as the whole coverage plan. | Planner tests at local, regional, continental and global bounds; request budget/partial coverage tests. |
| AIR-02 | Aircraft classification audit | Use registration, ICAO type, model and description evidence. Confirmed F-5 fighter maps to fighter icon; Stratotanker maps to aerial refuelling role and the existing taxonomy; unknown remains Unknown, not Special Mission by default. | Type/model fixtures and provenance. |
| AIR-03 | Aircraft selection details | Selecting a tail number displays registration, manufacturer, model/type, ICAO designator, role, operator, operating country, registration country, classification, source and retrieval date where available. | UI and data fixture tests. |
| AIR-04 | Operating-country flags | Flag represents verified operator/armed-force operating country, not automatically registration country. Show registration jurisdiction separately. Unknown country gets no arbitrary flag. | Civil/military/conflicting/unknown country tests. |
| AIR-05 | Aircraft provider resilience | Cache lookups; respect provider daily limits and Retry-After; distinguish live, cached, empty, partial and failed coverage. Do not suppress aircraft because metadata lookup fails. | Request-budget, cooldown, stale-cache and failure tests. |
| UI-01 | Menu ordering | Order measurable duration/range/distance options shortest-to-longest; otherwise use clear logical hierarchy. | Static order assertions. |
| CUR-01 | Currency chart spacing | Increase bottom spacing between X-axis labels/ticks and TIME title; preserve data, scaling, interactions and visual style. | SVG geometry assertions and responsive browser screenshots. |
| DESK-01 | Standalone Windows desktop app | Dedicated window without browser chrome; standard resize/minimise/maximise/close. | Windows Actions build and packaged smoke tests. |
| DESK-02 | Managed local server lifecycle | Silently start existing local server, wait for health, stop only the child process started by the app; don't terminate unrelated servers. | Process lifecycle tests; occupied port and startup-failure tests. |
| DESK-03 | Desktop reliability | Single instance, startup/termination diagnostics, no orphan process, preserve browser launch for development. | Windows integration tests and manual user acceptance. |
| DESK-04 | Installer and dependencies | Windows executable, installer/uninstaller and desktop shortcut; document WebView2/runtime prerequisites. | Windows installer build, extraction/install/uninstall smoke test. |
| VER-01 | Exact version identity | Exact `Context 1.1` identity in title, UI, health endpoint, metadata, manifest and archive. | Cross-file static assertions and API health test. |
| VAL-01 | Automated validation | Syntax, lint/static checks, unit/integration/regression, browser, provider smoke, data integrity, packaging and health checks. | Actions run IDs, logs, results and retained evidence. |
| VAL-02 | User acceptance | Build is clearly labelled validation candidate; user independently tests. | Explicit user confirmation; not inferred from CI. |
| REL-01 | Candidate artefacts | Versioned ZIP/installer, SHA-256, manifest and validation report retained on development branch/Actions artefacts. | ZIP integrity, clean extraction, hash verification. |

## Known baseline defects confirmed by source inspection
- Backend `load_aircraft` clamps query radius to 250 NM.
- Browser aircraft planner uses a fixed 3×3 / 2×2 / 1×1 sampling grid based on zoom, then sends 250 NM queries. It does not guarantee coverage of all visible bounds.
- Military aircraft classifier defaults all unmatched military aircraft to `aircraftMilitaryOther`, causing unverified types to be assigned the special-mission/other icon.
- 1.0 deliberately disabled infrastructure UI/acquisition. Dormant infrastructure renderer and server query functions remain in the source; they require a controlled reactivation and regression review.
- The market chart places X tick labels at plot-bottom + 91 and the TIME title at SVG height - 8; current spacing is limited.
- Current event clusters use separate MapLibre sources per event category, so different categories cannot form a single cross-category cluster.

## Implementation sequencing
1. Preserve baseline and inspect all dormant infrastructure functions, cache and tests.
2. Complete dataset-level licensing/source review; reject inadmissible sources.
3. Correct aircraft viewport planning and provider budget semantics.
4. Correct aircraft metadata classification and country attribution.
5. Reactivate infrastructure layers with verified source mappings and geometry.
6. Implement terrestrial composite clustering without modifying source records.
7. Correct currency chart spacing and menu ordering.
8. Add Windows desktop shell and managed server process.
9. Run full GitHub Actions validation; fix failures and rerun.
10. Package validation candidate, checksum, manifest, reports and user handover.

A requirement is not considered complete merely because its UI or code exists. Each must have the evidence listed above or be explicitly recorded as blocked/partially implemented.
