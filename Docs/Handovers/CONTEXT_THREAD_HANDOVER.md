# New Thread Handover --- Context 0.5

Continue the Context application project. This thread is the authorised
0.5 implementation thread.

## Read these records first

1.  `CONTEXT_MASTER_DESIGN.md` --- project purpose, architecture,
    history, decisions and detailed requirements.
2.  `CONTEXT_CURRENT_STATE.md` --- exact current baseline and open
    defects.
3.  `CONTEXT_CHANGELOG.md` --- evidence-limited release chronology.
4.  `CONTEXT_0.5_IMPLEMENTATION_BRIEF.md` --- authorised work and
    acceptance requirements.
5.  `CONTEXT_RELEASE_MANIFEST.txt` --- baseline metadata and validation
    caveats.

## Source archive

The current source baseline is the user's existing `Context_0.4.5.zip`,
also held in Project Library and independently backed up on the user's
computer. The user intends to upload one ZIP containing all historical
builds and the latest release. Use that consolidated archive as the
source recovery package when it becomes available.

Do not ask the user to upload each version separately. Do not assume the
Library's metadata record provides raw source bytes. The Files
materialisation attempt for the 0.4.5 Library ZIP returned:
`This Project file does not have an authorized raw-byte materialization path.`

The recorded 0.4.5 sidecar SHA-256 is:
`3974c619b5bc30d90cdbe50fc2aa25ea8769ac408615cca6bd0408462263dd15` This
has not been independently recomputed from archive bytes in this
conversation. Recompute it once actual bytes are available.

## Mandatory operating rules

-   Do not start implementation without actual source bytes.
-   Inspect the source before changing it. Do not rebuild from the prose
    specification if source is available.
-   Preserve the user's local SQLite data and browser
    IndexedDB/localStorage.
-   Keep `http://127.0.0.1:8787` and the same Edge profile.
-   Never clear cache or run a full resynchronisation as an upgrade
    workaround.
-   Preserve accepted functionality and layout.
-   Do not invent data, provider success, tests or checksums.
-   Separate implemented, automated-test, live-provider and
    user-acceptance status.
-   Use complete single-line PowerShell commands only when giving
    terminal instructions.
-   User wants one acceptance checklist page at a time. Record each
    response, then produce a consolidated report and obtain explicit
    approval before any subsequent build.
-   0.5 scope is already authorised; do not ask the user to re-approve
    the listed changes.
-   If source inspection exposes a destructive migration or material
    conflict, stop and explain before proceeding.

## First actions

1.  Locate and inspect the consolidated historical ZIP supplied by the
    user, if attached.
2.  Inventory archive contents and identify exact 0.4.5 folder/archive.
3.  Recompute SHA-256 and compare with recorded sidecar.
4.  Read historical README/build reports/data-source registers.
5.  Inspect actual source architecture, persistence and cache schema.
6.  Produce a concise source inspection report and implementation plan
    before edits.
7.  Implement only the 0.5 brief.
8.  Package and report 0.5 with explicit test boundaries.

## Critical defects to fix

-   `infraMoveTimer is not defined` during map movement/resize.
-   Overpass geographic synchronisation remains too slow/unreliable;
    valid cache must be reused and only failed/incomplete work retried.
-   Statistics CO₂ per capita and energy-use indicators remain broken;
    graph selection is not correctly coupled to country/World.
-   Three of four detailed event reports cannot resize.
-   `/api/fx-currencies` returns HTTP 400.
-   Exchange WebSockets report BFCache lifecycle failures.
-   Commodity download progress needs remaining-time estimates wherever
    measurable.

The complete requirements and acceptance conditions are in
`CONTEXT_0.5_IMPLEMENTATION_BRIEF.md`.
