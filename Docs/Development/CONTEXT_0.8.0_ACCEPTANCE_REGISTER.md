# Context 0.8.0 — Application acceptance register

Status: retained for the post-build full application audit. Nothing in this register is accepted until the user and verification evidence confirm it.

## A. Context 0.8.0 focused checks

| ID | Requirement | Verification |
|---|---|---|
| 080-01 | Individual aircraft selection exposes PIN / UNPIN | Browser interaction |
| 080-02 | Individual satellite selection exposes PIN / UNPIN | Browser interaction |
| 080-03 | Space-station selection exposes PIN / UNPIN | Browser interaction |
| 080-04 | Pinning is independent of active tracking | Browser interaction |
| 080-05 | Pinned state survives reload | Persistence test |
| 080-06 | Pinned-only filter retains pinned objects | Browser interaction |
| 080-07 | Clear Unpinned and Clear All Pins work | Browser interaction |
| 080-08 | Selected asset controls remain visible after reverse geocoding | Delayed callback test |
| 080-09 | Map controls fill their allocated panel width | Browser geometry |
| 080-10 | No unused 230px-capped control body remains | CSS and browser geometry |
| 080-11 | Per-layer colour selectors are absent | DOM inspection |
| 080-12 | Aircraft class colour selectors are absent | DOM inspection |
| 080-13 | Approved fixed layer palette remains in use | Visual and source inspection |
| 080-14 | Opacity and visibility controls remain functional | Browser interaction |
| 080-15 | Style change performs only one custom-source restoration | Instrumented browser test |
| 080-16 | Style change preserves camera state | Browser interaction |
| 080-17 | Style cache reuses valid cached definitions and tiles | Cache diagnostics |
| 080-18 | Flat / Globe Projection changes remain responsive | Timed browser test |
| 080-19 | NASA GIBS date probe uses zoom 1 | Source and network inspection |
| 080-20 | NASA raster source does not request zoom 0 | Network inspection |
| 080-21 | Missing imagery dates fall back safely | Provider test |
| 080-22 | Blue Marble fallback remains available | Provider test |
| 080-23 | Existing tile caches and local data are preserved | Before/after storage comparison |

## B. Full application audit — retain for later user-requested review

### Dashboard
- [ ] Default dashboard layout and reset
- [ ] Widget visibility and management
- [ ] Widget movement, resizing and persistence
- [ ] Global Activity map sizing
- [ ] Map Configuration position and sizing
- [ ] Data Synchronisation widget
- [ ] Operational Tools widget
- [ ] Event Reports widget
- [ ] Responsive layout at desktop, tablet and narrow widths

### Situation Map
- [ ] Every basemap style
- [ ] Flat and Globe Projection
- [ ] Map overlay selection
- [ ] Satellite imagery
- [ ] Terrain shading
- [ ] GEBCO depth / elevation
- [ ] Map language selection
- [ ] Zoom, pan, location and reset
- [ ] Radius drawing, editing, clearing and exports
- [ ] All event layers and visibility controls
- [ ] Category-specific clusters
- [ ] Cluster counts and event membership
- [ ] Individual event selection and source details
- [ ] Approved event icons and zoom-dependent sizing
- [ ] Aircraft acquisition at global, regional and local zooms
- [ ] Commercial aircraft classification and filtering
- [ ] Private / general aircraft classification and filtering
- [ ] Military aircraft classification and filtering
- [ ] Unknown aircraft classification and filtering
- [ ] Aircraft selection, pinning, unpinning and tracking
- [ ] Satellite selection, pinning, unpinning and tracking
- [ ] Space-station selection, pinning, unpinning and tracking
- [ ] Pinned-only filtering and clearing operations
- [ ] Orbital object position updates and stale-pin handling
- [ ] Map-style and orientation performance
- [ ] Cache reuse across styles and projections

### Statistics
- [ ] Country selection and search
- [ ] Indicator selection
- [ ] Historical observations and year labels
- [ ] Chart rendering and empty-data handling
- [ ] Source attribution and refresh

### Data
- [ ] Data-source catalogue
- [ ] Manual and scheduled synchronisation
- [ ] Aircraft source status and refresh
- [ ] Orbital catalogue status and refresh
- [ ] Cache status, inspection and retention
- [ ] Data export and diagnostics
- [ ] Provider errors and retry handling

### Other application pages
- [ ] Every navigation destination opens correctly
- [ ] Search and filtering
- [ ] Forms, validation and submission
- [ ] Tables, detail views and exports
- [ ] Settings and preference persistence
- [ ] Error, empty and offline states
- [ ] Browser reload and application restart behaviour

### Cross-application and release checks
- [ ] Microsoft Edge
- [ ] Chromium
- [ ] Local-first operation without cloud application APIs
- [ ] No regression in previously accepted functions
- [ ] No loss of SQLite records
- [ ] No loss of IndexedDB records
- [ ] No loss of existing map cache
- [ ] No unintended infrastructure acquisition
- [ ] Build artifact integrity and checksum
- [ ] User review and explicit MVP acceptance

## C. Release decision

The 0.8.0 build is a development candidate. Passing automated tests is not equivalent to user acceptance. The full register will be revisited after the user has tested the 0.8.0 candidate. The later MVP branch is `1.0`, and must not be created until the audit is complete and approved.
