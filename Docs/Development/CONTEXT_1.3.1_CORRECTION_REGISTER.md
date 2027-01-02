# Context 1.3.1 correction register

**Branch:** context-1.3.1-dev  
**Base:** context-1.3-dev @ f85d866cd0bcc888e51b3f36898ec1de16bfcefa  
**Status:** Approved scope; implementation underway.  
**Release:** Not approved; no protected merge, publication or deployment.

| ID | Requirement | Acceptance criterion | Status |
|---|---|---|---|
| 131-01 | Version identity | Browser, health endpoint, desktop metadata, launcher and archive identify 1.3.1 | In progress |
| 131-02 | Empire default year | Dynamic current year; historical navigation and honest coverage preserved | In progress |
| 131-03 | Eight counters | Correct defaults, two rows of four, correct placement | Pending |
| 131-04 | Counter configuration | Add/edit/remove, persisted configuration, searchable dataset catalogue | Pending |
| 131-05 | Energy/oil counters | Correct units, source/date; annual values not called live | Pending |
| 131-06 | Remove map Event Reports | Window removed; underlying layers/data retained | Pending |
| 131-07 | Events report groups | All, Terrestrial, Conflict, Weather Alerts and registered groups | Pending |
| 131-08 | Data navigation | Sidebar says Data; map shortcut remains Offline Data Manager | In progress |
| 131-09 | Disk preflight | Fresh disk check; block insufficient/unknown-size acquisition before download | In progress |
| 131-10 | Safe stop | Stop active transfer at safe boundary; retain completed work | In progress |
| 131-11 | Package deletion | Safe deletion, shared-record preservation, storage reclamation, active-package protection | In progress |
| 131-12 | Packet inventory | Individual packet names, sizes, search, selection and recalculated estimate | Pending |
| 131-13 | Three-level acquisition | Global overview, regional and local detail represented in map and offline catalogue | Pending |
| 131-14 | Cache-first map | Retain cached data across viewport changes; visible then neighbouring priorities | Pending |
| 131-15 | Refresh stall diagnostics | Current task, progress timestamp, timeout/retry, stop and recovery | Pending |
| 131-16 | Aircraft budget | Visible remaining allowance and reset countdown | Pending |
| 131-17 | Aircraft diagnostics | Distinguish zero, failure, cache, rate limit and receiver coverage | Pending |
| 131-18 | Interface zoom | Persistent 80–125% in 5% steps; map/icon zoom unaffected | Pending |
| 131-19 | Overlay logo | Exact approved logo replaces collapse chevrons; accessible states retained | In progress |
| 131-20 | Icon zoom reconciliation | All applicable individual/cluster layers use accepted configured-record scale | Pending |
| 131-21 | Layer diagnostics | Pipelines, events, naval, infrastructure and all layers checked | Pending |
| 131-22 | Regression and packaging | Python, Node, Chromium, live checks, Windows package, ZIP/checksum/evidence | Pending |

Automated tests, browser tests, bounded live-provider checks, Windows package validation and user acceptance are separate. No global download runs in CI. Unknown sizes and unmeasured final database growth remain explicitly unknown.
