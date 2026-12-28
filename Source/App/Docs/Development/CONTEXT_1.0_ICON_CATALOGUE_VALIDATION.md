# Context 1.0 icon catalogue candidate: validation (28 December 2026)

Earlier build reports describe the previous icon atlas and are kept as history.

## Executed, passed
- `node --check app.js`.
- Python tests (pytest, 22 tests): passed on the baseline before changes and on the candidate.
- Node: clustering, regressions, terrestrial classification, satellite OMM.
- `context_090_browser_acceptance.mjs` and `context_100_browser_acceptance.py` in headless Chromium with mocked map style and data (the Python script was run with the sandbox's browser and screenshot paths).
- Headless render of synthetic records through the app's own marker pipeline: 28 of 28 cluster groups populated and rendered, individual markers rendered, no page errors.
- One cluster click opened the cluster list with its 5 records.
- Atlas size and non-empty cells; server health; ZIP integrity and clean extraction.

## Not performed
- Live data providers and real basemap tiles.
- Microsoft Edge or Windows `START.bat`.
- A real display; small-icon legibility needs the user's own visual check.

## Test changes
Tests that pinned the old atlas size, image size, cluster scale, spacecraft-to-unknown mapping and "Cargo / Transport" label were updated to the approved behaviour.

## Known limitations
- Satellite modifier symbols are small at map size; the atom is hardest to read.
- Fighter and general military icons look very similar.
- Earth Observation satellites display as Weather (existing classification).
