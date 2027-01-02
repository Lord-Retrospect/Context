# Context 1.3 validation report — review of 2027-01-02

Validated source commit: `4adeaac080b8889b29b1fd234e2eca1870a48ef4` on `context-1.3-dev`.
GitHub Actions run: 53256001344. Not a release; no merge, publication or deployment.

## Passed

- Linux: Python and JavaScript syntax, Python unit/regression tests, Node regression tests, Chromium browser acceptance.
- Windows: installer and portable build, package checks and checksums, portable launch, upgrade over 1.2.1 with seeded data, uninstall, clean reinstall.
- Live: NASA EONET (500 events, all positioned), Cliopatria timeline (451 segments), boundary snapshots for 1000 and 2024, six-continent OpenStreetMap sample.
- Artefacts: `Context-1.3-Windows-desktop-35` (112 MB, includes SHA256SUMS.txt) and `context-13-evidence-35`.

## Live checks that did NOT pass

The live step has `continue-on-error`, so the job shows green although the step exited 1.

- Unavailable Overpass samples: Moscow energy pipelines, Houston oil and gas pipelines, St Petersburg seaports. **Live pipeline display is therefore unverified.**
- Empire OpenHistoricalMap vector tiles: HTTP 403 from the runner (smoke status `partial`).
- U.S. Naval Vessel Register page: certificate verification failed from the runner.
- Estimate Size: commodities and orbital sources refuse the metadata request (HTTP 403).

## Fixed during this review

- Invalid MapLibre zoom expressions meant naval flags, naval formation cluster circles, asset flags and the spaceport controller badge layers were never created.
- The screen no longer blocked a single packet over 9 GB (the server still did).
- Stale regression assertions. Browser acceptance: isolated from live Wikidata spaceports, waits for cached rows, and wait limits raised to 60 s for hosted runners. Assertions were not weakened; the longer limits mean layer load time is not being tested.

## Mandate audit: gaps remaining

1. Naval data: the built-in catalogue is three historical U.S. vessels and one 2015 formation, none with a position. Out of the box the map shows no naval assets, flags or clusters; these need a verified JSON import. Raw CSV/GeoParquet ingestion is absent.
2. Empire package: a complete live acquisition has never been run. Total bytes, remaining bytes and ETA are reported as unavailable.
3. Offline Data Manager lists "Historical Empire details" and "Historical Empire map tiles" besides the Empire package; the mandate asks for one Empire entry.
4. Spaceport controller badge needs an OSM `controller:wikidata` value; the Wikidata supplement supplies only operator and owner, so badges will be rare. Not verified live.
5. Extracted/import size estimates are unknown.
6. On hosted runners a newly enabled layer can take more than 8 s to appear. Cause not profiled; the loader awaits the server query and cache status before serving the next queued layer.
7. User acceptance testing has not been performed.
