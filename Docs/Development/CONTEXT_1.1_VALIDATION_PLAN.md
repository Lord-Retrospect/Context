# Context 1.1 — validation plan and recorded results

## Automated source checks

- Python syntax compilation — **passed**.
- Existing Python unit/regression suite, including provider resilience — **passed**.
- Node classification, aircraft, event composite, infrastructure, desktop packaging and profile-transfer assertions — **passed**.
- JavaScript syntax checks for app and local map/satellite modules — **passed**.
- Required-file and exact version-label checks — **passed**.
- Run: `52454805342`, source commit `26c7033b4c53c219917039addbb989f2e0c0c661`.

## Browser checks

- Chromium acceptance — **passed**.
- Microsoft Edge acceptance — **passed**.
- Map initialisation and approved icon atlas registration — **passed**.
- Infrastructure layer presence and map startup — **passed**.
- Aircraft viewport planner tested against a local viewport and a global viewport; global planner generated more than 100 tiles and all tested viewport corners were within the per-request provider radius — **passed**.
- Cluster sources and zoom screenshots at zoom 2, 6, 10 and 14 captured in both browsers — **passed**.
- Browser evidence is in validation artifact `18117495082`.

The browser suite uses controlled fixtures for map styles and synthetic cluster points. It is not a live global map coverage test and does not establish real-world completeness for each event or infrastructure layer.

## Live provider checks

### Latest validation run — 29 December 2026

Run `52453610860`:
- Overpass HTTP 200 in 1.40 seconds; 266 returned elements across the representative test boxes.
- OurAirports public-domain CSV: live; 52 records in the London Heathrow test bounding box; Heathrow present.

A preceding run (`52451798507`) could not reach Overpass because the hosted runner reported `[Errno 101] Network is unreachable`. The later run recovered. The network failure was not treated as an empty dataset response.

### Earlier successful Overpass smoke test

Run `52451265170`:
- Overpass HTTP 200; response in 1.39 seconds; 266 returned elements across the representative test boxes.
- Airports (Uganda box): 8.
- Ports (Kenya coast box): 2.
- Border crossings (Uganda box): 11.
- Gas pipelines (Germany box): 133.
- Energy storage (Germany box): 103.
- Submarine cables (Mozambique Channel box): 0.
- Cable landing stations (Mozambique Channel box): 0.
- Internet exchanges (Nairobi box): 0.
- Data centres (Germany box): 9.
- OurAirports: live, 52 records in London-area box, public-domain licence.

Run `52451699367` also recorded a successful live-provider step. These checks are availability snapshots, not proof of global completeness or ongoing endpoint availability. ADS-B.lol live retrieval was not part of these runs.

## Windows desktop checks

Run `52451265184`, Windows hosted runner:
- PyInstaller sidecar build and Tauri/Rust compilation — **passed**.
- NSIS installer generation — **passed**.
- Silent install and desktop shortcut creation — **passed**.
- Installed app launch and Context 1.1 local health endpoint — **passed**.
- Stable loopback port and single-instance/lifecycle checks — **passed**.
- Authenticated graceful close and owned sidecar shutdown — **passed**.
- A conflicting saved port was rejected; the unrelated service occupying that port remained running — **passed**.
- Uninstaller and shortcut removal — **passed**.
- Artifact `18114414738` contains the installer, executable, Windows package ZIP, validation report and SHA256SUMS file.

This is hosted Windows-runner evidence. User testing on the target Windows PC and existing WebView2 profile remains outstanding.

## Artefact verification

### Linux source validation ZIP

- Artifact: `18115589276`, `Context-1.1-validation-171`.
- Source commit: `26c7033b4c53c219917039addbb989f2e0c0c661`.
- Archive: 139 files, 6,977,692 bytes.
- SHA-256: `757622b34488e3bfc7947eae67f26abb702ad193036fe6fc106c11027fd44e3d`.
- Downloaded artifact SHA file matched; ZIP integrity passed.

### Windows desktop artefacts

- Artifact: `18114414738`, `Context-1.1-Windows-desktop-94`, 47,353,772 bytes.
- Artifact ZIP digest: `9a8dc82eae69dd0184290facab2d214cfe253810401feb2df252d4976846df8e`.
- Installer: `Context 1.1_1.1.0_x64-setup.exe`, SHA-256 `d9e36635689b31eea137bce878260ced589c75db5c3d6f787bb2ea09c1722f66`.
- Executable: `Context-1.1.exe`, SHA-256 `b6c57d433256e0ac8d7f3b364c0c755c2444d1efadf9a63218c966721022447d`.
- Windows package: `Context-1.1-Windows-x64.zip`, SHA-256 `0c2aead4dce1ec58754fafd64f6a0e2e6444677b0666fbfba99a6107b4dfb837`.
- The downloaded artifact's checksum file matched all three files; the inner ZIP passed integrity testing.

## Reporting boundaries and remaining user tests

Automated, browser, live-provider and packaged-desktop results are recorded separately. Do not infer user acceptance from green workflows.

The following still require user testing:
- Real-world map usability, marker appearance and layout on the user's display.
- Natural-event composite selection and individual record inspection using live event data.
- Aircraft live data availability, F-5/KC-135 identification and country flags with current feed records.
- Infrastructure coverage and popup metadata in the user's target regions, particularly submarine cables, landing stations and IXPs.
- Browser-to-desktop profile export/import using the user's existing browser profile.
- Installer behaviour and persistence on the user's own Windows installation.

User acceptance: **pending**. Release approval: **not granted**.