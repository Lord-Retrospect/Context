from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "map-provider-checks.json"
USER_AGENT = "ContextLocal/0.8.1 (map provider compatibility smoke test)"
STYLES = {
    "dark": "https://tiles.openfreemap.org/styles/dark",
    "standard": "https://tiles.openfreemap.org/styles/liberty",
    "bright": "https://tiles.openfreemap.org/styles/bright",
    "light": "https://tiles.openfreemap.org/styles/positron",
    "field": "https://tiles.openfreemap.org/styles/fiord",
    "3d-buildings-base": "https://tiles.openfreemap.org/styles/liberty",
    "topographical-base": "https://tiles.openfreemap.org/styles/bright",
}
checks = []
style_docs = {}

def fetch(url: str, accept: str = "application/json,*/*;q=0.8", timeout: int = 18):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(12_000_001)
        if len(data) > 12_000_000:
            raise RuntimeError("response exceeded 12 MB smoke-test cap")
        return response.status, response.headers.get("Content-Type", ""), response.headers, data

def record(name: str, url: str, check):
    try:
        status, mime, detail = check()
        checks.append({
            "name": name, "url": url, "status": "passed",
            "http_status": status, "content_type": mime, "detail": detail,
        })
    except Exception as exc:
        checks.append({"name": name, "url": url, "status": "failed", "error": str(exc)})

for style_name, style_url in STYLES.items():
    def check_style(name=style_name, url=style_url):
        status, mime, _, data = fetch(url)
        if status != 200 or "json" not in mime.lower():
            raise RuntimeError(f"expected HTTP 200 JSON; received {status} {mime}")
        definition = json.loads(data)
        if definition.get("version") != 8 or not definition.get("layers") or not definition.get("sources"):
            raise RuntimeError("style document is missing version 8, layers or sources")
        style_docs[name] = definition
        return status, mime, f"{len(definition['layers'])} layers; {len(definition['sources'])} sources"
    record(f"style:{style_name}", style_url, check_style)

base_style = style_docs.get("dark") or next(iter(style_docs.values()), None)
if base_style:
    sprite = base_style.get("sprite")
    if sprite:
        for suffix, expected in ((".json", "json"), (".png", "png")):
            url = sprite + suffix
            def check_sprite(resource_url=url, expected_type=expected):
                status, mime, _, data = fetch(resource_url, "application/json,image/png,*/*;q=0.8")
                valid = "json" in mime.lower() if expected_type == "json" else mime.lower().startswith("image/png")
                if status != 200 or not valid or not data:
                    raise RuntimeError(f"unexpected sprite response: HTTP {status}, {mime}")
                if expected_type == "json":
                    json.loads(data)
                return status, mime, f"{len(data)} bytes"
            record(f"sprite{suffix}", url, check_sprite)

    glyph_template = base_style.get("glyphs")
    font_names = []
    for layer in base_style.get("layers", []):
        layout = layer.get("layout") or {}
        fonts = layout.get("text-font")
        if isinstance(fonts, list):
            font_names.extend(str(font) for font in fonts)
    original_font = next((font for font in font_names if font), "Open Sans Regular")
    # Match the font-stack substitution performed by the app before MapLibre requests glyphs.
    app_font = "Noto Sans Bold" if "bold" in original_font.lower() else "Noto Sans Regular"
    if glyph_template:
        glyph_url = glyph_template.replace("{fontstack}", urllib.parse.quote(app_font, safe="")).replace("{range}", "0-255")
        def check_glyph():
            status, mime, _, data = fetch(glyph_url, "application/x-protobuf,*/*;q=0.8")
            if status != 200 or not data or "html" in mime.lower():
                raise RuntimeError(f"expected glyph PBF; received HTTP {status}, {mime}")
            return status, mime, f"{len(data)} bytes for {app_font}"
        record("glyphs:0-255", glyph_url, check_glyph)

    for source_name, source in base_style.get("sources", {}).items():
        if source.get("type") != "vector":
            continue
        tilejson_url = source.get("url")
        if tilejson_url:
            def check_tilejson(url=tilejson_url):
                status, mime, _, data = fetch(url)
                tilejson = json.loads(data)
                templates = tilejson.get("tiles") or []
                if not templates:
                    raise RuntimeError("vector TileJSON has no tile templates")
                template = templates[0]
                tile_url = (template.replace("{z}", "2").replace("{x}", "2")
                            .replace("{y}", "1").replace("{-y}", "2"))
                tile_status, tile_mime, _, tile_data = fetch(tile_url, "application/x-protobuf,*/*;q=0.8")
                if tile_status != 200 or not tile_data or "html" in tile_mime.lower():
                    raise RuntimeError(f"sample vector tile failed: HTTP {tile_status}, {tile_mime}")
                return tile_status, tile_mime, f"TileJSON HTTP {status}; sample tile {len(tile_data)} bytes"
            record(f"vector-tile:{source_name}", tilejson_url, check_tilejson)
        elif source.get("tiles"):
            template = source["tiles"][0]
            tile_url = template.replace("{z}", "2").replace("{x}", "2").replace("{y}", "1").replace("{-y}", "2")
            def check_tile(url=tile_url):
                status, mime, _, data = fetch(url, "application/x-protobuf,*/*;q=0.8")
                if status != 200 or not data or "html" in mime.lower():
                    raise RuntimeError(f"sample vector tile failed: HTTP {status}, {mime}")
                return status, mime, f"{len(data)} bytes"
            record(f"vector-tile:{source_name}", tile_url, check_tile)
        break

