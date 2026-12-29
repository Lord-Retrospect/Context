# Context 1.1.1 — development handover

**Purpose:** Continue the existing Context 1.1 implementation. Do not restart or rebuild from scratch.

## Source of truth

- Repository: `Lord-Retrospect/Context` (public).
- Work branch: `context-1.1.1-dev`.
- Protected baseline: `main`.
- Stable 1.0 baseline commit: `6e665c8bdd101ac531bac97af608b988169f37f1`.
- Stable 1.0 release archive: `Source/Releases/Context-1.0.zip`.
- Stable 1.0 SHA-256: `fed0b50a6d3d54ad93195bb062ace952679b995c1b327c8937e078cecb909172`.
- Extracted source: `Source/App`.
- Current requirements: `Docs/Development/CONTEXT_1.1.1_IMPLEMENTATION_BRIEF.md` and `Docs/Development/CONTEXT_1.1.1_ACCEPTANCE_CRITERIA.md`.
- Source assessment: `Docs/Development/CONTEXT_1.1_SOURCE_ASSESSMENT.md`.
- Acceptance criteria: `Docs/Development/CONTEXT_1.1_ACCEPTANCE_CRITERIA.md`.
- Correction register: `Docs/Development/CONTEXT_1.1_CORRECTION_REGISTER.md`.
- Current state: `Docs/Development/CONTEXT_CURRENT_STATE.md`.

## Actions workflows

1. `.github/workflows/retrieve-10-source.yml`: verified 1.0 release archive and uploaded source artifact. Successful run ID `52387225118`; artifact ID `18086634185`.
2. `.github/workflows/bootstrap-11-source.yml`: extracts verified source to `Source/App` and commits it on the 1.1 branch. Run ID `52387673886`; check its final conclusion.
3. `.github/workflows/validate-111.yml`: Python, Node, browser, live-provider and source ZIP validation.
4. `.github/workflows/desktop-111.yml`: Windows PyInstaller sidecar, Tauri 2 build, NSIS installer, shortcut, launch/health, graceful shutdown and uninstall validation.

Earlier 1.1 Actions runs failed and exposed specific defects. The missing `sys` import, outdated aerial-refuelling role assertion, desktop resource staging requirement and PowerShell report quoting have been corrected. Recheck the latest run IDs, steps and logs before declaring any check successful.

## Implementation status

Source changes cover the full recovered mandate. They are not yet proven by a complete current Actions run. In particular, Tauri/Rust compilation and the Windows installer lifecycle remain unverified until the Windows workflow succeeds.

The current tail-number search is deliberately limited to ADS-B.lol aircraft returned for the visible map bounds. No global open tail-number registry has been verified. Do not restore the removed unverified `/v2/reg/{registration}` endpoint or the ADS-B.fi fallback.

OurAirports is integrated as a public-domain airport/airfield point supplement. It is cached locally for 24 hours. OSM is ODbL 1.0; ADS-B.lol data is ODbL 1.0. Keep attribution and licence metadata.

## Required next steps

1. Read the latest branch head and verify it is still `context-1.1.1-dev`.
2. Check the current `validate-111.yml` and `desktop-111.yml` runs. Read every failed step's logs.
3. Correct only evidenced failures; keep changes focused and commit on `context-1.1.1-dev`.
4. Wait for required checks to finish; rerun after corrections.
5. Verify the source candidate ZIP, Windows executable, NSIS installer, SHA-256 and validation reports from Actions artefacts.
6. Confirm package contents, extraction, app launch, health endpoint, server shutdown and uninstall evidence.
7. Update the correction register, current-state report, changelog, manifest and this handover with exact run/artefact identifiers.
8. Notify the user that the candidate is ready for download and user testing. User acceptance is pending.

## Release authority

Do not merge into `main`, publish a GitHub Release, deploy, or call 1.1.1 final without explicit user approval. The user will download and test the candidate.
