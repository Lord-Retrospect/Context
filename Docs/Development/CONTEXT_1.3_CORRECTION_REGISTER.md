# Context 1.3 correction register and acceptance criteria

Status: Not started / Diagnosed / Implemented / Tested. User acceptance is pending for every item.
Governing text: CONTEXT_1.3_MANDATE.md.

| # | Item (mandate part) | Acceptance criterion | Status | Notes |
|---|---|---|---|---|
| 1 | Version 1.3 identity (1.2) | Every version surface reports 1.3 | Not started | App still reports the previous version |
| 2 | Naval Assets layer (2.1-2.3, 2.7) | Hierarchy below Conflict Records; supplied icons with flag badge | Not started | Blocked: icon ZIP package not received |
| 3 | Vessel data and panels (2.4, 2.5) | Source register; unknown fields stay unknown | Not started | |
| 4 | Strike Group Tracker and Finder (2.6) | "Washington" finds CVN-73; documented membership only | Not started | |
| 5 | Estimate Size and preflight (3) | Sizes or "Unknown", never 0; shared files counted once | Not started | |
| 6 | Polity chevron overlap (4.1) | Chevron below zoom controls at all widths | Tested | Collapsed state measured at 1600, 1280, 900, 600, 390 px. Expanded state not visually checked, including the bottom sheet at 650 px and below |
| 7 | Single Empire dataset (4.2-4.5) | One entry, complete or not available | Not started | |
| 8 | Dataset window redesign (4.6) | Full-width rows or cards | Not started | |
| 9 | Timeline 502/404 (5) | No 502 on provider failure; stale cache kept; slider usable | Implemented, unit tested | Upstream 404 root cause NOT confirmed. No verified fallback dataset. Client rendering of the unavailable state not browser tested |
| 10 | Global infrastructure coverage (6) | Six-region sample; honest loading states | Not started | Lead only, see handover |
| 11 | Spaceport icon and badges (7) | Exact supplied base icon plus verified badge | Not started | Blocked: icon ZIP not received |
| 12 | Regression and candidate build (8, 9) | Linux and Windows validation, checksums | Not started | No 1.3 workflows yet |
