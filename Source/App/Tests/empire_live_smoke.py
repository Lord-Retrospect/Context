"""Bounded live smoke test for OpenHistoricalMap; no bulk or global data is downloaded."""
import json
import urllib.parse
import urllib.request

USER_AGENT = "Context/1.2 historical boundary source smoke test"

def get_json(url, data=None):
    request = urllib.request.Request(url, data=data, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded" if data else "application/json",
    })
    with urllib.request.urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from {url.split('/')[2]}")
        return json.loads(response.read(2_000_000).decode("utf-8-sig"))

def get_bytes(url, maximum=2_000_000):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from {url.split('/')[2]}")
        payload = response.read(maximum + 1)
    if len(payload) > maximum:
        raise RuntimeError("Single-tile smoke response exceeded the bounded byte limit")
    return payload

def main():
    tilejson = get_json("https://vtiles.openhistoricalmap.org/maps/ohm_admin.json")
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
    terrain_tile = get_bytes("https://static-tiles.openhistoricalmap.org/2/2/1.png")
    if not terrain_tile.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("OHM modern terrain tile did not return a PNG image")
    query = '[out:json][timeout:20];(relation["boundary"="administrative"]["admin_level"="1"](45,30,60,50);relation["boundary"="administrative"]["border_type"~"^(empire|caliphate|principate|sultanate|khanate|colony|protectorate|dominion|possession|overseas_territory|viceroyalty|eyalet|governorate|captaincy_general|kingdom)$"](45,30,60,50););out count;'
    payload = get_json("https://overpass-api.openhistoricalmap.org/api/interpreter", urllib.parse.urlencode({"data": query}).encode())
    if not isinstance(payload.get("elements"), list):
        raise RuntimeError("OHM Overpass returned no elements array")
    count = 0
    if payload["elements"]:
        tags = payload["elements"][0].get("tags") or {}
        count = int(tags.get("total", 0))
    print(json.dumps({
        "status": "passed",
        "tilejson": "https://vtiles.openhistoricalmap.org/maps/ohm_admin.json",
        "source_layer": boundary.get("id"),
        "vector_tile_bytes": len(vector_tile),
        "terrain_tile_bytes": len(terrain_tile),
        "terrain_is_modern_reference_only": True,
        "required_fields": sorted(required),
        "bounded_sample_empire_or_subordinate_relations": count,
        "bulk_download_started": False,
    }, indent=2))

if __name__ == "__main__":
    main()
