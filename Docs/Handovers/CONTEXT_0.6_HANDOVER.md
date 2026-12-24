# Context 0.6 — build handover

Continue work on the authorised Context 0.6 core-MVP build.

## Current branch
context-0.6-dev

## Starting baseline
Latest validated 0.5.1 corrective branch, including the persistent Situation Map visibility footer.

## Controlling documents
- Docs/Development/CONTEXT_0.6_BUILD_SPEC.md
- Docs/Development/CONTEXT_0.6_ACCEPTANCE_REGISTER.md
- Source/App/BUILD_REPORT.md
- Source/App/DATA_SOURCES.md

## Core map scope
Only Events and Aircraft & Space controls. Keep earthquakes, natural events, conflict records, global weather events, aircraft, space stations, tracked satellites and Point Weather. No infrastructure controls in the UI and no infrastructure acquisition.

## Cache migration
A one-time selective cleanup removes only known infrastructure vector records from IndexedDB context-local-cache-v1 / datasets. Preserve NASA GIBS, terrain, GEBCO and all non-infrastructure records, SQLite, data, browser profile/origin and saved layout preferences. Never clear all browser storage or run a full-world sync.

## Workflow
Use .github/workflows/validate-060.yml. Wait for each workflow to finish before pushing another commit because the workflow concurrency group cancels in-progress runs.

## Safety
Do not modify main, do not overwrite the 0.5.1 archive, and do not claim user-test readiness until automated checks, live-provider checks and ZIP/SHA-256 checks are reported separately.
