# Context 0.5.1 — Geographic Synchronisation Design and Findings

## Source-confirmed causes in the 0.5.0 test branch

The existing code contains several independent causes of excessive work and unreliable estimates:

1. `INFRA_KEYS` contains 15 infrastructure layers, but `runInfrastructurePrefetch()` sets `active=[...INFRA_KEYS]`. It queues all 15 layers for every visible 18° × 12° tile, regardless of layer selection.
2. `loadInfrastructure()` creates two workers per layer. The map `moveend` handler loops over every infrastructure layer and calls it separately. With many layers enabled, this can multiply concurrency well beyond the two workers used by the top-level prefetch routine.
3. The server tries public Overpass endpoints sequentially, with a 45-second timeout per request. It has no provider cooldown, no Retry-After handling and no bounded exponential backoff.
4. There is no shared server-side provider semaphore or per-tile in-flight deduplication across browser tabs.
5. The server accepts responses up to 30 MB and truncates the converted element list to 3,000 without marking the result incomplete. A truncated FeatureCollection can therefore be cached as if complete.
6. The API does not expose upstream provider, raw response size, content type, elapsed time or retry metadata.
7. The browser can calculate serialized GeoJSON payload size after caching, but the sync panel does not show live upstream bytes per layer.
8. ETA is based on elapsed seconds per completed task. It treats a tiny point dataset and a large geometry-heavy dataset as equivalent work units.
9. The browser IndexedDB cache is persistent, but the Python API cache is process memory only. The current CelesTrak cache is also process memory only.

These are code findings, not a claim that every 0.5.0 warning was caused by one factor.

## Intended 0.5.1 behaviour

### Work selection and scheduling

- Only infrastructure layers enabled in Map Controls are eligible for automatic sync.
- Sync is scoped to the current viewport and selected layers.
- A single global browser scheduler handles startup, manual sync, layer activation and map movement. Map movement is debounced.
- A request is keyed by provider/layer/bbox. Duplicate in-flight work is joined or skipped.
- The server applies provider-specific concurrency limits, so multiple browser tabs cannot multiply requests without limit.
- No selected infrastructure layers means no Overpass requests.

### Provider resilience

- Try a provider only when it is not cooling down and its concurrency slot is available.
- Record HTTP status, Retry-After, content type, Content-Length, received bytes, elapsed time, retry count and a safe response excerpt.
- Apply bounded exponential backoff with jitter for 429/502/503/504 and transport failures.
- Respect a longer provider-supplied Retry-After value.
- Do not retry the same failed provider repeatedly in one task.
- Do not wait indefinitely for a provider in cooldown; report the next eligible retry time.
- Valid empty FeatureCollections are successful results. HTML, malformed JSON, Overpass remarks/errors, truncated data and provider failures are not.

### Oversized responses and cache integrity

- Apply a documented maximum response size and feature threshold.
- If the provider response is demonstrably too large or the result exceeds the feature threshold, return a split request instruction instead of truncating it.
- Split the bounding box into child tiles only up to a bounded minimum size/depth.
- Store successful child tiles under independent IndexedDB keys and a parent manifest. On the next run, reuse completed children and queue only missing/failed children.
- If a response remains oversized at the minimum size, mark it as deferred/too large and identify the layer and tile. Do not silently omit features.
- Never replace a valid cached FeatureCollection with a failed, malformed, HTML, truncated or stale response.

### Byte and progress accounting

For every successful layer/tile, retain:
- upstream response bytes received;
- provider-declared Content-Length, when supplied;
- processed GeoJSON serialized byte size;
- browser cached payload byte estimate;
- feature count;
- elapsed request time;
- provider and response metadata.

The interface distinguishes:
- upstream bytes: measured from the provider response body;
- processed bytes: exact UTF-8 size of the serialized GeoJSON representation;
- IndexedDB payload estimate: serialized JSON estimate, not a claim about physical storage allocation;
- origin storage usage: browser-reported estimate from `navigator.storage.estimate()`.

The sync panel shows per-layer:
- cached MB;
- bytes downloaded in this run;
- processed/cached MB;
- features;
- child/root tiles complete versus total;
- current provider/status and retries.

### ETA

- Task count and byte count are separate progress measures.
- Estimate remaining bytes from previously measured average payload size for the same layer and tile class.
- Estimate transfer time from measured byte throughput, not seconds per task.
- If a layer has no useful sample, mark its remaining size unknown.
- Until there is sufficient throughput/size information, show “Measuring” or “Unknown”.
- Do not promise a fixed total duration before an actual measured run.

## Initial layer-size assessment

No trustworthy ranking of the 15 infrastructure layers by size can be inferred from the current source alone. Geometry density varies substantially by geographic tile. Power lines, fibre networks, pipelines and submarine cables may be geometry-heavy, but that is only a hypothesis until byte counts are collected.

The corrective build must collect measurements first. Do not delete layers or permanently reduce coverage based on guesses. Users can defer heavy layers by leaving them disabled while other selected layers sync.

## Raster imagery is separate

NASA GIBS, terrain and GEBCO are raster tile requests, not Overpass vector queries. They have separate cache keys and size/expiry behaviour. Their byte totals must be reported separately from vector infrastructure.

## CelesTrak is separate

CelesTrak station and visual-object catalogues are not Overpass infrastructure. They must have a persistent local cache, separate group requests and a two-hour minimum update policy. The visual catalogue should be retrieved only when the orbital-object layer is requested. The smaller CSV format may be converted to OMM objects only after a verified satellite.js parsing test.

## Verification boundary

The source code establishes the queue and retry defects. It does not establish the exact number of tasks or bytes in the user's existing browser cache. That requires the new runtime diagnostics on the user's existing Edge profile and origin. Do not ask the user to clear IndexedDB or run a full sync to gather the measurements.