today = datetime.now(timezone.utc).date()
nasa_wmts_base = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
nasa_layer = "VIIRS_SNPP_CorrectedReflectance_TrueColor"
nasa_matrix = "GoogleMapsCompatible_Level9"
nasa_start = (today - timedelta(days=60)).isoformat()
nasa_end = today.isoformat()
nasa_domain_url = f"{nasa_wmts_base}1.0.0/{nasa_layer}/default/{nasa_matrix}/all/{nasa_start}--{nasa_end}.xml"
nasa_available_dates = []

def check_nasa_time_domain():
    import xml.etree.ElementTree as ET
    status, mime, _, data = fetch(nasa_domain_url, "application/xml,text/xml,*/*;q=0.8")
    if status != 200 or not data or "xml" not in mime.lower():
        raise RuntimeError(f"expected WMTS DescribeDomains XML; received HTTP {status}, {mime}")
    root = ET.fromstring(data)
    domains = [node.text.strip() for node in root.iter()
               if node.tag.rsplit("}", 1)[-1] == "Domain" and node.text and node.text.strip()]
    dates = set()
    for domain in domains:
        for period in domain.split(","):
            parts = period.strip().split("/")
            if len(parts) == 3 and parts[2].upper() == "P1D":
                try:
                    cursor = datetime.fromisoformat(parts[0]).date()
                    finish = datetime.fromisoformat(parts[1]).date()
                    while cursor <= finish and len(dates) < 90:
                        dates.add(cursor.isoformat())
                        cursor += timedelta(days=1)
                except ValueError:
                    continue
            elif len(parts) == 1:
                try:
                    dates.add(datetime.fromisoformat(parts[0]).date().isoformat())
                except ValueError:
                    continue
    nasa_available_dates[:] = sorted((d for d in dates if d <= today.isoformat()), reverse=True)
    if not nasa_available_dates:
        raise RuntimeError("NASA DescribeDomains returned no usable VIIRS dates in the requested 60-day window.")
    return status, mime, f"{len(nasa_available_dates)} available daily dates; latest {nasa_available_dates[0]}"

record("overlay:NASA GIBS VIIRS temporal domain", nasa_domain_url, check_nasa_time_domain)

def check_nasa_overlay():
    errors = []
    # The map opens over the eastern Atlantic/Africa; probe a valid zoom-one tile
    # in that view, not the invalid/fragile zoom-zero world tile.
    tile_path = f"{nasa_matrix}/1/0/1.jpg"
    for day in nasa_available_dates[:14]:
        url = f"{nasa_wmts_base}{nasa_layer}/default/{day}/{tile_path}"
        try:
            status, mime, _, data = fetch(url, "image/jpeg,*/*;q=0.8")
            if status == 200 and mime.lower().startswith("image/jpeg") and data:
                return status, mime, f"{len(data)} bytes; NASA GIBS VIIRS imagery for advertised date {day}; zoom-one viewport tile"
            errors.append(f"{url}: HTTP {status} {mime}")
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    fallback_urls = [
        (f"{nasa_wmts_base}{nasa_layer}/default/default/{tile_path}", "VIIRS default date"),
        (f"{nasa_wmts_base}BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/1/0/1.jpeg", "Blue Marble static fallback"),
    ]
    for url, label in fallback_urls:
        try:
            status, mime, _, data = fetch(url, "image/jpeg,*/*;q=0.8")
            if status == 200 and mime.lower().startswith("image/jpeg") and data:
                return status, mime, f"{len(data)} bytes; NASA GIBS {label} WMTS imagery"
            errors.append(f"{url}: HTTP {status} {mime}")
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    raise RuntimeError("No usable NASA GIBS VIIRS or Blue Marble WMTS tile: " + "; ".join(errors[-10:]))

record("overlay:NASA GIBS WMTS", nasa_wmts_base, check_nasa_overlay)
overlay_urls = {
    "Terrain RGB": "https://elevation-tiles-prod.s3.amazonaws.com/terrarium/2/2/1.png",
    "GEBCO WMS": "https://wms.gebco.net/mapserv?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=gebco_latest_3&STYLES=&FORMAT=image/jpeg&SRS=EPSG:3857&WIDTH=256&HEIGHT=256&BBOX=0,-10018754,10018754,0",
}
for name, url in overlay_urls.items():
    def check_overlay(resource_url=url):
        status, mime, _, data = fetch(resource_url, "image/avif,image/webp,image/png,image/jpeg,*/*;q=0.8")
        if status != 200 or not mime.lower().startswith("image/") or not data:
            raise RuntimeError(f"expected image response; received HTTP {status}, {mime}")
        return status, mime, f"{len(data)} bytes"
    record(f"overlay:{name}", url, check_overlay)

report = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "scope": "One request per configured style and representative sprite, glyph, vector-tile and raster-overlay resource. This is not a complete regional tile-availability test.",
    "passed": sum(item["status"] == "passed" for item in checks),
    "failed": sum(item["status"] == "failed" for item in checks),
    "checks": checks,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
if report["failed"]:
    sys.exit(1)
