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
