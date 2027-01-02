# Context 1.3.1 correction register

**Branch:** context-1.3.1-dev  
**Base:** context-1.3-dev @ f85d866cd0bcc888e51b3f36898ec1de16bfcefa  
**Status:** Reviewed 2027-01-02 at `fe91538` (Actions run 53313308431). User acceptance pending.  
**Release:** Not approved; no protected merge, publication or deployment.

| ID | Requirement | Acceptance criterion | Status |
|---|---|---|---|
| 131-01 | Version identity | Browser, health endpoint, desktop metadata, launcher and archive identify 1.3.1 | Verified (tests, Windows build) |
| 131-02 | Empire default year | Dynamic current year; historical navigation and honest coverage preserved | Verified (browser) |
| 131-03 | Eight counters | Correct defaults, two rows of four, correct placement | Verified (browser) |
| 131-04 | Counter configuration | Add/edit/remove, persisted configuration, searchable dataset catalogue | Verified for add, remove, persistence (browser); edit not automated |
| 131-05 | Energy/oil counters | Correct units, source/date; annual values not called live | Fixed in review; live source verified |
| 131-06 | Remove map Event Reports | Window removed; underlying layers/data retained | Implemented; not separately tested |
| 131-07 | Events report groups | All, Terrestrial, Conflict, Weather Alerts and registered groups | Group options verified; record contents not automated |
| 131-08 | Data navigation | Sidebar says Data; map shortcut remains Offline Data Manager | Implemented |
| 131-09 | Disk preflight | Fresh disk check; block insufficient/unknown-size acquisition before download | Unit tested |
| 131-10 | Safe stop | Stop active transfer at safe boundary; retain completed work | Unit tested; not exercised on a live download |
| 131-11 | Package deletion | Safe deletion, shared-record preservation, storage reclamation, active-package protection | Fixed in review (large packages); unit tested |
| 131-12 | Packet inventory | Individual packet names, sizes, search, selection and recalculated estimate | Search and measure controls present; not re-tested |
| 131-13 | Three-level acquisition | Global overview, regional and local detail represented in map and offline catalogue | Implemented; classification unit tested |
| 131-14 | Cache-first map | Retain cached data across viewport changes; visible then neighbouring priorities | Partial: cache-first yes; neighbouring-tile priority not implemented |
| 131-15 | Refresh stall diagnostics | Current task, progress timestamp, timeout/retry, stop and recovery | Partial: Stop exists; no last-progress timestamp or retry state |
| 131-16 | Aircraft budget | Visible remaining allowance and reset countdown | Implemented; not separately tested |
| 131-17 | Aircraft diagnostics | Distinguish zero, failure, cache, rate limit and receiver coverage | Existing messages retained; not re-tested |
| 131-18 | Interface zoom | Persistent 80–125% in 5% steps; map/icon zoom unaffected | Fixed in review; browser tested |
| 131-19 | Overlay logo | Exact approved logo replaces collapse chevrons; accessible states retained | Verified (browser) |
| 131-20 | Icon zoom reconciliation | All applicable individual/cluster layers use accepted configured-record scale | No change since 1.3; zoom 2/6/10/14 visual check not done |
| 131-21 | Layer diagnostics | Pipelines, events, naval, infrastructure and all layers checked | Partial: live pipeline samples passed; naval has no positions |
| 131-22 | Regression and packaging | Python, Node, Chromium, live checks, Windows package, ZIP/checksum/evidence | Passed in run 53313308431; some live checks failed |

Automated tests, browser tests, bounded live-provider checks, Windows package validation and user acceptance are separate. No global download runs in CI. Unknown sizes and unmeasured final database growth remain explicitly unknown.
