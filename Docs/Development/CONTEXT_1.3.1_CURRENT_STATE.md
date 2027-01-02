# Context 1.3.1 current state — 2027-01-02

**Application:** Context 1.3.1 development candidate; not a release.  
**Repository:** Lord-Retrospect/Context (public).  
**Base branch:** context-1.3-dev.  
**Base commit:** f85d866cd0bcc888e51b3f36898ec1de16bfcefa.  
**Development branch:** context-1.3.1-dev, created from the exact 1.3 branch head.  
**User approval:** Implementation and candidate build approved 2 January 2027.  
**Release authority:** No merge to main, publication, deployment or final-release designation.

## Recovered baseline
Build 1.3 validation workflow run 53256001344 targeted source commit 4adeaac080b8889b29b1fd234e2eca1870a48ef4. Linux Python/Node/Chromium and Windows packaging checks passed; live-provider checks were separately reported and not all passed. The current 1.3 branch head f85d866cd0bcc888e51b3f36898ec1de16bfcefa is the 1.3.1 source baseline.

## Approved 1.3.1 scope
See CONTEXT_1.3.1_MANDATE.md and CONTEXT_1.3.1_CORRECTION_REGISTER.md. Priorities include storage preflight, active stop, safe per-package deletion, global/regional/local acquisition levels, cache-first map, configurable counters, Events grouping, Empire current-year default, aircraft budget, interface zoom, exact Context-logo collapse control and full layer/icon-zoom reconciliation.

## Initial implementation checkpoint
The development branch has been created. Initial source changes are prepared for review: ownership-preserving package deletion, global acquisition stop state, fresh disk-space recheck, Stop/Delete UI controls, dynamic Empire current-year default, approved Context-logo Map Controls toggle and Data sidebar label. These changes are not validated until committed source is tested through GitHub Actions. User acceptance remains pending.

## Review checkpoint (2027-01-02, supersedes "not validated" above)
- Source commit `fe91538` passed Linux and Windows jobs in Actions run 53313308431.
- Fixed: energy/oil counters, interface zoom, deletion of large packages, counter refresh race.
- Open: items 131-14, 131-15, 131-20 and 131-21 in the correction register; naval positions.
- Next action: decide on the open items, then user acceptance testing.
