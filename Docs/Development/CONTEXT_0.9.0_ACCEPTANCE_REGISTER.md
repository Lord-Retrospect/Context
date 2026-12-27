# Context 0.9.0 — acceptance register

| ID | Acceptance criterion | Automated evidence | Status |
|---|---|---|---|
| MAP-01 | Point/line/polygon geometry filters use valid MapLibre expression syntax | Python source assertions + browser layer registration | Pending final CI |
| MAP-02 | Infrastructure GeoJSON registers point, line and fill layers | Browser fixture GeoJSON test | Pending final CI |
| UI-01 | Layer controls are left-aligned and single-column | CSS/source assertions + browser geometry test | Pending final CI |
| UI-02 | No horizontal overflow in map controls | Browser computed-layout assertion | Pending final CI |
| ICON-01 | Ports, Energy and Comms leaf layers show atlas icons beside checkboxes | Browser DOM assertion | Pending final CI |
| ICON-02 | Layer-control icons render at 30 CSS px | Browser computed-style assertion | Pending final CI |
| ICON-03 | Map markers scale progressively with zoom | Source assertions; visual acceptance remains user-tested | Pending final CI |
| DATA-01 | Existing cache and user data are preserved | Static checks; no destructive reset added | Pending final CI |
| DATA-02 | Viewport Overpass and local import paths remain enabled | Regression and package smoke checks | Pending final CI |
| PKG-01 | ZIP integrity and required files pass | Package workflow | Pending final CI |
| PKG-02 | Extracted package launches and health endpoint reports 0.9.0 | Extracted launch smoke | Pending final CI |

Live provider availability is reported separately and does not follow from fixture-based rendering tests. User acceptance is pending.
