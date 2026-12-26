# Context 0.8.2 — Focused acceptance register

Status: pending automated validation and user verification.

| ID | Requirement | Verification |
|---|---|---|
| 082-01 | Finder renamed Non-Terrestrial Assets Finder | Browser UI |
| 082-02 | Space Station Finder remains functional | Browser interaction |
| 082-03 | Aircraft Finder mode selectable | Browser interaction |
| 082-04 | Prefix K returns known registrations | Fixture/browser |
| 082-05 | Prefix KN refines results | Fixture/browser |
| 082-06 | Prefix KN1 refines results | Fixture/browser |
| 082-07 | Unknown prefix returns no matches | Fixture/browser |
| 082-08 | Selection locates and identifies aircraft | Browser interaction |
| 082-09 | Refresh uses viewport-aware aircraft loader | Source/browser |
| 082-10 | Full-screen expands existing map panel | Browser interaction |
| 082-11 | Map and controls remain interactive | Browser interaction |
| 082-12 | Escape exits full-screen | Browser interaction |
| 082-13 | Dashboard restores after exit | Browser interaction |
| 082-14 | Tile protocol retries transient failures at most once | Source/test |
| 082-15 | Map errors carry provider/source/tile context when exposed | Diagnostics |
| 082-16 | SQLite, IndexedDB, localStorage and map caches preserved | Regression/user |
| 082-17 | Approved artwork and existing layers retained | Regression/visual |
| 082-18 | Deferred infrastructure acquisition disabled | State/network |
| 082-19 | Edge, Chromium, Python and JS checks pass | CI |

## Scope limitation
Aircraft suggestions cover records currently available in memory from the viewport-aware aircraft feed, not a global historical registration database.

## Release gate
Deliver a validation candidate for user testing only. No merge to main or 1.0 readiness claim before explicit acceptance.
