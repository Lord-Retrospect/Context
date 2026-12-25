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
UA = "ContextLocal/0.6.4 (map provider compatibility smoke test)"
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

def fetch(url: str, accept: str = "application/json,*/*;q=0.8", timeout: int = 18):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = response.read(12_000_001)
        if len(data) > 12_000_000:
            raise RuntimeError("response exceeded 12 MB smoke-test cap")
        return response.status, response.headers.get("Content-Type", ""), response.headers, data

def record(name: str, url: str, fn):
    try:
        status, mime, detail = fn()
        checks.append({"name": name, "url": url, "status": "passed", "http_status": status, "content_type": mime, "detail": detail})
    except Exception as exc:
        checks.append({"name": name, "url": url, "status": "failed", "error": str(exc)})

style_docs = {}
for name, url in STYLES.items():
    def check_style(url=url, name=name):
        status, mime, headers, data = fetch(url)
        if status != 200 or "json" not in mime.lower():
            raise RuntimeError(f"expected HTTP 200 JSON; got {status} {mime}")
        doc = json.loads(data)
        if doc.get("version") != 8 or not doc.get("layers") or not doc.get("sources"):
            raise RuntimeError("style JSON missing version 8, layers or sources")
        style_docs[name] = doc
        return status, mime, f"{len(doc['layers'])} layers; {len(doc['sources'])} sources"
    record(f"style:{name}", url, check_style)

base = style_docs.get("dark") or next(iter(style_docs.values()), None)
if base:
    sprite = base.get("sprite")
    if sprite:
        for suffix, accept in ((".json", "application/json"), (".png", "image/png")):
            url = sprite + suffix
            record(f"sprite{suffix}", url, lambda url=url, accept=accept: (
                (lambda status, mime, headers, data: (status, mime, f"{len(data)} bytes"))(*fetch(url, accept))
                if (lambda result: result[0] == 200 and (("json" in result[1].lower()) if suffix == ".json" else result[1].lower().startswith("image/png")))(fetch(url, accept))
                else (_ for _ in ()).throw(RuntimeError("unexpected sprite response"))
            ))
    glyph_template = base.get("glyphs")
    fonts = []
    for layer in base.get("layers", []):
        fonts.extend(layer.get("layout", {}).get("text-font", []) if isinstance(layer.get("layout", {}).get("text-font", []), list) else [])
    font = next((str(x) for x in fonts if x), "Noto Sans Regular")
    font = "Noto Sans Bold" if "bold" in font.lower() else "Noto Sans Regular"
    if glyph_template:
        glyph_url = glyph_template.replace("{fontstack}", urllib.parse.quote(font, safe="")).replace("{range}", "0-255")
        def check_glyph():
            status, mime, headers, data = fetch(glyph_url, "application/x-protobuf,*/*;q=0.8")
            if status != 200 or not data or "html" in mime.lower():
                raise RuntimeError(f"expected glyph PBF; got {status} {mime}")
            return status, mime, f"{len(data)} bytes for {font}"
        record("glyphs:0-255", glyph_url, check_glyph)
    for source_name, source in base.get("sources", {}).items():
        if source.get("type") != "vector":
            continue
        tilejson_url = source.get("url")
        if tilejson_url:
            def check_tilejson(url=tilejson_url):
                status, mime, headers, data = fetch(url)
                payload = json.loads(data)
                if not payload.get("tiles"):
                    raise RuntimeError("vector TileJSON has no tile templates")
                return status, mime, f"{len(payload['tiles'])} tile templates"
            record(f"tilejson:{source_name}", tilejson_url, check_tilejson)
        break

yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()
overlays = {
    "NASA GIBS": f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_SNPP_CorrectedReflectance_TrueColor/default/{yesterday}/GoogleMapsCompatible_Level9/2/1/2.jpg",
    "Terrain RGB": "https://elevation-tiles-prod.s3.amazonaws.com/terrarium/2/2/1.png",
    "GEBCO WMS": "https://wms.gebco.net/mapserv?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=gebco_latest_3&STYLES=&FORMAT=image/jpeg&SRS=EPSG:3857&WIDTH=256&HEIGHT=256&BBOX=0,-10018754,10018754,0",
}
for name, url in overlays.items():
    def check_image(url=url):
        status, mime, headers, data = fetch(url, "image/avif,image/webp,image/png,image/jpeg,*/*;q=0.8")
        if status != 200 or not mime.lower().startswith("image/") or not data:
            raise RuntimeError(f"expected image response; got {status} {mime}")
        return status, mime, f"{len(data)} bytes"
    record(f"overlay:{name}", url, check_image)

result = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "scope": "One public endpoint smoke request per style/overlay; not a full tile-grid or geographic availability test.",
    "passed": sum(x["status"] == "passed" for x in checks),
    "failed": sum(x["status"] == "failed" for x in checks),
    "checks": checks,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
if result["failed"]:
    sys.exit(1)
