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

def main():
    tilejson = get_json("https://vtiles.openhistoricalmap.org/maps/ohm_admin.json")
    layers = tilejson.get("vector_layers") or []
    boundary = next((layer for layer in layers if layer.get("id") == "boundaries"), None)
    if not boundary:
        raise RuntimeError("OHM boundary polygon tileset has no 'boundaries' source layer")
    fields = boundary.get("fields") or {}
    required = {"osm_id", "name", "admin_level", "start_decdate", "end_decdate"}
    missing = required - set(fields)
    if missing:
        raise RuntimeError(f"OHM boundary tiles are missing required fields: {sorted(missing)}")
    query = '[out:json][timeout:20];relation["admin_level"="2"](51,-1,52,1);out count;'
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
        "required_fields": sorted(required),
        "bounded_sample_admin_level_2_relations": count,
        "bulk_download_started": False,
    }, indent=2))

if __name__ == "__main__":
    main()
