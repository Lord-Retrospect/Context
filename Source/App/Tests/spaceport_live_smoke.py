"""Live OSM coverage and Wikidata/Commons logo smoke checks for Spaceports."""
import json
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spaceport_data import load_spaceport_entity_logo, load_wikidata_spaceport_features


def _location_query(south, west, north, east):
    tags = [
        'nwr["aeroway"~"^(spaceport|launchpad)$"]',
        'nwr["disused:aeroway"~"^(spaceport|launchpad)$"]',
        'nwr["abandoned:aeroway"~"^(spaceport|launchpad)$"]',
        'nwr["man_made"~"^(launch_site|launchpad|launch_pad)$"]',
        'nwr["site"~"^(spaceport|launch_site)$"]',
        'nwr["industrial"="spaceport"]',
        'nwr["amenity"="spaceport"]',
        'nwr["spaceport"="yes"]',
    ]
    clauses = ";".join(f"{tag}({south},{west},{north},{east})" for tag in tags)
    return f"[out:json][timeout:30];({clauses};);out center tags;"


def _check_location(name, bbox):
    endpoints = (
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    )
    errors = []
    for endpoint in endpoints:
        try:
            body = urllib.parse.urlencode({"data": _location_query(*bbox)}).encode()
            request = urllib.request.Request(endpoint, data=body, headers={
                "User-Agent": "Context/1.2.3.3 (OpenStreetMap spaceport coverage smoke)",
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
            })
            with urllib.request.urlopen(request, timeout=38) as response:
                payload = json.loads(response.read(5_000_000).decode("utf-8-sig"))
            elements = payload.get("elements") or []
            return {"area": name, "status": "records_found" if elements else "no_matching_osm_tags",
                    "count": len(elements),
                    "records": [{"type": item.get("type"), "id": item.get("id"),
                                 "name": (item.get("tags") or {}).get("name"),
                                 "tags": item.get("tags") or {},
                                 "center": item.get("center")} for item in elements[:30]],
                    "source": endpoint}
        except Exception as exc:
            errors.append(f"{endpoint}: {type(exc).__name__}: {str(exc)[:180]}")
    return {"area": name, "status": "provider_unavailable", "errors": errors}


def main():
    results = []
    with tempfile.TemporaryDirectory(prefix="context-spaceport-logo-smoke-") as folder:
        for qid in ("Q23548", "Q42262"):  # NASA and European Space Agency
            result = load_spaceport_entity_logo(qid, data_dir=Path(folder))
            if result.get("status") not in {"verified", "excluded", "no_verified_logo"}:
                raise RuntimeError(f"Unexpected live logo resolver status for {qid}: {result.get('status')} {result.get('error', '')}")
            if result.get("status") == "verified" and not result.get("license"):
                raise RuntimeError(f"Verified logo for {qid} has no recorded licence")
            results.append({
                "qid": qid, "status": result.get("status"),
                "entity_name": result.get("entity_name"), "license": result.get("license"),
                "attribution_present": bool(result.get("attribution")),
                "logo_url_present": bool(result.get("logo_url")),
            })
    locations = [
        _check_location("Florida / Cape Canaveral area", (27.4, -81.6, 30.1, -79.4)),
        _check_location("Russia / Amur Oblast / Vostochny area", (51.45, 127.7, 52.25, 129.0)),
        _check_location("Russia / Plesetsk Cosmodrome area", (62.3, 39.5, 63.5, 41.8)),
    ]
    wikidata_locations = []
    with tempfile.TemporaryDirectory(prefix="context-spaceport-wikidata-smoke-") as folder:
        for name, bbox in (
            ("Florida / Cape Canaveral area", (-81.6, 27.4, -79.4, 30.1)),
            ("Russia / Amur Oblast / Vostochny area", (127.7, 51.45, 129.0, 52.25)),
            ("Russia / Plesetsk Cosmodrome area", (39.5, 62.3, 41.8, 63.5)),
        ):
            try:
                result = load_wikidata_spaceport_features(bbox, data_dir=Path(folder))
                features = result.get("geojson", {}).get("features", [])
                wikidata_locations.append({
                    "area": name, "status": result.get("status"),
                    "count": len(features),
                    "records": [{
                        "name": (feature.get("properties") or {}).get("name"),
                        "wikidata": (feature.get("properties") or {}).get("wikidata"),
                        "operator": (feature.get("properties") or {}).get("operator"),
                        "owner": (feature.get("properties") or {}).get("owner"),
                    } for feature in features[:20]],
                    "stale": result.get("stale", False),
                })
            except Exception as exc:
                wikidata_locations.append({
                    "area": name, "status": "provider_unavailable",
                    "error": f"{type(exc).__name__}: {str(exc)[:240]}",
                })
    evidence = {
        "status": "passed" if all(item.get("status") != "provider_unavailable" for item in wikidata_locations) else "partial",
        "live_entities": results, "location_checks": locations,
        "wikidata_location_checks": wikidata_locations,
        "bulk_download_started": False,
        "limitation": "No matching OSM tags or Wikidata coordinate records do not prove that a facility is absent; they indicate the queried public datasets did not return a mapped record.",
    }
    path = Path("Validation/spaceport-live-smoke.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
