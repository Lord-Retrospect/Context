# Context 0.6.4 — Build report

Status: development candidate; automated and live-provider validation pending.

## Scope

This corrective build prioritises reliable Situation Map startup, base-map rendering and persistent caching of map styles and geographic resources. It does not add infrastructure acquisition or change the feature scope of other pages.

## Corrective work

- MapLibre GL JS is served from a version-pinned local vendor bundle rather than a runtime CDN import. The matching module worker and CSS are packaged alongside it.
- Satellite propagation is loaded independently and asynchronously. Failure to load that optional dependency must not abort application startup or prevent the base map and unrelated pages from loading.
- The local server explicitly serves .mjs files with a JavaScript MIME type.
- Style, source, vector tile, glyph and sprite resources continue through the persistent IndexedDB cache protocol.
- Cache reuse requires a matching provider/cache version and unexpired entry. Map dependencies reject empty and HTML error payloads before caching.
- Map initialization and style errors remain visible in diagnostics; Sync Now must report map preparation as failed/skipped when the base style is not ready.
- The existing IndexedDB database context-local-cache-v1, object store datasets, browser origin http://127.0.0.1:8787, user data directory and SQLite database are preserved.

## Validation status

Not yet validated. This report will be updated from the actual 0.6.4 workflow results. The candidate will not be packaged as installable until Edge and Chromium browser tests, regression tests, map cache tests, provider checks and ZIP integrity checks complete.

## Acceptance boundary

A browser canvas alone is insufficient. Acceptance requires a rendered base style, successful style resource requests, cache writes and cache reuse on a subsequent load, and successful map data-layer rendering over the loaded basemap. Live-provider availability on the user's machine remains a separate user acceptance check.
