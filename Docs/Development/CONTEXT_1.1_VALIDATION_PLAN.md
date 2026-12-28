# Context 1.1 — validation plan

## Automated source checks

- Python syntax compilation.
- Existing Python unit/regression suite, including provider resilience.
- Node classification, event composite, infrastructure source, desktop packaging and profile-transfer assertions.
- JSON parsing for Tauri configuration and capability files.
- Required-file and version-label checks.

## Browser checks

- Chromium and Edge/Chromium acceptance at supported desktop window sizes.
- Verify page order, map workspace size, right-side controls, draggable/resizable panels, default map settings, marker/cluster styling and radius-tool controls.
- Map viewport aircraft planner: local, regional, continental and global views; pan/zoom; cache reuse; request-budget partial state.
- Infrastructure layers: airport supplement, seaports, border crossings, energy, pipelines, communications, submarine cables and popup provenance.
- Pipeline status colours and actual route geometry.
- Terrestrial event composites, type icons, selection and zoom separation.
- Aircraft F-5/KC-135/K35R role/icon classification, tail search scope, source confidence, operating/registration country separation and flags.
- Currency chart X-axis label/title clearance.
- Data sync estimated payload/time, downloads/reuse/failures and cache persistence.
- Browser profile export/import.

## Live provider checks

- Overpass public endpoints for representative airport, port, border, pipeline, storage, submarine cable, landing station, IXP and data-centre queries.
- OurAirports CSV retrieval and a known airport record in the London Heathrow bounding box.
- ADS-B.lol request path, rate-limit handling and representative aircraft record availability when provider permits.
- Live tests are evidence of endpoint access for that run only; they do not establish global coverage.

## Windows desktop checks

- PyInstaller sidecar build and Tauri/Rust compile.
- WebView2 configuration and NSIS installer.
- Silent installation, desktop shortcut, executable launch and dedicated window.
- Local server readiness and Context 1.1 health response.
- Stable port and WebView2 data directory.
- Single-instance focus behaviour.
- Graceful WM_CLOSE; authenticated shutdown of only the owned sidecar.
- Existing server is not stopped when attached.
- Startup failure diagnostics and unexpected termination notification.
- Uninstall and shortcut removal.

## Artefact checks

- Versioned source ZIP and Windows package ZIP.
- SHA-256 for each distributable.
- ZIP integrity and extraction.
- Required source and resource files.
- Installer/executable presence and size.
- Actions artefact IDs and retention.
- Validation report and exact source commit.

## Reporting boundaries

Report automated, browser, live-provider and packaged-desktop results separately. Do not infer user acceptance from a green workflow. Record every failed or skipped check and any source/coverage limitation.
