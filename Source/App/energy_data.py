"""Free, globally cached Wikidata supplements for energy infrastructure."""
from __future__ import annotations

import json
import time
import urllib.parse
from pathlib import Path
from typing import Any, Callable

from spaceport_data import _clean, _point_from_wkt, _qid_from_uri, _request_sparql

NUCLEAR_POWER_PLANT_CLASS = "Q134447"
NUCLEAR_CACHE_SCHEMA_VERSION = 2
NUCLEAR_CACHE_MAX_AGE_SECONDS = 7 * 24 * 60 * 60
NUCLEAR_SPARQL_QUERY = """
SELECT ?item ?itemLabel ?coord ?country ?countryLabel ?operator ?operatorLabel ?owner ?ownerLabel
       ?inception ?serviceEntry ?serviceRetirement ?capacity ?image WHERE {
  ?item wdt:P31/wdt:P279* wd:Q134447;
        wdt:P625 ?coord.
  OPTIONAL { ?item wdt:P17 ?country. }
  OPTIONAL { ?item wdt:P137 ?operator. }
  OPTIONAL { ?item wdt:P127 ?owner. }
  OPTIONAL { ?item wdt:P571 ?inception. }
  OPTIONAL { ?item wdt:P729 ?serviceEntry. }
  OPTIONAL { ?item wdt:P730 ?serviceRetirement. }
  # Normalised (SI) quantity, so the value is always in watts whatever unit the editor used.
  OPTIONAL {
    ?item p:P2109 ?capacityStatement.
    ?capacityStatement a wikibase:BestRank;
                       psn:P2109/wikibase:quantityAmount ?capacity.
  }
  OPTIONAL { ?item wdt:P18 ?image. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
LIMIT 20000
"""


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def _binding_value(row: dict[str, Any], key: str) -> str | None:
    binding = row.get(key) or {}
    value = binding.get("value")
    return _clean(value) if value not in (None, "") else None


def _capacity_value(row: dict[str, Any]) -> str | None:
    """Format the SI-normalised (watt) Wikidata nominal power as megawatts."""
    value = _binding_value(row, "capacity")
    if value is None:
        return None
    try:
        watts = float(value)
    except (TypeError, ValueError):
        return None
    if not 0 < watts < float("inf"):
        return None
    return f"{watts / 1_000_000:.10g} MW"


def _merge_value(existing: dict[str, Any], key: str, value: str | None) -> None:
    if value and not existing.get(key):
        existing[key] = value


def load_wikidata_nuclear_plants(
    data_dir: Path,
    requester: Callable[[], dict[str, Any]] | None = None,
    max_age_seconds: int = NUCLEAR_CACHE_MAX_AGE_SECONDS,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Load English-labelled nuclear power plants from Wikidata; retain stale cache on provider failure."""
    data_dir = Path(data_dir).resolve()
    cache_path = data_dir / "global" / "energy-nuclear-wikidata.json"
    cached: dict[str, Any] | None = None
    try:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        cached = None
    if cached and cached.get("schema_version") == NUCLEAR_CACHE_SCHEMA_VERSION and not force_refresh:
        age = time.time() - float(cached.get("cached_at", 0))
        if age < max_age_seconds:
            return {**cached, "cache_status": "fresh"}
    try:
        payload = (requester or (lambda: _request_sparql(NUCLEAR_SPARQL_QUERY)))()
        rows = ((payload.get("results") or {}).get("bindings") or [])
        merged: dict[str, dict[str, Any]] = {}
        for row in rows:
            qid = _qid_from_uri(_binding_value(row, "item"))
            point = _point_from_wkt(_binding_value(row, "coord"))
            if not qid or not point:
                continue
            item = merged.setdefault(qid, {
                "qid": qid,
                "name": _binding_value(row, "itemLabel") or qid,
                "longitude": point[0],
                "latitude": point[1],
                "country": None,
                "operator": None,
                "owner": None,
                "inception": None,
                "service_entry": None,
                "service_retirement": None,
                "capacity": None,
                "image": None,
            })
            for key, source_key in (
                ("country", "countryLabel"), ("operator", "operatorLabel"), ("owner", "ownerLabel"),
                ("inception", "inception"), ("service_entry", "serviceEntry"),
                ("service_retirement", "serviceRetirement"), ("image", "image"),
            ):
                _merge_value(item, key, _binding_value(row, source_key))
            _merge_value(item, "capacity", _capacity_value(row))
        records = sorted(merged.values(), key=lambda item: (item["name"].casefold(), item["qid"]))
        result = {
            "schema_version": NUCLEAR_CACHE_SCHEMA_VERSION,
            "dataset": "Wikidata nuclear power plants",
            "source": "Wikidata Query Service",
            "source_url": "https://query.wikidata.org/",
            "license": "CC0 1.0",
            "class_qid": NUCLEAR_POWER_PLANT_CLASS,
            "record_count": len(records),
            "records": records,
            "cached_at": time.time(),
            "cache_status": "refreshed",
            "error": None,
        }
        _atomic_json(cache_path, result)
        return result
    except Exception as exc:
        if cached and cached.get("schema_version") == NUCLEAR_CACHE_SCHEMA_VERSION:
            return {**cached, "cache_status": "stale", "error": f"{type(exc).__name__}: {str(exc)[:240]}"}
        raise


def nuclear_plant_feature_collection(
    bbox: tuple[float, float, float, float],
    data_dir: Path,
    requester: Callable[[], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return a viewport-filtered GeoJSON collection with English-first OSM-compatible properties."""
    west, south, east, north = map(float, bbox)
    catalogue = load_wikidata_nuclear_plants(data_dir, requester=requester)
    records = catalogue.get("records") or []
    features = []
    for record in records:
        lon, lat = float(record["longitude"]), float(record["latitude"])
        in_longitude = west <= lon <= east if west <= east else lon >= west or lon <= east
        if not in_longitude or not south <= lat <= north:
            continue
        qid = record["qid"]
        name = record.get("name") or qid
        properties = {
            "osm_type": "wikidata",
            "osm_id": qid,
            "source_id": f"wikidata/{qid}",
            "name": name,
            "name:en": name,
            "layer": "energy-nuclear",
            "subtype": "nuclear",
            "power": "plant",
            "plant:source": "nuclear",
            "wikidata": qid,
            "wikidata_url": f"https://www.wikidata.org/wiki/{qid}",
            "operator": record.get("operator"),
            "operator:en": record.get("operator"),
            "owner": record.get("owner"),
            "owner:en": record.get("owner"),
            "country": record.get("country"),
            "inception": record.get("inception"),
            "service_entry": record.get("service_entry"),
            "service_retirement": record.get("service_retirement"),
            "capacity": record.get("capacity"),
            "image": record.get("image"),
            "source": "Wikidata Query Service",
            "source_url": "https://query.wikidata.org/",
            "license": "CC0 1.0",
            "dataset": "Wikidata nuclear power plants",
            "cache_status": catalogue.get("cache_status"),
        }
        features.append({
            "type": "Feature",
            "id": f"wikidata-{qid}",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": properties,
        })
    return {
        "type": "FeatureCollection",
        "features": features,
        "source": "Wikidata Query Service",
        "license": "CC0 1.0",
        "dataset": "Wikidata nuclear power plants",
        "cache_status": catalogue.get("cache_status"),
        "records": len(features),
        "catalogue_records": len(records),
        "bulk_download_started": False,
    }
