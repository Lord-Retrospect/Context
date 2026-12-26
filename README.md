# Context

Context is a locally operated OSINT (Open-Source Intelligence) and situational-awareness application. It brings together publicly accessible information and presents it through a unified interface for research, monitoring and geographic analysis.

## Core capabilities

- Situation Map: Interactive map for events, aircraft, orbital objects and location-specific weather.
- Domain Query: Research into domains and related publicly available information.
- Commodities: Commodity-market information and visualisations.
- Currency: Foreign-exchange information, market data and visualisations.
- Statistics: Country-level and global indicators presented through charts and summaries.
- Events: Earthquake, natural-event and weather-alert reporting.
- News: Aggregated news for monitoring and situational awareness.
- Data: Access to collected datasets, local-cache diagnostics and offline infrastructure imports.

Ports, Energy Infrastructure and Comms Infrastructure layers are available through locally imported public datasets. The 0.8.7 infrastructure import path does not call third-party runtime APIs; downloaded files remain local and are not bundled with the application.

## Operating principles

- Free to use: No subscription is required.
- Locally operated: Designed to run on the user's own computer.
- Public-source based: Data sources, attribution, provider terms and limitations must be documented.
- Local-first: Preserve user data and useful local caches across upgrades.
- No paid data dependencies: Do not introduce mandatory paid APIs or subscriptions.
