# Context 0.6.5 — Map-style cache correction

## Objective
Correct the MapLibre style parsing failure observed in 0.6.4. The browser console reported `layers[n].layout.text-font[0]: string expected, boolean found`. The source defect was the use of a ternary expression inside the callback passed to `.some()`, causing `.some()` to return a boolean that was then stored as a font name.

## Implementation
- Centralise style-font normalisation in `normalizeMapStyleDefinition()`.
- Convert each declared `text-font` value to a valid string array, selecting the regular or bold Noto Sans face based on the source font names.
- Apply normalisation to newly fetched OpenFreeMap style JSON before it is cached or passed to MapLibre.
- Apply normalisation when reading persistent OpenFreeMap style JSON from IndexedDB; rewrite only the affected style record when malformed content is found.
- Apply normalisation to the dedicated map-style cache loader.
- Move dedicated style-definition cache keys from `:v3` to `:v4`, while migrating a valid legacy `:v3` record through the normaliser. Do not change the shared vector-tile/glyph/sprite provider cache version.
- Retain the existing IndexedDB database `context-local-cache-v1`, object store `datasets`, origin `http://127.0.0.1:8787`, geographic cache, raster cache, app data, SQLite data and browser profile.

## Regression coverage
- Use a realistic style fixture containing a symbol layer and multiple source font names.
- Deliberately poison the isolated test browser's cached style record with `text-font: [true]`.
- Reload the application and verify the cached value is repaired to an array containing only strings before MapLibre consumes it.
- Verify the style request is not repeated on the cache-reuse load.
- Keep Edge and Chromium browser acceptance, Python regression, SGP4, provider smoke and archive-integrity checks.

## Release boundary
This is a validation candidate. User acceptance remains required. Do not merge into `main` until the user confirms the map renders on their installation. No cache reset, full-world sync, infrastructure acquisition or change to the local origin is permitted.
