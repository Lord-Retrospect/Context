# Context 0.6 — build and validation report

## Build identity
- Version: 0.6
- Repository: Lord-Retrospect/Context
- Development branch: context-0.6-dev
- Starting point: 0.5.1 corrective candidate commit ae2f2bf2074fc1688edb7b7734597287abebbb8b
- main remains unchanged; no merge or release publication is authorised.
- Package: Context_0.6-validation-candidate.zip (candidate only).

## Scope
- Carry forward the accepted 0.5.1 corrective functionality.
- Retain the consolidated Statistics page and its chart interaction, axis, geography brief and World-selection corrections.
- Retain accepted Currency and Commodities functionality.
- Retain the Situation Map persistent visibility footer.
- Show only Events and Aircraft & Space groups in the Situation Map layer controls.
- Remove all infrastructure groups and individual infrastructure selectors from the user interface.
- Keep infrastructure acquisition disabled in the 0.6 core MVP.
- Perform a one-time selective deletion of known infrastructure vector-cache records (infra:<layer>:<tile>).
- Reset only saved infrastructure layer selections to off.
- Preserve NASA GIBS, terrain and GEBCO raster tiles, non-infrastructure datasets, SQLite, application data, browser origin/profile, and user layout preferences.
- Keep event feeds, aircraft, space stations, tracked satellites and Point Weather available.
- Keep infrastructure implementation and rollout priority research for later, separately tested reintroduction.

## 0.6-specific acceptance checks

| Check | Required result | Status |
|---|---|---|
| Only Events and Aircraft & Space controls shown | No infrastructure group, tab, toggle or selector | Pending |
| Infrastructure API isolation | Zero infrastructure acquisition requests | Pending |
| Selective cache migration | Known infrastructure records removed once | Pending |
| Raster cache preservation | Existing NASA/terrain/GEBCO records retained | Pending |
| Core cache preservation | Non-infrastructure records retained | Pending |
| Saved selections | Infrastructure off; core settings retained | Pending |
| Map source cleanup | No deferred infrastructure source/layer remains rendered | Pending |
| Map footer | Visibility controls remain accessible when sync window hidden | Pending |
| Core feed rendering | Event, aircraft and orbital feeds load and render | Pending |
| Space Station Finder | Station catalogue/search/position works | Pending |
| Point Weather | Location forecast works | Pending |

## Validation evidence
This report is updated as tests run. Fixture-based browser tests are not live-provider verification.
- JavaScript syntax: pending.
- Python syntax: pending.
- Satellite OMM/SGP4 tests: pending.
- Chromium browser acceptance: pending.
- Microsoft Edge browser acceptance: pending.
- Unit/regression suite: pending.
- Live-provider checks: pending; failures and unavailable providers will be recorded separately.
- ZIP integrity and required-file validation: pending.
- SHA-256: pending.

## User data and installation safeguards
- Keep main untouched.
- Do not overwrite or delete the existing 0.5.1 archive.
- Do not package the local data directory, SQLite database, browser profile, or user cache.
- Do not clear all IndexedDB or browser site data.
- Do not change http://127.0.0.1:8787.
- Do not initiate a full-world synchronisation.

## Release state
Not yet ready for user testing. The candidate will be delivered only after the required automated checks and archive verification complete. User acceptance remains pending.
