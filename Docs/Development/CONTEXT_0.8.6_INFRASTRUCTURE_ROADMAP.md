# Context 0.8.6 — infrastructure roadmap (deferred)

**Execution status:** Planning only. Infrastructure acquisition remains disabled. This document does not authorise network requests, cache writes or map-layer activation.

## Approved taxonomy

### Energy
- Power stations
- Solar farms
- Wind farms
- Hydroelectric facilities
- Electrical substations
- Oil/gas pipelines
- Refineries
- LNG terminals
- Selected major oil/gas storage terminals

### Transport
- Seaports
- Major harbours
- Airports
- Airfields
- Land border crossings
- Inland freight/container terminals remain deferred.
- Assess whether airport and airfield features are redundant with the basemap before implementing a dedicated layer.

### Communications
- Submarine cables
- Cable landing stations
- Internet exchange points
- Data centres
- Selected telecom towers
- Terrestrial fibre is deferred pending source and licensing review.
- BGP/AS records describe networks and are not physical infrastructure assets.

## Exclusions
Roads, railways, generic bridges, fuel stations, electricity transmission lines, and BGP/AS as physical assets.

## Provisional implementation order
1. Transport
2. Energy
3. Communications

The order may change after source, coverage, licensing and performance evidence is reviewed.

## Evidence required before each layer checkpoint
Record feature count, geometry types, vertex counts, download size, geographic coverage, update cadence, cache size and expiry, provider attribution, licensing/redistribution conditions, basemap redundancy and measured rendering/performance impact. Each layer requires its own explicit checkpoint and acceptance decision.

## Non-negotiable controls
- Keep `MVP_INFRASTRUCTURE_ENABLED=false`.
- Preserve existing deferred infrastructure cache records.
- Retain the exact runtime message: “Deferred infrastructure cache records preserved; acquisition remains disabled.”
- Do not request new infrastructure data or populate new layers in 0.8.6.
