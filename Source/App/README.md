# Context 0.8.3 — OSINT

## Windows launch
1. Stop any running Context server before upgrading.
2. Extract the complete Context_0.8.3 folder to a new directory.
3. Copy your existing installation's data directory into the new folder. Do not overwrite your existing SQLite database or other user data with package contents.
4. Run START.bat.
5. Keep the terminal open while using Context.
6. Stop the local server with Ctrl+C.

The application continues to use http://127.0.0.1:8787. Keep the same Edge browser profile and origin.

## Historical 0.6.0 cache migration

The 0.8.3 candidate preserves existing IndexedDB infrastructure vector records, geographic tiles, raster imagery, map styles and local synchronisation history. Infrastructure display and acquisition are deferred in the core MVP, but cached records are retained for future activation. No IndexedDB records are deleted during the 0.8.3 startup path.

It does not clear the browser cache, reset IndexedDB, delete map tiles, remove NASA GIBS satellite imagery, terrain tiles, GEBCO bathymetry/elevation, or delete core event, aircraft or satellite data. It does not clear localStorage as a whole, the SQLite database, the data directory, or saved widget/layout preferences.

Do not manually clear site data and do not run a full-world synchronisation during this upgrade. If the selective migration reports an error, retain the existing browser profile and contact the build maintainer with the browser console and local server log.

## 0.6 core MVP scope

Only the previously accepted core layers appear in the Situation Map controls:

- Events: earthquakes, natural events, conflict records and global weather events.
- Aircraft & Space: aircraft and tracked orbital objects.
- Space Station Finder and Point Weather remain available.
- The map visibility footer remains independent of the Data Synchronization window.
- Currency and Commodities remain feature-complete as accepted in the preceding candidate.
- Statistics retains the chart interaction, axis and geography-brief improvements.

Infrastructure controls are removed from the core MVP interface. Infrastructure acquisition remains disabled. The implementation and priority research are retained for later, incremental reintroduction after core MVP acceptance.

## Validation status

This package is a 0.8.3 validation candidate. Consult BUILD_REPORT.md and the included acceptance register for automated results, live-provider results, unverified areas and user acceptance still pending.

## Data and cache preservation

- Preserve the existing data directory and SQLite database.
- Preserve the browser origin and Edge profile.
- Preserve unrelated geographic and raster caches.
- Do not run a full geographic synchronisation merely to install the update.


Application version: 0.8.3. The browser tab title and sidebar version label both display 0.8.3.
