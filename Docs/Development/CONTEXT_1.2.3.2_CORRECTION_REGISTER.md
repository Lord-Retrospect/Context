# Context 1.2.3.2 correction register

Branch `context-1.2.3.2-dev`, from `e22d726`. Development validation candidate; no release approval.

| Defect | Root cause | Correction |
|---|---|---|
| Fallback overlays 502 | Snapshot manifest resolved inside the PyInstaller temp folder | Resolve from the application folder (`netutil.APP_DIR`) |
| Catalogue, preflight, Empire details 502/503 | Likely certificate verification with plain `urlopen` (unconfirmed on the user's machine) | Shared verified-TLS fallback; `cacert.pem` now packaged |
| Coverage limited to old cache | Map is local-only and the only global fill path was failing | DOWNLOAD ALL GLOBAL DATA with per-packet progress and resume |
| Spaceports missing | Wikidata path disabled; site relations skipped | Wikidata and OurAirports datasets in the master download; site relations imported |
| Import aborts | One bad geometry raised | Skipped and counted |
| Viewport bias | Capped queries had no ordering | Pseudo-random sampling order |
| Cluster count hidden, ring colours | Icon drawn above count; separate colour list | Count moved above a smaller icon; rings match artwork |
| Spaceport icon size | 128 px image at pixel ratio 2 | 48 px nominal like other icons |
| Empire overlays | One style; fallback only when nothing else visible | Palette per polity; both sources drawn |
| Stale selection, language, heraldry | Selection kept across years; local name preferred; dated emblems only | Selection cleared; English preferred; undated emblem/flag shown and labelled |

Remaining: progress rows are per regional packet (each packet holds all layers), not per layer.
Database growth is unmeasured. Airports from OpenStreetMap and OurAirports may appear twice.
User testing pending.

## Follow-up review and implementation

The following additional corrections were applied after reviewing the pushed 1.2.3.2 work:

- Windows lifecycle workflow now searches for the 1.2.3.2 server-start log entry rather than the stale 1.2.3.1 entry. The previous Windows lifecycle run built and packaged successfully but failed during lifecycle validation; the stale matcher was identified in the failing step. The correction awaits a successful rerun.
- Infrastructure cluster icons were reduced and moved farther from the count label. The count is positioned below the icon. The cluster ring now uses the approved per-category colour register and is explicitly refreshed on an existing layer, preventing an earlier cached brown stroke from persisting.
- Added the missing Data Centres ring colour.
- Retired the visible regional-select acquisition controls from the Offline Data Manager. The whole-globe master action is now the only visible bulk-acquisition entry point. The legacy regional controls remain hidden in the document for compatibility with existing handlers and regression checks.
- The master acquisition progress rows now show each packet's completion percentage beneath its progress bar. Where a source does not publish a packet size, the interface says so rather than inventing one.
- Empire detail metadata now prefers English Wikidata labels for the polity name and historical name, restricts displayed aliases and linked entity labels to verified English labels, and explicitly identifies source-language names when no English name is available. Cache schema was incremented to invalidate older cached multilingual records.

## Verified repository and CI observations

- Starting 1.2.3.2 branch commit before follow-up work: `1ed026977acf295ebfc2708f9d25268cb42c686f`.
- Latest follow-up changes are on `context-1.2.3.2-dev`; verify the current HEAD before each subsequent change.
- At the starting commit, Linux validation run #4 passed syntax, unit/regression, Node, Chromium, Edge and Empire browser checks. The live provider checks were separately reported and were not all successful.
- At the starting commit, Windows build run #4 compiled the desktop application, created the portable package and installer, verified package contents and checksums, and passed portable launch/health checks. The upgrade lifecycle step failed because its log matcher still expected the 1.2.3.1 startup prefix. The Windows artifact uploaded from that failed run is not a fully validated build.
- Live Geofabrik preflight measured 149 non-overlapping regional packets totalling 84,352,907,771 bytes (approximately 84.35 GB), with the largest packet measured at 8,003,638,888 bytes (approximately 8.00 GB). No PBF packet was downloaded or imported during that smoke test.
- Live infrastructure checks passed for the sampled Florida and Russia airport, seaport and pipeline locations. The Turkey Point nuclear sample returned two reactor records and Florida Power & Light, but did not return a feature with the expected Turkey Point name; this remains an unresolved classification/name-matching check.
- Spaceport source checks returned representative site records, but Overpass rate limiting/timeouts were also recorded. The smoke test did not prove application map rendering.
- Empire browser smoke tests passed their tested viewport/date-filter checks. The 666 BCE supplemental boundary fallback uses the nearest published 675 BCE snapshot and must remain labelled approximate.

## Remaining validation and limitations

1. Run the latest Linux and Windows workflows after all follow-up commits; inspect the exact job logs and require a successful Windows lifecycle run.
2. Perform an actual small regional PBF download, checksum verification, import, persisted SQLite query and restart/reuse test. Synthetic import fixtures and catalogue size checks are not a substitute.
3. Do not claim whole-globe acquisition has been completed until the master action has acquired and imported its full packet plan. The measured plan is approximately 84.35 GB compressed and consists of 149 packets, each within the 9 GB per-operation ceiling.
4. Geofabrik distributes regional PBF packets containing multiple OSM feature categories. It does not publish independently compressed global packet sizes for seaports, airports, energy, data centres and other OSM categories. The UI therefore reports the actual regional packet sizes and separately reports independent worldwide datasets; it must not fabricate category-specific compressed sizes.
5. Final SQLite growth and temporary processing-space requirements remain unmeasured until a representative PBF import is benchmarked.
6. Confirm spaceport markers and all infrastructure layers in the actual application map after data has been imported.
7. Validate the English Empire display and heraldry against live selected entities, including cases without a linked Wikidata English label or reusable heraldry.
8. User acceptance remains pending. No release approval has been granted.

## 2027-01-01 continuation

- Fixed the failing Linux validation at `bb750b5`: Wikidata nuclear capacity was requested as a raw amount in whatever unit the editor used, with no reliable unit label. The query now requests the SI-normalised quantity (watts) and the interface shows MW. Cache schema incremented; row limit raised from 2,000 to 20,000 so multi-valued rows cannot silently drop plants.
- Added a live worldwide nuclear catalogue smoke test (`Tests/nuclear_live_smoke.py`) to Linux validation. Its result must be read from the workflow run.

- Windows run 53085947970: build, packaging and upgrade lifecycle passed; the clean-install step failed because the app did not act on a close message. The log shows no close request reached the application. Likely cause (not confirmed): the message was posted while the window was still being set up. The clean-install test now waits for the "window opened" log entry before closing. A close clicked during the first seconds of startup could therefore be ignored; this is listed as a limitation to check by hand.
- Windows run 53087359664: failed earlier, in the portable launch check (no browser-opened marker), a step that had passed in the two previous runs. `START.bat` treated "no new process returned" as a failure to open the browser, which Windows also does when the URL is handed to an already-running browser (the likely cause, not confirmed on the runner). It now fails only if the launch itself raises an error, and the check allows 30 seconds.
- Windows run 53088869486: the portable check passed; the upgrade lifecycle showed the same unanswered close as the clean-install case. The same wait for the "window opened" entry now applies there. A failure after that wait would indicate an application defect rather than test timing.
