# Context 0.8.6 — application build notes

**Status:** Validation candidate built; automated CI validation passed. User acceptance remains pending.

See the packaged `Docs/Development/CONTEXT_0.8.6_BUILD_REPORT.md` for implementation findings, validation evidence, provider qualifications, icon mappings and remaining acceptance items.

- Branch: `context-0.8.6-dev`
- Validated commit: `cb044788ce897f8ce578e2815346c890fd5f21ad`
- Workflow: [GitHub Actions run #51994118342](https://github.com/Lord-Retrospect/Context/actions/runs/51994118342)
- Package: `Context-0.8.6.zip`
- SHA-256: `8bbfe696ece8e2169cd3a35d2a34bb059e1808591f64584ed89fbf5b7904e4e8`

Edge, Chromium, 114 Python regression tests, focused JavaScript checks and package integrity checks passed. Provider smoke checks recorded 38 passed, 4 archived/unavailable and 0 failed. Existing icon artwork remains provisional; the replacement icon pack has not yet been integrated. Infrastructure acquisition remains disabled.

This is not an approved final release. Do not overwrite an existing data directory or database during installation. Preserve the existing browser profile and cache; user acceptance is still required.
