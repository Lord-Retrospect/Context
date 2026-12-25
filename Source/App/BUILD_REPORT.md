# Context 0.6.3 — Build report

Implementation candidate. Automated validation is pending. Do not install until the 0.6.3 workflow completes and uploads the candidate archive.

## Version identity
- Version: 0.6.3.
- Branch: \`context-0.6.3-dev\`.
- Base: \`context-0.6.2-dev\` at \`88c6758fca2f46b8106aa1edc5a27f6b23f89d1c\`.
- \`main\` remains unchanged.

## Corrective changes
- MapLibre is constructed immediately with the selected OpenFreeMap style URL; initial map creation no longer waits on a separate style fetch.
- OpenFreeMap Style requests now use the persistent \`ctxcache\` protocol alongside source, tile, glyph and sprite requests.
- Style-catalog inspection has a bounded 12-second fetch timeout.
- Style switching sends the provider URL through MapLibre's request pipeline.
- WebGL 2 support and constructor failures are surfaced explicitly; map resource errors are retained in debug diagnostics.
- Sync Now now exposes a real progress bar and stage reporting. It waits for base map readiness and explicitly reports map preparation as skipped when the base map is unavailable.
- Visible Dashboard Windows group controls now flow horizontally and wrap.

## Data preservation
- No IndexedDB database or object store replacement.
- No cache clearing.
- Keep \`context-local-cache-v1\` / \`datasets\`, existing Edge profile and origin \`http://127.0.0.1:8787\`.
- Infrastructure remains deferred.
