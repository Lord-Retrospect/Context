"""Bounded live smoke test for OpenHistoricalMap; no bulk or global data is downloaded."""
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "Mozilla/5.0 (compatible; Context/1.2.1 source verification)"
REFERER = "https://www.openhistoricalmap.org/"
TILEJSON_URL = "https://vtiles.openhistoricalmap.org/maps/ohm_admin.json"

def request_for(url, data=None):
    return urllib.request.Request(url, data=data, headers={
        "User-Agent": USER_AGENT,
        "Referer": REFERER,
        "Origin": "https://www.openhistoricalmap.org",
        "Accept": "application/json, application/x-protobuf, image/png, */*",
        "Content-Type": "application/x-www-form-urlencoded" if data else "application/json",
    })

def get_json(url, data=None):
    with urllib.request.urlopen(request_for(url, data), timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from {url.split('/')[2]}")
        return json.loads(response.read(2_000_000).decode("utf-8-sig"))

def get_bytes(url, maximum=2_000_000):
    with urllib.request.urlopen(request_for(url), timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from {url.split('/')[2]}")
        payload = response.read(maximum + 1)
    if len(payload) > maximum:
        raise RuntimeError("Single-tile smoke response exceeded the bounded byte limit")
    return payload

def save_result(result):
    target = Path("Validation/empire-live-smoke.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))

def main():
    result = {
        "tilejson_url": TILEJSON_URL,
        "tilejson_status": "not_checked",
        "vector_tile_status": "not_checked",
        "terrain_status": "not_checked",
        "overpass_status": "not_checked",
        "bulk_download_started": False,
    }
    tilejson = None
    try:
        tilejson = get_json(TILEJSON_URL)
        result["tilejson_status"] = "passed"
    except urllib.error.HTTPError as error:
        result["tilejson_status"] = "blocked" if error.code in {401, 403, 429} else "unavailable"
        result["tilejson_http_status"] = error.code
        result["tilejson_error"] = str(error)
    except Exception as error:
        result["tilejson_status"] = "failed"
        result["tilejson_error"] = str(error)

    if tilejson is not None:
        try:
            layers = tilejson.get("vector_layers") or []
            boundary = next((layer for layer in layers if layer.get("id") == "boundaries"), None)
            if not boundary:
                raise RuntimeError("OHM boundary polygon tileset has no 'boundaries' source layer")
            fields = boundary.get("fields") or {}
            required = {"osm_id", "name", "type", "admin_level", "border_type", "start_decdate", "end_decdate"}
            missing = required - set(fields)
            if missing:
                raise RuntimeError(f"OHM boundary tiles are missing required fields: {sorted(missing)}")
            tile_template = (tilejson.get("tiles") or [None])[0]
            if not tile_template or "vtiles.openhistoricalmap.org/maps/ohm_admin/" not in tile_template:
                raise RuntimeError("OHM boundary TileJSON returned an unexpected tile URL")
            vector_tile_url = tile_template.replace("{z}", "3").replace("{x}", "4").replace("{y}", "2")
            vector_tile = get_bytes(vector_tile_url)
            if not vector_tile:
                raise RuntimeError("OHM boundary vector tile returned an empty response")
            result.update({
                "vector_tile_status": "passed",
                "vector_tile_bytes": len(vector_tile),
                "source_layer": boundary.get("id"),
                "required_fields": sorted(required),
            })
        except urllib.error.HTTPError as error:
            result["vector_tile_status"] = "blocked" if error.code in {401, 403, 429} else "unavailable"
            result["vector_tile_http_status"] = error.code
            result["vector_tile_error"] = str(error)
        except Exception as error:
            result["vector_tile_status"] = "failed"
            result["vector_tile_error"] = str(error)

    try:
        terrain_tile = get_bytes("https://elevation-tiles-prod.s3.amazonaws.com/terrarium/3/4/3.png")
        if not terrain_tile.startswith(b"\x89PNG\r\n\x1a\n"):
            raise RuntimeError("Mapzen Terrarium terrain tile did not return a PNG image")
        result.update({"terrain_status": "passed", "terrain_tile_bytes": len(terrain_tile), "terrain_provider": "Mapzen Terrain Tiles; used as a hillshade DEM"})
    except Exception as error:
        result.update({"terrain_status": "failed", "terrain_error": str(error)})

    try:
        query = '[out:json][timeout:20];(relation["boundary"="administrative"]["admin_level"="1"](45,30,60,50);relation["boundary"="administrative"]["border_type"~"^(empire|caliphate|principate|sultanate|khanate|colony|protectorate|dominion|possession|overseas_territory|viceroyalty|eyalet|governorate|captaincy_general|kingdom)$"](45,30,60,50););out count;'
        payload = get_json("https://overpass-api.openhistoricalmap.org/api/interpreter", urllib.parse.urlencode({"data": query}).encode())
        if not isinstance(payload.get("elements"), list):
            raise RuntimeError("OHM Overpass returned no elements array")
        count = 0
        if payload["elements"]:
            tags = payload["elements"][0].get("tags") or {}
            count = int(tags.get("total", 0))
        result.update({"overpass_status": "passed", "bounded_sample_empire_or_subordinate_relations": count})
    except Exception as error:
        result.update({"overpass_status": "failed", "overpass_error": str(error)})

    if result["tilejson_status"] == "passed" and result["vector_tile_status"] == "passed" and result["terrain_status"] == "passed" and result["overpass_status"] == "passed":
        result["status"] = "passed"
    elif result["overpass_status"] == "passed":
        result["status"] = "partial"
    else:
        result["status"] = "failed"
    save_result(result)
    if result["status"] != "passed":
        raise SystemExit(2)

if __name__ == "__main__":
    main()
