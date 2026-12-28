# Context 1.1 — development candidate

Context is a locally operated OSINT and situational-awareness application. It brings together publicly accessible information and presents it through a unified interface for research, monitoring and geographic analysis.

**Current development branch:** `context-1.1-dev`  
**Release status:** Development/validation candidate only. Context 1.1 has not been approved or published as a release.

## Core capabilities

- **Situation Map:** Interactive map of conflict records, terrestrial events, aerospace activity and mapped infrastructure.
- **Domain Query:** Research into domains and related publicly available information.
- **Commodities:** Commodity-market information and visualisation.
- **Currency:** Foreign-exchange information, market data and charts.
- **Statistics:** Country-level and global indicators.
- **News:** Aggregated news for situational awareness.
- **Data:** Source catalogue, synchronisation diagnostics, cache information and local profile transfer.

## Context 1.1 development scope

- Energy infrastructure: renewable and non-renewable generation, pipelines, refineries, substations, LNG terminals and storage facilities.
- Communications infrastructure: data centres, internet exchanges, telecom towers, submarine cables and landing stations.
- Transport infrastructure: airports/airfields, seaports/harbours and land border crossings.
- Supplemental public-domain airport/airfield points from OurAirports.
- Tiled aircraft acquisition across visible map bounds, source-aware aircraft metadata and improved military type classification.
- Composite terrestrial-event clusters.
- Standalone Windows desktop packaging using Tauri and WebView2, subject to successful Windows Actions validation.

## Operating principles

- **Free to use:** No subscription or paid API is required by the application.
- **Local-first:** Designed to run on the user's own computer.
- **Source-aware:** Data is attributed and subject to its actual licence and provider terms.
- **No fabricated coverage:** Missing records, source failures and partial coverage are distinguished from confirmed absence.
- **Preservation:** Existing data, caches, features and approved artwork are retained through version changes.

## Running the current source

The existing browser-launched development path remains available:

1. Extract `Source/App` to a local Windows folder.
2. Run `START.bat`.
3. Open the local application at `http://127.0.0.1:8787`.

The standalone Windows installer is being built and tested by the `Context 1.1 Windows desktop build` GitHub Actions workflow. Do not treat the installer as ready until that workflow succeeds and the user has tested the downloaded artefact.

## Data sources and limitations

Integrated sources include OpenStreetMap/Overpass, OurAirports and ADS-B.lol. These are not globally complete or guaranteed services. Public Overpass instances and ADS-B.lol apply request limits and may be temporarily unavailable. Context does not claim that an unreturned aircraft or infrastructure feature does not exist.

Read [the Context 1.1 source assessment](Docs/Development/CONTEXT_1.1_SOURCE_ASSESSMENT.md) for source licensing, coverage, provider limits, rejected sources and outstanding gaps.

## Development and release controls

- Requirements: [Context 1.1 mandate](Docs/Development/CONTEXT_1.1_MANDATE.md)
- Acceptance criteria: [Context 1.1 acceptance criteria](Docs/Development/CONTEXT_1.1_ACCEPTANCE_CRITERIA.md)
- Correction register: [Context 1.1 correction register](Docs/Development/CONTEXT_1.1_CORRECTION_REGISTER.md)
- Current status: [Context 1.1 implementation status](Docs/Development/CONTEXT_1.1_IMPLEMENTATION_STATUS.md)

Changes are made on `context-1.1-dev`. The protected `main` branch and published releases are not changed without explicit user approval.
