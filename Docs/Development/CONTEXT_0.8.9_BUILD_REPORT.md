# Context 0.8.9 — build report

**State:** Validation candidate built; automated validation passed; independent user acceptance testing pending.

- **Branch:** `context-0.8.9-dev`
- **Validated source commit:** `82e456849cf3c558c32fe1829ee71d5db52189b0`
- **GitHub Actions run:** [52082103385](https://github.com/Lord-Retrospect/Context/actions/runs/52082103385)
- **Candidate package:** `Context-0.8.9.zip`
- **Package size:** 1,253,793 bytes
- **Package SHA-256:** `2c647dc2dda9c3ec00ab4d17fb0343179e52236b615f22bf09e3d64e2f0a2ff2`

## Corrections in this candidate

- Manual Sync Now invokes bounded infrastructure synchronisation for enabled infrastructure layers in the current viewport.
- Corrected stale Situation Map copy that incorrectly stated infrastructure remained deferred.
- Updated the startup window title and all release identity surfaces to 0.8.9.
- Preserved the existing geographic cache namespace and avoided destructive cache/database reset operations.
- Kept the existing ports, energy and communications taxonomy, with per-layer sync diagnostics.
- Preserved the Events and Conflict Monitoring category, location and time filters, newest-first ordering and location grouping.
- Included the replacement Context logo and map icon atlas in the package.
- Included the master icon catalogue document and 0.8.9 acceptance/data-source documentation.
- Reconciled inherited regression tests with current 0.8.9 behaviour rather than retaining stale 0.8.8 release identity or obsolete icon/sync assertions.

## Automated validation evidence

GitHub Actions run `52082103385` completed successfully:
- Edge browser acceptance: passed.
- Chromium browser acceptance: passed.
- Python regression suite: 128 tests passed.
- JavaScript syntax and focused checks: passed.
- Terrestrial classification suite: 27 cases passed.
- Extracted-package launch and local health endpoint: passed.
- Local infrastructure import/merge tests: passed, including storage resource metadata and rejection of point geometry for pipeline line layers.
- ZIP integrity: passed.
- Required package files, replacement logo, icon atlas and master catalogue document: present.

## Live-provider smoke checks

The small live-provider check set returned 42 checks: 38 passed and 4 archived/unavailable. The four unavailable indicators are legacy World Bank CO2-per-capita and total-energy indicators for World and Uganda. These are reported as archived, not as successful checks. Other tested sources, including Our World in Data CO2, Frankfurter FX, population/energy-per-capita and CelesTrak OMM groups, passed.

This is a limited availability/schema smoke test. It is not a full geographic infrastructure synchronisation and does not prove that every OSM infrastructure category has coverage in every viewport.

## Infrastructure limitations

Infrastructure acquisition uses public Overpass services with bounded requests for the current map viewport. Shared providers may rate-limit, time out or return no matching objects. OSM tagging and geographic completeness vary. An empty result is not proof that an asset does not exist. No paid API or subscription is introduced.

## User acceptance

The candidate has not been installed over the user's existing Context data directory. The user should test it against their existing installation and confirm that the map labels, controls, infrastructure layers, filters, pop-ups and branding behave as expected. Existing user data must be preserved during that upgrade test.

Main branch remains unchanged. No merge, deployment or final release designation has been performed.
