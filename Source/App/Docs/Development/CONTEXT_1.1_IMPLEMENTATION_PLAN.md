# Context 1.1 — implementation plan

## Verified source baseline
- Repository: `Lord-Retrospect/Context` (public).
- Stable release: `v1.0`, 28 December 2026.
- Stable commit: `6e665c8bdd101ac531bac97af608b988169f37f1`.
- Release archive: `Source/Releases/Context-1.0.zip`.
- Release archive SHA-256: `fed0b50a6d3d54ad93195bb062ace952679b995c1b327c8937e078cecb909172`.
- Development branch: `context-1.1-dev`.
- Source bootstrap commit: `955b197918518062375d4a149c3c9dddbe83676e`.
- The branch was created from the stable release commit and is three commits ahead of the stable baseline (two workflow commits plus the bootstrap source commit).
- The extracted source inventory records 120 files.
- Bootstrap Actions run: https://github.com/Lord-Retrospect/Context/actions/runs/52387673886 — success.

## Current state
- The Context 1.0 source is committed under `Source/App`.
- Existing approved icon artwork and icon source sheets are retained.
- Existing Python, Node and browser test files are retained.
- Infrastructure renderer, query, tile-cache and import-related code remains partially present in the 1.0 source, but the UI/acquisition is deliberately disabled by the 1.0 scope. Reactivation must be checked against the original 0.8.8 acceptance records and 1.0 preservation rules.
- Aircraft API radius is clamped to 250 NM server-side; browser viewport planner samples a fixed grid and uses 250 NM requests. This is an identified implementation defect against the 1.1 viewport-coverage requirement.
- The current aircraft classifier maps unmatched military aircraft to the generic other/special-mission category.
- Currency market chart's X-axis title and X tick labels have insufficient vertical clearance.
- Cross-category terrestrial clustering is not present: event categories use separate cluster sources.
- Windows desktop packaging is not present in the extracted 1.0 app baseline.

## Worktree / change control
GitHub is the sole source of truth for 1.1 development. All changes target `context-1.1-dev`. The `main` branch and published `v1.0` release remain untouched. No merge, publication, deployment or final-release designation is authorised.

## Validation and artefact strategy
- Inspect the historical 0.9.1/1.0 workflows before adapting the validation pipeline; do not copy known-failing jobs without diagnosis.
- Use standard GitHub-hosted runners. Do not introduce paid services or paid runner classes.
- Keep live-provider tests distinct from deterministic unit fixtures; provider rate limits and outages must not make a mock test appear live.
- Windows desktop build and installer checks must execute on a Windows GitHub-hosted runner.
- Candidate output must include source commit, build ZIP, installer where successful, SHA-256, validation report, workflow run links and outstanding limitations.
- Independent user acceptance remains pending until the user tests the downloaded candidate.
