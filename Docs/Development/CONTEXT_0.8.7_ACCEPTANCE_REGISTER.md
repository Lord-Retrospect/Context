# Context 0.8.7 — acceptance register

| Area | Acceptance condition | Evidence/status |
|---|---|---|
| Baseline | Branch created from verified 0.8.6 head | Pass — baseline `63fbf167` |
| Ports | Three layers in approved order | Pending browser/data import validation |
| Energy | Renewable, Non-renewable and Energy Transfer hierarchy and exact child order | Pending browser/data import validation |
| Comms | Five layers in approved order | Pending browser/data import validation |
| Data import | GeoJSON/CSV import, provenance and local persistence | Implementation authored; tests pending |
| No runtime infra API | New infrastructure layers use only local imports | Implementation authored; runtime verification pending |
| Geometry | Points and line assets render with correct geometry | Pending |
| Events | Events between Statistics and News; three report panels moved | Implementation authored; browser validation pending |
| Conflict | Conflict reports remain in Situation Map | Implementation authored; browser validation pending |
| Tracking | Visible stop control; reset clears target | Implementation authored; browser validation pending |
| Language | English default; style readiness reapplication | Implementation authored; browser validation pending |
| Accessibility | No interactive descendants inside summary | Implementation authored; browser validation pending |
| Layout | Compact responsive headers and controls | CSS authored; browser validation pending |
| Preservation | Existing user data/cache retained | Static safeguards present; automated validation pending |
| Browsers | Edge and Chromium acceptance | Pending |
| Regression | Python and JavaScript tests | Pending |
| Package | Required files, data exclusion, ZIP integrity, checksum, clean extraction and local launch smoke test | Pending |
| User acceptance | Upgrade and test using existing profile/data | Pending user testing |

No automated or live validation result should be marked passed until the corresponding GitHub Actions job and logs have been inspected.
