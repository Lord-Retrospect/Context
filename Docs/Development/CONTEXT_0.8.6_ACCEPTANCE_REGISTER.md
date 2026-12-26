# Context 0.8.6 — Acceptance register

| Area | Acceptance condition | Status |
|---|---|---|
| Baseline | Built from accepted 0.8.5 source on `context-0.8.6-dev`; main untouched | **Pass** — baseline commit `3726e220`; work remains on the 0.8.6 development branch |
| Global Activity | Dominant map panel ≥80% viewport at desktop; horizontal consolidated header; map immediately below | **Pass** — Edge and Chromium; Edge measured 83.2% workspace width and 80% viewport height |
| Dashboard persistence | New default for new installs/reset; existing custom layout preserved; drag/resize/reposition works | **Automated pass** — known `045` layout version only is migrated; saved order/config preserved. Actual user-profile upgrade test pending |
| Responsive map | Narrow layouts remain usable; map resizes after layout changes | **Pass** — Edge and Chromium responsive/resize acceptance |
| Radius UI | One Paste address input, one Add address action, radius selector/display, one Clear action | **Pass** — Edge and Chromium |
| Radius behaviour | Multiple addresses; Clear affects radius circles only | **Pass** — browser acceptance added and cleared two circles without clearing unrelated map data |
| Icon diagnostics | Existing warning traced; useful category/asset/stage/error diagnostics; fallback retained | **Pass** — focused tests and Edge acceptance; no page errors or fallback-registration warnings observed |
| Terrestrial icons | Consistent viewBox/bounds/padding/centre/anchor/stroke/size/zoom; no distortion | **Automated pass** — square 32×32 SVG normalization and marker registration checks passed. Final visual/anchor review pending |
| Military aircraft | Five unique subtype markers; correct separated markers; general military cluster icon | **Automated pass** — subtype identities and layer selection checked; mixed military clustering retains general military icon. Visual review pending |
| Event clusters | Fourteen categories; same-category-only clustering; category icon; counts/selection/integrity | **Pass** — classification/clustering checks and browser cluster/count/selection acceptance |
| Satellites | Six ordered types and specified colours; subtype individual and cluster icons | **Pass** — order/palette tests and browser layer-control checks |
| Orbital objects | Stations, spacecraft and satellites remain distinct; correct individual/cluster icons | **Pass** — classification, identity and clustering checks |
| Feed and TLE | Classification, ingestion and update behaviour checked; source coverage not overstated | **Partial pass** — CelesTrak OMM schema/group smoke checks passed; not a claim of complete production feed coverage |
| Infrastructure | Acquisition disabled; deferred cache preserved; exact message retained; no new data acquired | **Pass** — static/regression checks; no infrastructure acquisition was run |
| Infrastructure roadmap | Taxonomy, exclusions, deferred items and evidence gates documented | **Pass** — roadmap document updated and included |
| Data preservation | No destructive storage/cache operations; non-destructive migration evidence | **Automated pass** — no destructive clearing; base style and NASA GIBS cache reuse verified. Actual existing-user upgrade acceptance pending |
| Python/JS | Full regression, syntax and focused tests pass | **Pass** — 114 Python tests; 10 focused JS tests; syntax/focused checks passed |
| Browsers | Edge and Chromium acceptance pass | **Pass** — both workflows successful |
| Providers | Connections, live records, unavailable/no-data and cached records reported separately | **Pass with qualifications** — 42 checks: 38 passed, 4 archived/unavailable, 0 failed |
| Package | Required files/assets; no local data; ZIP integrity and SHA-256 verified | **Pass** — 1,247,789-byte ZIP; SHA-256 recorded in build report |
| Icons handover | Existing artwork provisional; replacement icon pack not yet integrated | **Pending** — awaiting user-supplied replacement assets |
| User acceptance | Awaiting user installation and testing | **Pending** — no user installation/acceptance claimed |

## Provider smoke qualification

The four archived/unavailable checks were World Bank WLD and UGA requests for `EN.ATM.CO2E.PC` and `EG.USE.COMM.KT.OE`. The API response reported that the indicator was not found and may have been deleted or archived. No provider check was counted as passed for those four responses.

## Candidate identity

- Branch: `context-0.8.6-dev`
- Validated commit: `cb044788ce897f8ce578e2815346c890fd5f21ad`
- Workflow run: [51994118342](https://github.com/Lord-Retrospect/Context/actions/runs/51994118342)
- Package: `Context-0.8.6.zip`
- SHA-256: `8bbfe696ece8e2169cd3a35d2a34bb059e1808591f64584ed89fbf5b7904e4e8`

The candidate is not an approved final release until the user completes installation and acceptance.
