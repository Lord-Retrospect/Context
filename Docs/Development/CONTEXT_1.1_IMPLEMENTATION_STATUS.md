# Context 1.1 — implementation status

**Status:** Development candidate built; automated validation and Windows installer smoke tests passed. User acceptance is pending.  
**Repository:** `Lord-Retrospect/Context` (public)  
**Development branch:** `context-1.1-dev`  
**Stable baseline:** Context 1.0, release `v1.0`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`.  
**Protected branch:** `main` remains at the 1.0 baseline and has not been modified.

## Source recovery and baseline

- Baseline archive: `Source/Releases/Context-1.0.zip`, 6,971,576 bytes.
- Baseline SHA-256: `fed0b50a6d3d54ad93195bb062ace952679b995c1b327c8937e078cecb909172`.
- Retrieval workflow run `52387225118`: success; verified-source artifact `18086634185`.
- Bootstrap workflow run `52387673886`: success; source extracted into `Source/App`; baseline inventory recorded.
- Application source changes are incremental from the verified 1.0 archive. Latest application-source change in this iteration: `6837b84b54cd90271b6279412350d06c099ba7af`.

## Implemented areas

- Energy, communications and transport infrastructure hierarchy; transmission lines excluded.
- OSM ODbL attribution and provider metadata; OurAirports public-domain supplement; PeeringDB and ADS-B.fi excluded.
- Pipeline/submarine cable metadata, route geometry handling, source-provided connection evidence and status styling.
- Aircraft viewport tiling/cache planner, visible-map query scope, F-5 fighter and KC-135/K35R/K35E aerial-refuelling classification, confidence metadata and explicit operating-country flags.
- Terrestrial natural-event composite clustering and separate conflict/manmade records.
- Currency chart axis spacing, dropdown ordering, map defaults and native/local label default.
- Browser-to-desktop profile export/import code.
- Tauri 2 Windows desktop shell, Python sidecar, stable loopback origin, single-instance guard, authenticated graceful shutdown, diagnostics, NSIS installer/uninstaller and desktop shortcut.
- Existing browser-launched application path retained.

## Automated validation evidence

**Linux/browser validation:** latest workflow run `52454805342`, conclusion success, source branch commit `26c7033b4c53c219917039addbb989f2e0c0c661`.

- Python syntax compilation: passed.
- JavaScript syntax validation: passed.
- Python unit/regression suite: passed.
- Node classification, infrastructure, clustering, desktop and UI regression tests: passed.
- Chromium browser acceptance: passed.
- Microsoft Edge browser acceptance: passed.
- Live OSM provider smoke test in this run: Overpass HTTP 200 in 1.40 seconds, 266 elements in the selected sample boxes; OurAirports live, 52 records including Heathrow. An earlier run `52451798507` had a transient hosted-runner network failure; the later run recovered.
- Package: 139 files, 6,977,692 bytes; ZIP integrity passed.
- Package SHA-256: `757622b34488e3bfc7947eae67f26abb702ad193036fe6fc106c11027fd44e3d`.
- Validation artifact: `18115589276`, `Context-1.1-validation-171`.

**Earlier live-provider evidence:** run `52451265170` returned Overpass HTTP 200 with 266 elements in representative test areas; OurAirports returned 52 public-domain records. Run `52451699367` also recorded a successful live-provider step. Live availability is intermittent and geographic coverage is incomplete; the latest run's network failure is not represented as a provider success.

## Windows desktop build and lifecycle evidence

Workflow run `52451265184`, conclusion success, source commit `49658b97363500ca752fbebb7e350823ca38197a` (includes the latest application source commit `6837b84b`).

- PyInstaller server sidecar and Tauri/Rust executable build: passed.
- NSIS installer build: passed.
- Installer, desktop shortcut, app launch and local Context 1.1 health check: passed.
- Graceful close and owned-server shutdown: passed.
- Saved-port conflict handling and unrelated-process preservation: passed.
- Uninstaller and shortcut removal: passed.
- Windows artifact: `18114414738`, `Context-1.1-Windows-desktop-94`, 47,353,772 bytes.
- Artifact ZIP digest: `9a8dc82eae69dd0184290facab2d214cfe253810401feb2df252d4976846df8e`.

Downloaded artifact verification:
- NSIS installer `Context 1.1_1.1.0_x64-setup.exe`, 16,927,060 bytes; SHA-256 `d9e36635689b31eea137bce878260ced589c75db5c3d6f787bb2ea09c1722f66`.
- Executable `Context-1.1.exe`, 14,627,328 bytes; SHA-256 `b6c57d433256e0ac8d7f3b364c0c755c2444d1efadf9a63218c966721022447d`.
- Windows package `Context-1.1-Windows-x64.zip`, 23,694,606 bytes; SHA-256 `0c2aead4dce1ec58754fafd64f6a0e2e6444677b0666fbfba99a6107b4dfb837`.
- All three checksums matched the downloaded artifact's `SHA256SUMS.txt`; the Windows ZIP passed integrity testing.

## Known limitations and unverified items

1. ADS-B.lol is volunteer-receiver data and subject to provider coverage and request limits. No global tail-number registry is integrated; lookup is limited to records returned for the current visible map bounds.
2. Aircraft live-provider retrieval was not exercised in the current Actions validation run.
3. OSM infrastructure coverage is uneven. In the live sample, submarine cables, cable landing stations and IXPs returned zero matching records in the selected test boxes. This is a sample result, not proof of absence.
4. GEM and IEA GIS remain unintegrated candidates pending dataset-specific licence and coverage review. The GEM solar tracker has mixed licence rows; CC BY-NC records must not be redistributed.
5. Browser-to-desktop profile export/import is covered by source-level regression assertions, not a complete end-to-end migration on the user's existing browser profile.
6. Hosted Windows lifecycle tests do not replace testing on the user's own Windows installation and existing WebView2 profile.
7. Full real-world event composite behaviour, infrastructure coverage, aircraft classifications/flags and map usability require user acceptance.

## Release authority

This is a **development/validation candidate**, not an approved final release. User acceptance has not started. No merge to `main`, GitHub Release publication, deployment or final-release designation is authorised.