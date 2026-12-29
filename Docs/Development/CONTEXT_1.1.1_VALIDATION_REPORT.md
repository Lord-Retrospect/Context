# Context 1.1.1 — validation report

Date: 29 December 2026  
Status: **Development candidate ready for user acceptance testing; not a final release.**

## Tested source baseline

- Repository: `Lord-Retrospect/Context`
- Branch: `context-1.1.1-dev`
- Source commit: `011d1b3f707f7a5fecafc60265d40c750307c0d7`
- Stable baseline: Context 1.0, `main`, commit `6e665c8bdd101ac531bac97af608b988169f37f1`

## GitHub Actions results

| Workflow | Run | Result |
|---|---:|---|
| Linux tests, browser acceptance and candidate package | [52479407076](https://github.com/Lord-Retrospect/Context/actions/runs/52479407076) | Passed |
| Windows desktop build and lifecycle | [52479407086](https://github.com/Lord-Retrospect/Context/actions/runs/52479407086) | Passed |

### Automated validation

- Python regression suite: 34 tests passed.
- JavaScript syntax validation: passed.
- Node classification, clustering and source regressions: passed, including 13 aircraft classification cases, 24 infrastructure taxonomy assertions, 30 desktop source assertions and 27 terrestrial category-order cases.
- Chromium browser acceptance: passed.
- Microsoft Edge browser acceptance: passed.
- Both browsers loaded the approved icon atlas and registered 53 retained icons.
- Composite cluster browser results:
  - Natural-event composite: 24 records (12 hot, 12 cold), all 24 underlying records returned.
  - Orbital composite: 24 records (12 stations, 12 spacecraft), all 24 underlying records returned.
  - Conflict cluster: 12 records.
- Browser screenshots captured at zoom levels 2, 6, 10 and 14 in both Chromium and Edge. No page errors were reported in the completed browser tests.
- Source validation ZIP: 139 files, 6,984,215 bytes; ZIP integrity passed.
- Source validation ZIP SHA-256: `bce9883174e84c63c59c4e91db7d7b72fed2ac94c8fb8da10576db3510d39164`.

### Live-provider smoke tests

- OpenStreetMap Overpass: HTTP 200, 1.53 seconds, 266 elements in the sampled query region. Counts: airports 8, ports 2, border crossings 11, gas pipelines 133, energy storage 103, data centres 9. No empty layers in that sample.
- OurAirports: live public-domain CSV, 52 sample records, not stale.
- ADS-B.lol: general point endpoint HTTP 200 with zero aircraft returned; exact-registration endpoint HTTP 200 with no current live observation for test registration G-KELS. This confirms endpoint response only; it does not validate the registration or prove aircraft coverage.
- These are point-in-time smoke tests, not proof of worldwide completeness or ongoing provider availability.

## Windows desktop build and upgrade

Windows Actions built:
- `Context 1.1.1_1.1.1_x64-setup.exe` — 16,979,905 bytes.
- `Context-1.1.1.exe` — 14,632,960 bytes.
- Combined package `Context-1.1.1-Windows-x64.zip`.

The hosted Windows runner:
- Installed and launched Context 1.1, then closed it.
- Seeded application-data, WebView2-profile and SQLite markers.
- Installed Context 1.1.1 over Context 1.1 without manual uninstall.
- Verified the seeded markers survived the upgrade.
- Verified the Context 1.1.1 shortcut and application health response.
- Verified the executable path was reused: `C:\Users\runneradmin\AppData\Local\Context 1.1\Context.exe`.
- Verified owned-server shutdown, stable-port conflict handling and preservation of an unrelated process.
- Uninstalled the candidate and verified the desktop shortcut was removed.

This is hosted Windows test evidence. It does not replace testing on the user's own PC.

## Artifact integrity

### Windows desktop artifact
- Artifact ID: `18126769722`
- Download: [Context 1.1.1 Windows desktop artifact](https://github.com/Lord-Retrospect/Context/actions/runs/52479407086/artifacts/18126769722)
- Outer artifact ZIP SHA-256: `6cf6aa8a9f149f9cad8c667a98937db788a725d0b5db65c085d07dd5460d1f5f`
- Installer SHA-256: `04899e0a0bdd7f76fee4737b3f553a2636c471e43cfe8a2a2bcceaf579b1165e`
- Standalone executable SHA-256: `55b89e7b088e00222bc3d7973a3beded14639b834c37198ebdc1f5506592f36b`
- Combined Windows ZIP SHA-256: `8e3ca77f5847524be90922c8e1f21da18b5274655516cf3cd3d487af7e1afdde`

The Windows artifact was downloaded and independently verified. Its outer ZIP and nested Windows ZIP passed integrity checks; all three internal SHA-256 entries matched.

### Source validation artifact
- Artifact ID: `18125924725`
- Download: [Context 1.1.1 validation artifact](https://github.com/Lord-Retrospect/Context/actions/runs/52479407076/artifacts/18125924725)
- Artifact ZIP SHA-256: `b862c7a85cba7be2947dc946b214847087075b0317801de8b8283f727c9d73fa`
- Source ZIP SHA-256: `bce9883174e84c63c59c4e91db7d7b72fed2ac94c8fb8da10576db3510d39164`

Both downloaded ZIPs passed integrity checks. The source ZIP's embedded checksum matched the independently calculated digest.

## Corrections made during final validation

- Corrected stale desktop test-harness references to the actual Rust source variable and adjusted the health-response version assertion.
- Corrected the approved icon register from 56 to 53 retained entries after removal of submarine cable routes, cable landing points and telecom towers. The 56-cell source atlas remains unchanged; 53 retained icons are registered.
- Updated dependent Python, Node and browser assertions to expect 53 registered icons.
- Made Edge browser acceptance wait for actual composite-cluster source readiness rather than using a fixed 1.4-second delay.

## Remaining acceptance limitations

The following have not been fully proven end-to-end by the latest automated run:
- Compact-header alignment and no-clipping behaviour across multiple viewport widths.
- Currency chart Y-axis placement at supported window sizes.
- Clicking each composite cluster, enumerating all records in the UI and opening each record's details.
- Progressive geographic cluster separation as a measured zoom interaction.
- Infrastructure marker cursor, popup completeness and cluster drill-down across all retained layers.
- Offline Save Now/revisit rendering, background refresh and cache persistence across a real restart.
- Runtime Show/Hide Diagnostics behaviour and log-redaction inspection.
- Profile import/export against the user's existing Edge profile.

See `CONTEXT_1.1.1_ACCEPTANCE_CRITERIA.md` for the remaining unchecked criteria.

## Handover status

**Ready for user acceptance testing.** Install the candidate over Context 1.1 and work through the outstanding acceptance criteria. User acceptance is pending. No merge to `main`, publication, deployment or final release has been authorised.


## Documentation-only validation refresh (29 December 2026)
- Follow-up documentation commit: `aea134301283824ceb589beee63a1b8e44f4ed56`; application source remains unchanged from the Windows-built code snapshot `011d1b3f707f7a5fecafc60265d40c750307c0d7`.
- Validation rerun on the documentation-updated branch: [Actions run 52481284059](https://github.com/Lord-Retrospect/Context/actions/runs/52481284059), success. It repeated Python, JS, Node, Chromium, Edge, live OSM/OurAirports, live ADS-B.lol and source-package checks.
- Latest validation artifact ID: `18127003300`; downloaded artifact ZIP SHA-256: `71002efdf164c24448372542904904c5d7c2de2c0d2d7aaafff751b27e767f96`.
- Latest source validation ZIP SHA-256: `03958a560c8a309a4eaa37c14567875b00f0d62699f28baef5fff81471aff267`; downloaded ZIP integrity and embedded digest were independently verified.
- Windows desktop installer/build remains the successful run `52479407086` and artifact `18126769722`, built from the unchanged application source snapshot `011d1b3f707f7a5fecafc60265d40c750307c0d7`.
