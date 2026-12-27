# Context 0.8.8 — Infrastructure Data Source Assessment

The runtime acquisition path uses public OpenStreetMap data through the existing multi-provider Overpass client. It does not require a paid API key or subscription, but Overpass is a shared community service with rate limits, provider outages and variable geographic completeness.

The 0.8.8 implementation maps the new layer keys to explicit OSM tag queries. Specialist energy assets are sparsely or inconsistently tagged; records may therefore be absent even where facilities exist. Submarine cable queries require underwater/undersea location tags or the submarine-cable seamark classification. Local imports remain available for specialist public datasets.

OpenStreetMap data is ODbL and requires appropriate attribution/share-alike compliance. Imported specialist datasets retain their own licence terms. A future Global Energy Monitor connector requires separate source-specific licence, update-frequency and redistribution review. No paid API is introduced.
