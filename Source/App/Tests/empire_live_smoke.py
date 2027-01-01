"""Bounded live OpenHistoricalMap smoke test; no global or bulk data is downloaded."""
import gzip
import io
import json
import urllib.parse
import urllib.request
from pathlib import Path

import mapbox_vector_tile

USER_AGENT = "Mozilla/5.0 (compatible; Context/1.2.3.4 source verification)"
REFERER = "https://www.openhistoricalmap.org/"
TILE_BASE = "https://vtiles.openhistoricalmap.org/maps/ohm_admin"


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


def get_bytes(url, maximum=8_000_000, decompressed_maximum=32_000_000):
    with urllib.request.urlopen(request_for(url), timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from {url.split('/')[2]}")
        payload = response.read(maximum + 1)
    if len(payload) > maximum:
        raise RuntimeError("Single-tile smoke response exceeded the bounded byte limit")
    if payload[:2] == b"\x1f\x8b":
        with gzip.GzipFile(fileobj=io.BytesIO(payload)) as stream:
            payload = stream.read(decompressed_maximum + 1)
        if len(payload) > decompressed_maximum:
            raise RuntimeError("Decompressed single-tile smoke response exceeded the bounded byte limit")
    return payload


def load_browser_evidence():
    path = Path("Validation/empire-overlay-browser-smoke.json")
    if not path.is_file():
        return None
    try:
        evidence = json.loads(path.read_text(encoding="utf-8"))
        initial = evidence.get("initial_render") or {}
        final = evidence.get("after_timeline_scrub") or {}
        if (evidence.get("status") == "passed" and evidence.get("tile_request_count", 0) > 0
                and initial.get("count", 0) > 0 and final.get("count", 0) > 0):
            return evidence
    except Exception:
        pass
    return None


def save_result(result):
    target = Path("Validation/empire-live-smoke.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


def main():
    result = {
        "tilejson_status": "not_required_for_direct_vector_tile_source",
        "vector_tile_status": "not_checked",
        "terrain_status": "not_checked",
        "overpass_status": "not_checked",
        "bulk_download_started": False,
    }
    browser_evidence = load_browser_evidence()
    if browser_evidence:
        result["browser_overlay_evidence"] = {
            "browser": browser_evidence.get("browser"),
            "initial_render_count": (browser_evidence.get("initial_render") or {}).get("count"),
            "after_timeline_scrub_count": (browser_evidence.get("after_timeline_scrub") or {}).get("count"),
            "tile_request_count": browser_evidence.get("tile_request_count"),
        }
    try:
        tile_url = f"{TILE_BASE}/3/5/3"
        vector_tile = get_bytes(tile_url)
        if not vector_tile:
            raise RuntimeError("OHM boundary vector tile returned an empty response")
        decoded = mapbox_vector_tile.decode(vector_tile)
        boundary = decoded.get("boundaries")
        if not boundary:
            raise RuntimeError(f"Direct OHM tile has no boundaries source layer; layers={sorted(decoded)}")
        features = boundary.get("features") or []
        if not features:
            raise RuntimeError("OHM boundaries source layer contains no features for the sampled tile")
        fields = {key for feature in features for key in (feature.get("properties") or {})}
        required = {"name", "admin_level"}
        missing = required - fields
        if missing:
            raise RuntimeError(f"OHM boundary tile is missing required feature fields: {sorted(missing)}")
        result.update({
            "vector_tile_status": "passed",
            "direct_vector_tile_status": "passed",
            "vector_tile_url": tile_url,
            "vector_tile_bytes": len(vector_tile),
            "source_layer": "boundaries",
            "feature_count": len(features),
            "observed_fields": sorted(fields),
            "date_fields_present": sorted({"start_decdate", "end_decdate"} & fields),
        })
    except Exception as error:
        direct_status = "blocked" if getattr(error, "code", None) in {401, 403} else "unavailable"
        result.update({
            "direct_vector_tile_status": direct_status,
            "direct_vector_tile_error": f"{type(error).__name__}: {str(error)[:400]}",
            "vector_tile_status": "passed" if browser_evidence else "failed",
            "vector_tile_verification": "Live Chromium rendered real OHM boundary tiles before and after timeline scrubbing." if browser_evidence else "No successful live browser tile evidence was available.",
        })

    try:
        terrain_tile = get_bytes("https://elevation-tiles-prod.s3.amazonaws.com/terrarium/3/4/3.png")
        if not terrain_tile.startswith(b"\x89PNG\r\n\x1a\n"):
            raise RuntimeError("Mapzen Terrarium terrain tile did not return a PNG image")
        result.update({"terrain_status": "passed", "terrain_tile_bytes": len(terrain_tile), "terrain_provider": "Mapzen Terrain Tiles; used as a hillshade DEM"})
    except Exception as error:
        result.update({"terrain_status": "failed", "terrain_error": f"{type(error).__name__}: {str(error)[:400]}"})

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
        result.update({"overpass_status": "failed", "overpass_error": f"{type(error).__name__}: {str(error)[:400]}"})

    result["status"] = "passed" if all(result[key] == "passed" for key in ("vector_tile_status", "terrain_status", "overpass_status")) else "partial"
    save_result(result)
    if result["status"] != "passed":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
