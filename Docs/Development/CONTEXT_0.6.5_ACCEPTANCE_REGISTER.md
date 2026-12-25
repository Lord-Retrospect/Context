# Context 0.6.5 — Acceptance register

## Confirmed defect
- [x] Root cause identified: a ternary expression inside `.some()` returned a boolean, which was stored as `text-font[0]`.
- [x] Central style-font normaliser added.
- [x] Fresh style JSON normalised before caching.
- [x] Persistent style JSON normalised on cache read and repaired in place.
- [x] Dedicated style-cache loader normalises cached and fetched definitions.
- [x] Dedicated style cache uses v4 keys and can migrate a legacy v3 record.
- [x] Shared vector tile, glyph and sprite cache namespace retained.

## Required automated gates
- [ ] Browser fixture includes a symbol layer with a multi-entry font stack.
- [ ] Browser test injects a boolean font into the isolated persistent style-cache record.
- [ ] Reload repairs the cached font to strings before MapLibre parses the style.
- [ ] Cached style is reused without a repeated style fetch.
- [ ] Microsoft Edge map-display acceptance passes.
- [ ] Chromium browser and map-display acceptance pass.
- [ ] Python regression suite passes.
- [ ] Satellite OMM/SGP4 test passes.
- [ ] Live provider checks are recorded; provider/network failures are distinguished from application failures.
- [ ] Candidate archive and SHA-256 integrity checks pass.
- [ ] Tab title, sidebar, server health and launcher identify 0.6.5.

## Preservation gates
- [ ] Existing IndexedDB `context-local-cache-v1` / `datasets` is not deleted or recreated.
- [ ] Existing geographic, imagery, terrain and GEBCO cache records remain untouched except the individual map-style JSON record being repaired when read.
- [ ] Origin remains `http://127.0.0.1:8787`.
- [ ] No full-world sync, infrastructure acquisition or infrastructure UI is introduced.
- [ ] `main` remains unchanged.

## User acceptance
- [ ] User confirms the basemap renders on their installation.
- [ ] User confirms map styles and enabled overlays render.
- [ ] User confirms existing geographic cache remains available.
