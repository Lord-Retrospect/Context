# Context 0.9.1 — build report

## Source baseline
GitHub branch: `context-0.9.1-dev`

GitHub branch head at package preparation: `a5d1fcabb45fc1525556e2420bf5c4604267fd82`

Base release package: Context 0.9.0, built from the previously validated release candidate.

## Changes included
- Removed Marine Energy from active layer taxonomy; saved layer state is disabled without deleting caches/imports.
- Restricted pipeline queries to gas/natural gas and added green/orange/neutral operational status styling.
- Added underwater submarine-cable selectors and gold line styling.
- Added route, owner, operator, stored resource, feedstock, source and licence details where available.
- Excluded generic unclassified storage tanks.
- Corrected internet exchange, seaport and border-crossing selectors.
- Added point clustering and click-to-expand; lines and polygons remain separate selectable geometry layers.
- Increased infrastructure icon zoom stops to at least 1.3x.
- Reduced infrastructure worker concurrency to one.
- Preserved imported dataset provenance in feature properties.
- Corrected server, launcher and browser acceptance version identity to 0.9.1.

## Local validation
- Local Python regression discovery: 16 tests passed across the inherited 0.8.6 suite, 0.9.0 suite and new 0.9.1 acceptance suite.
- `node --check` passed for `app.js` and the browser acceptance script.
- `py_compile` passed for `server.py` and all packaged Python test scripts.
- JavaScript syntax checks for `app.js` and browser acceptance script: passed.
- Python byte-compilation for server and test scripts: passed.
- Server `/api/health` returned version 0.9.1.
- Extracted package smoke: server launch, health endpoint, storage-resource import, merge/update, retrieval and pipeline line-only geometry validation passed.
- ZIP integrity, clean extraction, required-file checks, exclusion of local data/database files and SHA-256 verification passed.
- Chromium browser acceptance: blocked by environment policy (`net::ERR_BLOCKED_BY_ADMINISTRATOR` on loopback navigation); not passed.
- Edge browser acceptance: not run; Microsoft Edge is not installed in this environment.
- Live infrastructure provider smoke test attempted once; blocked before connection by DNS resolution failure (`Temporary failure in name resolution`). No live-provider success is claimed.
- Package integrity, extracted launch and local import checks: to be recorded after packaging.

## GitHub Actions blocker
Repeated workflow attempts (including a manual rerun) terminated before runner assignment, with `runner_id=0` and no steps. The package job was skipped. The connector does not expose the underlying GitHub failure annotation, so monthly allocation exhaustion remains a plausible but unconfirmed explanation.

## Candidate artifact
- `Context-0.9.1.zip` created and verified locally.
- SHA-256: `a13cd77e8ab97eb199a800622a2488f271706b08687418d61f0a0c02fdb5a4bb`.
- 53 archive entries; root folder `Context_0.9.1/`.

## Candidate provenance and limitations
This offline candidate is assembled from the previously validated 0.9.0 distributable plus the reviewed 0.9.1 changes reproduced locally from the GitHub commit history. It is not a byte-for-byte checkout of the GitHub branch; source file blob hashes differ from the branch. Treat it as a validation candidate, not an approved release.

Main remains unchanged. No merge, deployment or release has occurred.
