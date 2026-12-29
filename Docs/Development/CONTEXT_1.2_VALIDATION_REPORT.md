# Context 1.2 — Validation and Build Report

**Date:** 29 December 2026  
**Application source commit:** `a3124c8bba89e8d36b297250e1a4c059e8747fa9`  
**Development branch:** `context-1.2-dev`  
**Overall automated validation:** Passed  
**Windows installer and portable build:** Passed  
**User acceptance:** Pending  
**Release approval:** Not granted

## 1. Data-download boundary

The user authorised development of Context 1.2 but explicitly did not authorise a large global data download. This build:

- Does not contain a global feature dataset.
- Does not start a full-world or bulk acquisition.
- Keeps the global acquisition start endpoint fail-closed.
- Includes metadata preflight and bounded sample measurement only.
- Does not imply approval for a future full acquisition.

No full-world data acquisition was started during implementation or validation.

## 2. Global preflight measurements

A bounded sample preflight completed successfully in validation run [52543377735](https://github.com/Lord-Retrospect/Context/actions/runs/52543377735):

- Regions: Kampala, Rotterdam, Houston and Cape Canaveral.
- Successful regions: 4 of 4.
- Converted/stored features: 885.
- Combined Overpass sample responses: 1,111,591 bytes (approximately 1.06 MiB).
- Temporary SQLite/RTree sample databases: 1,265,664 bytes (approximately 1.21 MiB).
- No sample response was reported truncated.
- No full-world data was requested or downloaded.

**Confidence: low.** These are four small regional samples, not a statistically representative global survey. Tag counts overlap; the sample JSON is uncompressed; source coverage and object density vary substantially by region. These measurements do not establish the full-world download size, final database size, or required storage. The app's preflight must report uncertainty and require separate user approval before any large acquisition.

## 3. Automated application validation

Validation run [52557594866](https://github.com/Lord-Retrospect/Context/actions/runs/52557594866) completed successfully on the application source commit above.

| Check | Result |
|---|---|
| Python syntax compilation | Passed |
| JavaScript syntax checks | Passed |
| Python unit and regression suite | Passed |
| Node classification, clustering and source regression suite | Passed |
| Chromium browser acceptance | Passed |
| Microsoft Edge browser acceptance | Passed |
| Map icon atlas registration | 53 icons registered |
| Composite event clustering | Passed; 24 test features |
| Composite orbital clustering | Passed; 24 test features |
| Conflict clustering | Passed; 12 test features |
| Zoom/browser screenshots | Captured at zoom 2, 6, 10 and 14 |
| Browser page errors | None reported |

The browser acceptance includes the Empire workspace initialisation and timeline interaction using controlled map tile fixtures. It verifies the map's UI behaviour, not successful retrieval of live OpenHistoricalMap vector tiles.

Validation package:
- Artifact: `Context-1.2-validation-266`
- Artifact ID: `18160322555`
- ZIP: 147 files, 7,019,536 bytes
- ZIP SHA-256: `1fb2abc93812311368f2f7f582435faf5500ca83949d2e69f705ac3e5e02e7fc`

## 4. Live provider checks

These are timestamped availability snapshots, not guarantees of continuing provider availability or complete geographic coverage.

### OpenStreetMap / Overpass

- Live request: HTTP 200.
- Returned elements: 266.
- Category counts: airports 8; ports 2; land border crossings 11; gas pipelines 133; energy storage 103; data centres 9.
- No bulk download was started.

This verifies that the tested selectors returned records in the bounded live query. It does not establish worldwide completeness.

### Aircraft — ADS-B.lol

- Live 250 NM point query: HTTP 200.
- Returned aircraft in the tested area: 508.
- Exact registration query: HTTP 200; one live observation returned.
- Tested registration: `G-RUKB`.
- The provider's 250 NM maximum is respected.
- The app's own 400-request daily budget and user-triggered query behaviour are covered by automated regression tests; the live smoke test does not consume the app's persisted user budget.

### Spaceport logo metadata — Wikidata / Wikimedia Commons

- NASA (`Q23548`): verified public-domain logo and attribution.
- European Space Agency (`Q42262`): verified public-domain logo and attribution.
- No bulk download was started.

### OpenHistoricalMap — Empire

- Bounded Overpass query: 121 empire/subordinate candidate relations returned.
- OpenHistoricalMap TileJSON endpoint: HTTP 403 from the GitHub-hosted runner.
- Terrain tile endpoint: HTTP 403 from the GitHub-hosted runner.
- Provider result: **partial**.

The Empire UI and timeline passed browser acceptance using controlled local fixtures. Live vector-tile rendering and terrain delivery could not be verified from the hosted runner. This remains an explicit limitation for user testing; the 403 result should not be interpreted as proof that the endpoints are inaccessible from the user's network.

## 5. Windows build and lifecycle validation

Windows build run [52557594918](https://github.com/Lord-Retrospect/Context/actions/runs/52557594918) completed successfully on application source commit `a3124c8bba89e8d36b297250e1a4c059e8747fa9`.

Verified by GitHub Actions on a Windows runner:
- Windows x64 NSIS installer built.
- Portable browser ZIP built with bundled console-enabled server and `START.bat`.
- Portable ZIP extracted; bundled server launched; Context 1.2 health endpoint and portable data path verified; server stopped when its console process tree was closed.
- Context 1.1.1 baseline installed, launched and closed.
- In-place upgrade to Context 1.2 preserved the app-data sentinel, SQLite marker and WebView2 profile sentinel.
- Version-independent Context shortcut and target verified.
- Context 1.2 health endpoint verified.
- Owned-server shutdown and unrelated-process preservation checks passed.
- Upgrade uninstall, clean installation, clean launch and uninstall passed.
- Installer and portable package ZIP integrity checks passed.

Windows artifact:
- Artifact: `Context-1.2-Windows-desktop-231`
- Artifact ID: `18161310281`
- Artifact size: 75,159,132 bytes (approximately 71.7 MiB).
- Outer artifact SHA-256: `0c4aacb46383f1994dd88eb4a49c13601ea08d8be8fa59df922c86d1355a8192`

Contained package checksums:
- `Context_1.2.0_x64-setup.exe`: `c95825a46d6596e2ee4f9c41c320cd57f403ce399424e9bef6b1dd2ac5ab0be9`
- `Context-1.2-Portable.zip`: `694e8e44e57d3f927ed2da081fae761cfb570b7ea4861cc089e897dc78c629f5`
- `Context-1.2-Windows-x64.zip`: `48abade3e4945ec2430ac71bb67c6bc5004a3a801fb8816a86a676b41bc5f902`

The outer artifact and both nested ZIPs were downloaded into the working environment and passed ZIP integrity checks. The three contained SHA-256 entries were independently recomputed and matched. The portable package reports version `1.2`, contains `START.bat` and the bundled server executable, and states that no global dataset is included.

## 6. Outstanding limitations and user acceptance

- Live OpenHistoricalMap vector-tile and terrain access remains unverified because the hosted runner received HTTP 403.
- The four-region preflight sample is low confidence and cannot predict the global download size.
- No full global dataset has been acquired, and no final storage estimate is claimed.
- Open data completeness remains dependent on source coverage and tagging.
- The user must test the Windows installer and portable package on their own machine and report any functional defects.
- User acceptance is pending. This is a development validation candidate, not a final release.

## 7. Release authority

Do not merge to `main`, publish a release, deploy, or designate this candidate as final without separate explicit user approval. A large global data download requires its own explicit approval after the user reviews the measured preflight and storage requirements.
