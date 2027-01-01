# Context 1.3 correction register and acceptance criteria

Status: Not started / Diagnosed / Implemented / Tested. User acceptance is pending for every item.
Governing text: CONTEXT_1.3_MANDATE.md.

| # | Item (mandate part) | Acceptance criterion | Status | Notes |
|---|---|---|---|---|
| 1 | Version 1.3 identity (1.2) | Every version surface reports 1.3 | Not started | App still reports the previous version |
| 2 | Naval Assets layer (2.1-2.3, 2.7) | Hierarchy below Conflict Records; supplied icons with flag badge | In progress | Icons only: 39 files (37 vessel types, strike group, spaceport) in assets/icons/naval. No layer yet |
| 3 | Vessel data and panels (2.4, 2.5) | Source register; unknown fields stay unknown | Not started | |
| 4 | Strike Group Tracker and Finder (2.6) | "Washington" finds CVN-73; documented membership only | Not started | |
| 5 | Estimate Size and preflight (3) | Sizes or "Unknown", never 0; shared files counted once | Partly implemented | Button, HEAD measurement, saved estimates, deduplicated total, cached size and free disk. Missing: extracted/imported size, a measured additional-space figure, separate shared-reuse line, button placed above the list rather than aligned to the column. OSM size still comes from the packet plan (on Download). Only OurAirports measured live; confirm dialog text not browser tested |
| 6 | Polity chevron overlap (4.1) | Chevron below zoom controls at all widths | Tested | Collapsed state measured at 1600, 1280, 900, 600, 390 px. Expanded state not visually checked, including the bottom sheet at 650 px and below |
| 7 | Single Empire dataset (4.2-4.5) | One entry, complete or not available | In progress (stage 1, server only) | empire_package.py: resumable boundaries and index; map reads stored snapshots. Missing: briefs, capitals, heraldry, page and manager UI, byte progress, validation checksums. No live acquisition run; size unknown |
| 8 | Dataset window redesign (4.6) | Full-width rows or cards | Not started | |
| 9 | Timeline 502/404 (5) | No 502 on provider failure; stale cache kept; slider usable | Implemented, unit tested | Likely cause: detail query URL 2,477 characters; now batched under 2,000. Service confirmed online by owner. Live timeline not yet verified |
| 10 | Global infrastructure coverage (6) | Six-region sample; honest loading states | Not started | Lead only, see handover |
| 11 | Spaceport icon and badges (7) | Exact supplied base icon plus verified badge | Implemented | Base art replaced; badge overlays it; controller only. Not visually verified on the map |
| 12 | Regression and candidate build (8, 9) | Linux and Windows validation, checksums | Not started | No 1.3 workflows yet |
