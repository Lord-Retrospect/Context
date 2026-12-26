# Context 0.8.6 — application build notes

**Status:** Validation candidate built; automated CI validation passed. User acceptance remains pending.

See the packaged `Docs/Development/CONTEXT_0.8.6_BUILD_REPORT.md` for implementation findings, validation evidence, provider qualifications, icon mappings and remaining acceptance items.

- Branch: `context-0.8.6-dev`
- Package: `Context-0.8.6.zip`, accompanied by the `Context-0.8.6.sha256` checksum file in the GitHub Actions artifact.
- See the final development-branch head for the exact successful workflow run and commit.

Edge, Chromium, 114 Python regression tests, focused JavaScript checks and package integrity checks passed. Provider smoke checks recorded 38 passed, 4 archived/unavailable and 0 failed. Existing icon artwork remains provisional; the replacement icon pack has not yet been integrated. Infrastructure acquisition remains disabled.

This is not an approved final release. Do not overwrite an existing data directory or database during installation. Preserve the existing browser profile and cache; user acceptance is still required.
