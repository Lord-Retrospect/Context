"""Context 1.2 global-data preflight.

This module deliberately performs metadata-only sizing. It never downloads OSM
planet data or starts bulk acquisition. Taginfo counts are object-tag counts,
not unique feature counts or byte-size measurements; overlapping tags are
reported as a lower/upper object-count interval.
"""
from __future__ import annotations

import netutil
import hashlib
import json
import os
import sqlite3
import shutil
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_DATA = Path(os.environ.get("CONTEXT_DATA_DIR", Path(__file__).resolve().parent / "data")).resolve()
PREFLIGHT_PATH = APP_DATA / "global-data-preflight.json"
TAGINFO_URL = "https://taginfo.openstreetmap.org/api/4/tags/list"

GLOBAL_DB_NAME = "context-global.sqlite3"
GLOBAL_LAYER_KEYS = {
    "comms-data-centres",
    "energy-solar", "energy-wind", "energy-hydro", "energy-bioenergy", "energy-geothermal",
    "energy-oil", "energy-gas", "energy-coal", "energy-nuclear",
    "energy-pipelines", "energy-refineries", "energy-substations", "energy-lng-terminals", "energy-storage-facilities",
    "ports-airports", "ports-seaports", "ports-border-crossings", "ports-spaceports",
}

def _db_path(data_dir: Path | None = None) -> Path:
    return Path(data_dir or APP_DATA).resolve() / GLOBAL_DB_NAME

def initialize_global_cache(data_dir: Path | None = None) -> dict[str, Any]:
    """Create the persistent local global-feature cache schema; never acquire remote data."""
    path = _db_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("""CREATE TABLE IF NOT EXISTS global_features (
            feature_id TEXT PRIMARY KEY,
            layer TEXT NOT NULL,
            source TEXT NOT NULL,
            source_id TEXT NOT NULL,
            osm_type TEXT,
            osm_id TEXT,
            geometry_json TEXT NOT NULL,
            properties_json TEXT NOT NULL,
            min_lon REAL NOT NULL,
            min_lat REAL NOT NULL,
            max_lon REAL NOT NULL,
            max_lat REAL NOT NULL,
            source_timestamp TEXT,
            updated_at TEXT NOT NULL
        )""")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_global_features_source ON global_features(layer,source,source_id)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_global_features_layer ON global_features(layer)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_global_features_bbox ON global_features(min_lon,max_lon,min_lat,max_lat)")
        spatial_index = "bbox-btree"
        try:
            db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS global_features_rtree USING rtree(id,min_lon,max_lon,min_lat,max_lat)")
            db.execute("DROP TRIGGER IF EXISTS global_features_rtree_insert")
            db.execute("""CREATE TRIGGER global_features_rtree_insert AFTER INSERT ON global_features BEGIN
                DELETE FROM global_features_rtree WHERE id=new.rowid;
                INSERT INTO global_features_rtree VALUES(new.rowid,new.min_lon,new.max_lon,new.min_lat,new.max_lat);
            END""")
            db.execute("DROP TRIGGER IF EXISTS global_features_rtree_update")
            db.execute("""CREATE TRIGGER global_features_rtree_update AFTER UPDATE OF min_lon,max_lon,min_lat,max_lat ON global_features BEGIN
                DELETE FROM global_features_rtree WHERE id=old.rowid;
                INSERT INTO global_features_rtree VALUES(new.rowid,new.min_lon,new.max_lon,new.min_lat,new.max_lat);
            END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS global_features_rtree_delete AFTER DELETE ON global_features BEGIN
                DELETE FROM global_features_rtree WHERE id=old.rowid;
            END""")
            spatial_index = "rtree"
        except sqlite3.OperationalError:
            spatial_index = "bbox-btree"
        db.execute("""CREATE TABLE IF NOT EXISTS global_feature_datasets (
            dataset_id TEXT NOT NULL,
            feature_id TEXT NOT NULL,
            PRIMARY KEY(dataset_id,feature_id)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS global_feature_dataset_seen (
            dataset_id TEXT NOT NULL,
            feature_id TEXT NOT NULL,
            PRIMARY KEY(dataset_id,feature_id)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS global_sync_state (
            dataset_id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            source_version TEXT,
            last_checked_at TEXT,
            last_success_at TEXT,
            record_count INTEGER NOT NULL DEFAULT 0,
            download_bytes INTEGER,
            database_bytes INTEGER,
            status TEXT NOT NULL DEFAULT 'not_acquired',
            error TEXT
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS global_acquisition_runs (
            run_id TEXT PRIMARY KEY,
            dataset_id TEXT NOT NULL,
            status TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            bytes_received INTEGER NOT NULL DEFAULT 0,
            records_received INTEGER NOT NULL DEFAULT 0,
            error TEXT
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS global_cache_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )""")
        db.execute("INSERT OR REPLACE INTO global_cache_meta(key,value) VALUES('schema_version','2')")
        db.commit()
    return {"database_path": str(path), "database_bytes": path.stat().st_size if path.exists() else 0, "schema_version": 2, "spatial_index": spatial_index, "download_started": False}

def _geometry_bounds(geometry: dict[str, Any]) -> tuple[float, float, float, float] | None:
    points: list[tuple[float, float]] = []
    def walk(value: Any) -> None:
        if isinstance(value, (list, tuple)):
            if len(value) >= 2 and isinstance(value[0], (int, float)) and isinstance(value[1], (int, float)):
                lon, lat = float(value[0]), float(value[1])
                if -180 <= lon <= 180 and -90 <= lat <= 90:
                    points.append((lon, lat))
                return
            for child in value:
                walk(child)
    walk(geometry.get("coordinates"))
    if not points:
        return None
    lons = [point[0] for point in points]
    lats = [point[1] for point in points]
    return min(lons), min(lats), max(lons), max(lats)

def upsert_global_features(layer: str, feature_collection: dict[str, Any], source: str = "OpenStreetMap", data_dir: Path | None = None, dataset_id: str | None = None) -> dict[str, int]:
    """Transactional insertion into the persistent local global-feature cache."""
    if layer not in GLOBAL_LAYER_KEYS:
        raise ValueError("Layer is not in the approved Context global-cache register")
    features = feature_collection.get("features") or []
    path = _db_path(data_dir)
    initialize_global_cache(data_dir)
    now = _utc_now()
    written = 0
    with sqlite3.connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        for feature in features:
            if not isinstance(feature, dict) or feature.get("type") != "Feature":
                continue
            geometry = feature.get("geometry")
            properties = feature.get("properties") or {}
            if not isinstance(geometry, dict) or not isinstance(properties, dict):
                continue
            bounds = _geometry_bounds(geometry)
            if not bounds:
                continue
            osm_type = str(properties.get("osm_type") or "")
            osm_id = str(properties.get("osm_id") or "")
            source_id = f"{osm_type}/{osm_id}" if osm_type and osm_id else str(properties.get("source_id") or "")
            if not source_id:
                source_id = hashlib.sha256(json.dumps([geometry, properties], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            feature_id = hashlib.sha256(f"{layer}|{source}|{source_id}".encode()).hexdigest()
            db.execute("""INSERT INTO global_features(
                feature_id,layer,source,source_id,osm_type,osm_id,geometry_json,properties_json,
                min_lon,min_lat,max_lon,max_lat,source_timestamp,updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(feature_id) DO UPDATE SET
                geometry_json=excluded.geometry_json, properties_json=excluded.properties_json,
                min_lon=excluded.min_lon, min_lat=excluded.min_lat, max_lon=excluded.max_lon,
                max_lat=excluded.max_lat, source_timestamp=excluded.source_timestamp, updated_at=excluded.updated_at""",
                (feature_id, layer, source, source_id, osm_type or None, osm_id or None,
                 json.dumps(geometry, ensure_ascii=False, separators=(",", ":")),
                 json.dumps(properties, ensure_ascii=False, separators=(",", ":")),
                 *bounds, str(properties.get("timestamp") or properties.get("source_timestamp") or ""), now))
            if dataset_id:
                db.execute("INSERT OR IGNORE INTO global_feature_datasets(dataset_id,feature_id) VALUES(?,?)", (dataset_id, feature_id))
                db.execute("INSERT OR IGNORE INTO global_feature_dataset_seen(dataset_id,feature_id) VALUES(?,?)", (dataset_id, feature_id))
            written += 1
        db.commit()
    return {"written": written, "database_bytes": path.stat().st_size if path.exists() else 0}

def query_global_features(layer: str, bbox: tuple[float, float, float, float], limit: int = 5000, data_dir: Path | None = None) -> dict[str, Any]:
    """Read cached features intersecting a viewport. This function performs no network access."""
    if layer not in GLOBAL_LAYER_KEYS:
        raise ValueError("Layer is not in the approved Context global-cache register")
    west, south, east, north = map(float, bbox)
    if not (-180 <= west <= 180 and -180 <= east <= 180 and -90 <= south <= 90 and -90 <= north <= 90 and south <= north):
        raise ValueError("Invalid global-cache viewport bounds")
    path = _db_path(data_dir)
    if not path.exists():
        return {"type": "FeatureCollection", "features": [], "source": "local-global-cache", "records": 0, "cache_status": "empty"}
    safe_limit = max(1, min(int(limit), 20000))
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        layer_total = int(db.execute("SELECT COUNT(*) FROM global_features WHERE layer=?", (layer,)).fetchone()[0])
        has_rtree = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='global_features_rtree'").fetchone() is not None
        if has_rtree:
            if west <= east:
                where = "f.layer=? AND r.max_lon>=? AND r.min_lon<=? AND r.max_lat>=? AND r.min_lat<=?"
                params = (layer, west, east, south, north)
            else:
                where = "f.layer=? AND (r.max_lon>=? OR r.min_lon<=?) AND r.max_lat>=? AND r.min_lat<=?"
                params = (layer, west, east, south, north)
            matching_total = int(db.execute("SELECT COUNT(*) FROM global_features f JOIN global_features_rtree r ON r.id=f.rowid WHERE " + where, params).fetchone()[0])
            rows = db.execute("SELECT f.geometry_json,f.properties_json FROM global_features f JOIN global_features_rtree r ON r.id=f.rowid WHERE " + where + " ORDER BY (f.rowid * 2654435761) % 4294967296 LIMIT ?", (*params, safe_limit)).fetchall()
        else:
            if west <= east:
                where = "layer=? AND max_lon>=? AND min_lon<=? AND max_lat>=? AND min_lat<=?"
                params = (layer, west, east, south, north)
            else:
                where = "layer=? AND (max_lon>=? OR min_lon<=?) AND max_lat>=? AND min_lat<=?"
                params = (layer, west, east, south, north)
            matching_total = int(db.execute("SELECT COUNT(*) FROM global_features WHERE " + where, params).fetchone()[0])
            rows = db.execute("SELECT geometry_json,properties_json FROM global_features WHERE " + where + " ORDER BY (rowid * 2654435761) % 4294967296 LIMIT ?", (*params, safe_limit)).fetchall()
    features = [{"type": "Feature", "geometry": json.loads(row["geometry_json"]), "properties": json.loads(row["properties_json"])} for row in rows]
    deduplicated: list[dict[str, Any]] = []
    qid_positions: dict[str, int] = {}
    geometry_priority = {"Point": 1, "MultiPoint": 1, "LineString": 2, "MultiLineString": 2, "Polygon": 3, "MultiPolygon": 3}
    for feature in features:
        properties = feature.get("properties") or {}
        tags = properties.get("tags") if isinstance(properties.get("tags"), dict) else {}
        qid = str(properties.get("wikidata") or tags.get("wikidata") or "").strip()
        if not qid or qid not in qid_positions:
            if qid:
                qid_positions[qid] = len(deduplicated)
            deduplicated.append(feature)
            continue
        existing = deduplicated[qid_positions[qid]]
        existing_properties = existing.setdefault("properties", {})
        for key in ("name:en", "official_name:en", "operator:en", "owner:en", "country", "wikidata_url", "source_url", "license", "dataset", "capacity", "inception", "service_entry", "service_retirement", "image"):
            if not existing_properties.get(key) and properties.get(key):
                existing_properties[key] = properties[key]
        existing_properties.setdefault("wikidata", qid)
        existing_properties["supplemental_source"] = properties.get("source") or existing_properties.get("supplemental_source")
        current_type = (existing.get("geometry") or {}).get("type")
        candidate_type = (feature.get("geometry") or {}).get("type")
        if geometry_priority.get(candidate_type, 0) > geometry_priority.get(current_type, 0):
            existing["geometry"] = feature.get("geometry")
    features = deduplicated
    return {"type": "FeatureCollection", "features": features, "source": "local-global-cache", "records": len(features), "viewport_record_count": matching_total, "layer_record_count": layer_total, "truncated": matching_total > len(rows), "cache_status": "populated" if layer_total else "empty"}

def global_cache_status(data_dir: Path | None = None) -> dict[str, Any]:
    path = _db_path(data_dir)
    if not path.exists():
        initialize_global_cache(data_dir)
    with sqlite3.connect(path) as db:
        total = int(db.execute("SELECT COUNT(*) FROM global_features").fetchone()[0])
        per_layer = {row[0]: int(row[1]) for row in db.execute("SELECT layer,COUNT(*) FROM global_features GROUP BY layer").fetchall()}
        sync = [dict(zip(("dataset_id","source","source_version","last_checked_at","last_success_at","record_count","download_bytes","database_bytes","status","error"), row))
                for row in db.execute("SELECT dataset_id,source,source_version,last_checked_at,last_success_at,record_count,download_bytes,database_bytes,status,error FROM global_sync_state ORDER BY dataset_id").fetchall()]
        has_rtree = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='global_features_rtree'").fetchone() is not None
    return {"database_path": str(path), "database_bytes": path.stat().st_size, "record_count": total, "records_by_layer": per_layer, "sync_state": sync, "schema_version": 2, "spatial_index": "rtree" if has_rtree else "bbox-btree", "bulk_download_started": False}

def delete_global_dataset(dataset_id: str, data_dir: Path | None = None) -> dict[str, Any]:
    """Remove one acquired package without deleting features still owned by another dataset."""
    ident = str(dataset_id or "").strip()
    if not ident or len(ident) > 240:
        raise ValueError("A valid dataset identifier is required.")
    path = _db_path(data_dir)
    initialize_global_cache(data_dir)
    before = path.stat().st_size if path.exists() else 0
    with sqlite3.connect(path) as db:
        row = db.execute("SELECT record_count,download_bytes FROM global_sync_state WHERE dataset_id=?", (ident,)).fetchone()
        if row is None:
            raise KeyError("The requested offline package is not recorded as acquired.")
        # A regional package can own far more features than SQLite accepts as bound
        # parameters, so the ownership list stays inside the database.
        db.execute("CREATE TEMP TABLE doomed (feature_id TEXT PRIMARY KEY)")
        db.execute("INSERT OR IGNORE INTO doomed SELECT feature_id FROM global_feature_datasets WHERE dataset_id=?", (ident,))
        db.execute("DELETE FROM global_feature_datasets WHERE dataset_id=?", (ident,))
        db.execute("DELETE FROM global_feature_dataset_seen WHERE dataset_id=?", (ident,))
        cur = db.execute(
            "DELETE FROM global_features WHERE feature_id IN (SELECT feature_id FROM doomed) AND NOT EXISTS "
            "(SELECT 1 FROM global_feature_datasets d WHERE d.feature_id=global_features.feature_id)")
        removed = max(0, int(cur.rowcount))
        db.execute("DROP TABLE doomed")
        db.execute("DELETE FROM global_sync_state WHERE dataset_id=?", (ident,))
        db.commit()
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    with sqlite3.connect(path) as db:
        db.execute("VACUUM")
    after = path.stat().st_size if path.exists() else 0
    return {"status": "deleted", "dataset_id": ident, "removed_features": removed,
            "database_bytes_before": before, "database_bytes_after": after,
            "database_bytes_reclaimed": max(0, before-after), "source_download_bytes": int(row[1] or 0)}


# OSM tags in scope for the approved 1.2 infrastructure register.
# Tag counts are used only for discovery/sizing bounds, never as feature data.
TAG_REGISTER: tuple[tuple[str, str, str], ...] = (
    # Data Centres — spelling and tagging variants.
    ("Data Centres", "industrial", "data_centre"), ("Data Centres", "industrial", "data_center"),
    ("Data Centres", "man_made", "data_centre"), ("Data Centres", "man_made", "data_center"),
    ("Data Centres", "building", "data_center"), ("Data Centres", "building", "data_centre"),
    ("Data Centres", "telecom", "data_center"), ("Data Centres", "telecom", "data_centre"),
    # Renewable energy generation.
    ("Renewable energy", "plant:source", "solar"), ("Renewable energy", "generator:source", "solar"),
    ("Renewable energy", "plant:source", "wind"), ("Renewable energy", "generator:source", "wind"),
    ("Renewable energy", "plant:source", "hydro"), ("Renewable energy", "generator:source", "hydro"),
    ("Renewable energy", "plant:source", "biomass"), ("Renewable energy", "generator:source", "biomass"),
    ("Renewable energy", "plant:source", "biogas"), ("Renewable energy", "generator:source", "biogas"),
    ("Renewable energy", "plant:source", "geothermal"), ("Renewable energy", "generator:source", "geothermal"),
    # Non-renewable generation.
    ("Non-renewable energy", "plant:source", "oil"), ("Non-renewable energy", "generator:source", "oil"),
    ("Non-renewable energy", "plant:source", "petroleum"), ("Non-renewable energy", "generator:source", "petroleum"),
    ("Non-renewable energy", "plant:source", "gas"), ("Non-renewable energy", "generator:source", "gas"),
    ("Non-renewable energy", "plant:source", "natural_gas"), ("Non-renewable energy", "generator:source", "natural_gas"),
    ("Non-renewable energy", "plant:source", "coal"), ("Non-renewable energy", "generator:source", "coal"),
    ("Non-renewable energy", "plant:source", "nuclear"), ("Non-renewable energy", "generator:source", "nuclear"),
    ("Non-renewable energy", "resource", "oil"), ("Non-renewable energy", "resource", "petroleum"),
    ("Non-renewable energy", "resource", "crude_oil"), ("Non-renewable energy", "resource", "gas"),
    ("Non-renewable energy", "resource", "natural_gas"), ("Non-renewable energy", "resource", "coal"),
    ("Non-renewable energy", "resource", "nuclear"),
    # Energy transfer, refining and storage.
    ("Energy transfer/support", "man_made", "pipeline"),
    ("Energy transfer/support", "industrial", "refinery"),
    ("Energy transfer/support", "man_made", "works"),
    ("Energy transfer/support", "power", "substation"),
    ("Energy transfer/support", "industrial", "lng_terminal"),
    ("Energy transfer/support", "industrial", "tank_farm"),
    ("Energy transfer/support", "industrial", "storage"),
    ("Energy transfer/support", "man_made", "storage_tank"),
    ("Energy transfer/support", "man_made", "storage"),
    ("Energy transfer/support", "building", "storage_tank"),
    ("Energy transfer/support", "man_made", "petroleum_well"),
    ("Energy transfer/support", "content", "LNG"), ("Energy transfer/support", "content", "liquefied natural gas"),
    ("Energy transfer/support", "content", "gas"), ("Energy transfer/support", "content", "natural gas"),
    ("Energy transfer/support", "content", "oil"), ("Energy transfer/support", "content", "crude oil"),
    ("Energy transfer/support", "substance", "gas"), ("Energy transfer/support", "substance", "natural_gas"),
    ("Energy transfer/support", "substance", "oil"), ("Energy transfer/support", "substance", "crude_oil"),
    ("Energy transfer/support", "substance", "petroleum"),
    ("Energy transfer/support", "product", "oil"), ("Energy transfer/support", "product", "petroleum"),
    ("Energy transfer/support", "product", "crude_oil"), ("Energy transfer/support", "product", "gas"),
    ("Energy transfer/support", "product", "natural_gas"), ("Energy transfer/support", "product", "fuel"),
    ("Energy transfer/support", "commodity", "oil"), ("Energy transfer/support", "commodity", "petroleum"),
    ("Energy transfer/support", "commodity", "crude_oil"), ("Energy transfer/support", "commodity", "gas"),
    ("Energy transfer/support", "commodity", "natural_gas"), ("Energy transfer/support", "commodity", "fuel"),
    ("Energy transfer/support", "resource", "fuel"), ("Energy transfer/support", "resource", "diesel"),
    ("Energy transfer/support", "resource", "petrol"), ("Energy transfer/support", "resource", "kerosene"),
    ("Energy transfer/support", "resource", "aviation_fuel"),
    ("Energy transfer/support", "pipeline", "oil"), ("Energy transfer/support", "pipeline", "gas"),
    ("Energy transfer/support", "pipeline:type", "oil"), ("Energy transfer/support", "pipeline:type", "gas"),
    ("Energy transfer/support", "disused:man_made", "pipeline"),
    ("Energy transfer/support", "abandoned:man_made", "pipeline"),
    ("Energy transfer/support", "construction:man_made", "pipeline"),
    ("Energy transfer/support", "proposed:man_made", "pipeline"),
    ("Energy transfer/support", "planned:man_made", "pipeline"),
    # Ports — Air, Sea, Land and Space.
    ("Ports / Air", "aeroway", "aerodrome"), ("Ports / Air", "aeroway", "airfield"),
    ("Ports / Air", "aeroway", "heliport"), ("Ports / Air", "aeroway", "helipad"),
    ("Ports / Air", "aeroway", "airstrip"),
    ("Ports / Sea", "industrial", "port"), ("Ports / Sea", "industrial", "harbour"),
    ("Ports / Sea", "landuse", "port"), ("Ports / Sea", "harbour", "yes"),
    ("Ports / Sea", "man_made", "harbour"), ("Ports / Sea", "waterway", "port"),
    ("Ports / Sea", "seamark:type", "harbour"),
    ("Ports / Sea", "seamark:harbour:category", "container_terminal"),
    ("Ports / Sea", "seamark:harbour:category", "fishing_harbour"),
    ("Ports / Sea", "seamark:harbour:category", "marina"),
    ("Ports / Land", "barrier", "border_control"), ("Ports / Land", "border_control", "yes"),
    ("Ports / Land", "crossing", "border"),
    ("Ports / Space", "aeroway", "spaceport"),
    ("Ports / Space", "disused:aeroway", "spaceport"),
    ("Ports / Space", "abandoned:aeroway", "spaceport"),
    ("Ports / Space", "construction:aeroway", "spaceport"),
    ("Ports / Space", "proposed:aeroway", "spaceport"),
    ("Ports / Space", "planned:aeroway", "spaceport"),
    ("Ports / Space", "aeroway", "launchpad"),
    ("Ports / Space", "disused:aeroway", "launchpad"),
    ("Ports / Space", "abandoned:aeroway", "launchpad"),
    ("Ports / Space", "construction:aeroway", "launchpad"),
    ("Ports / Space", "proposed:aeroway", "launchpad"),
    ("Ports / Space", "planned:aeroway", "launchpad"),
    ("Ports / Space", "man_made", "launch_site"),
    ("Ports / Space", "man_made", "launchpad"),
    ("Ports / Space", "man_made", "launch_pad"),
    ("Ports / Space", "site", "spaceport"),
    ("Ports / Space", "site", "launch_site"),
    ("Ports / Space", "industrial", "spaceport"),
    ("Ports / Space", "amenity", "spaceport"),
    ("Ports / Space", "spaceport", "yes"),
)
def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise

def _fetch_tag_counts(timeout: int = 20) -> dict[str, Any]:
    grouped: dict[str, list[str]] = {}
    for _, key, value in TAG_REGISTER:
        grouped.setdefault(key, [])
        if value not in grouped[key]:
            grouped[key].append(value)
    # Taginfo's tags parameter groups multiple values after one key= prefix.
    tags = ",".join(f"{key}={','.join(values)}" for key, values in grouped.items())
    url = TAGINFO_URL + "?" + urllib.parse.urlencode({"tags": tags})
    request = urllib.request.Request(url, headers={"User-Agent": "Context/1.2 (local open-data preflight; no bulk download)"})
    with netutil.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Taginfo returned HTTP {response.status}")
        raw = response.read(2_000_000)
    payload = json.loads(raw.decode("utf-8"))
    rows = payload.get("data") or []
    counts: dict[str, int] = {}
    for row in rows:
        key, value = str(row.get("key", "")), str(row.get("value", ""))
        count = row.get("count_all")
        if count is None:
            count = row.get("count")
        if key and value and count is not None:
            counts[f"{key}={value}"] = max(0, int(count))
    return {"counts": counts, "data_until": payload.get("data_until"), "source_url": TAGINFO_URL, "response_bytes": len(raw)}

def build_preflight(data_dir: Path | None = None, count_fetcher=_fetch_tag_counts) -> dict[str, Any]:
    """Query one bounded Taginfo metadata response; never fetch geometry or bulk data."""
    directory = Path(data_dir or APP_DATA).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(directory)
    cache = global_cache_status(directory)
    result: dict[str, Any] = {
        "status": "measured",
        "created_at": _utc_now(),
        "application_version": "1.2",
        "scope": "approved OSM infrastructure tag register; separate providers and dynamic feeds are not included",
        "source": "OpenStreetMap Taginfo API v4",
        "source_freshness": None,
        "tag_count_rows": len({(key, value) for _, key, value in TAG_REGISTER}),
        "tag_count_rows_returned": 0,
        "tag_counts_complete": False,
        "tag_counts": {},
        "matched_object_count_lower_bound": None,
        "matched_object_count_upper_bound": None,
        "matched_object_count_known_tag_sum": None,
        "tag_count_largest_single_tag": None,
        "tag_count_returned_sum": None,
        "tag_count_high_overlap_scenario": None,
        "tag_count_no_overlap_scenario": None,
        "download_size_bytes": None,
        "download_size_label": "Not yet measurable from Taginfo metadata",
        "temporary_processing_bytes": None,
        "final_database_bytes": None,
        "spatial_index_bytes": None,
        "available_disk_bytes": disk.free,
        "local_global_database_bytes": cache["database_bytes"],
        "local_global_record_count": cache["record_count"],
        "local_global_spatial_index": cache["spatial_index"],
        "local_global_records_by_layer": cache["records_by_layer"],
        "required_disk_bytes": None,
        "size_estimate_status": "incomplete",
        "size_estimate_note": (
            "Taginfo reports object counts, not filtered geometry payload sizes. "
            "The separate Geofabrik catalogue measures regional PBF payloads. "
            "Temporary location-index and final SQLite database growth remain unmeasured "
            "until a representative PBF import is benchmarked."
        ),
        "download_started": False,
        "bulk_download_started": False,
        "user_approval_required": True,
        "bulk_download_included_in_candidate": True,
    }
    try:
        metadata = count_fetcher()
        counts = metadata.get("counts") or {}
        result["tag_counts"] = counts
        present = [int(v) for v in counts.values() if int(v) > 0]
        expected_pairs = len({(key, value) for _, key, value in TAG_REGISTER})
        result["tag_count_rows_returned"] = len(counts)
        result["tag_counts_complete"] = len(counts) >= expected_pairs
        if present:
            largest_single_tag = max(present)
            returned_tag_sum = sum(present)
            result["matched_object_count_known_tag_sum"] = returned_tag_sum
            result["tag_count_largest_single_tag"] = largest_single_tag
            result["tag_count_returned_sum"] = returned_tag_sum
            result["tag_count_high_overlap_scenario"] = largest_single_tag
            if result["tag_counts_complete"]:
                result["tag_count_no_overlap_scenario"] = returned_tag_sum
        result["source_freshness"] = metadata.get("data_until")
        result["taginfo_response_bytes"] = metadata.get("response_bytes")
        result["status"] = "measured" if result["tag_counts_complete"] else "partial"
    except (OSError, urllib.error.URLError, TimeoutError, ValueError, RuntimeError) as exc:
        result["status"] = "unavailable"
        result["source_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    _atomic_json(PREFLIGHT_PATH if data_dir is None else directory / PREFLIGHT_PATH.name, result)
    return result

def read_preflight(data_dir: Path | None = None) -> dict[str, Any] | None:
    path = (Path(data_dir).resolve() if data_dir else APP_DATA) / PREFLIGHT_PATH.name
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else None
    except (OSError, ValueError):
        return None

def begin_global_dataset_refresh(dataset_id: str, data_dir: Path | None = None) -> None:
    """Begin a snapshot refresh without deleting the last successful dataset."""
    if not dataset_id:
        raise ValueError("Dataset ID is required")
    initialize_global_cache(data_dir)
    with sqlite3.connect(_db_path(data_dir)) as db:
        db.execute("DELETE FROM global_feature_dataset_seen WHERE dataset_id=?", (dataset_id,))
        db.commit()


def finish_global_dataset_refresh(dataset_id: str, data_dir: Path | None = None) -> dict[str, int]:
    """Prune features removed upstream only after a complete successful snapshot import."""
    path = _db_path(data_dir)
    initialize_global_cache(data_dir)
    with sqlite3.connect(path) as db:
        db.execute("""DELETE FROM global_feature_datasets
                      WHERE dataset_id=? AND feature_id NOT IN
                      (SELECT feature_id FROM global_feature_dataset_seen WHERE dataset_id=?)""",
                   (dataset_id, dataset_id))
        db.execute("DELETE FROM global_feature_dataset_seen WHERE dataset_id=?", (dataset_id,))
        db.execute("""DELETE FROM global_features
                      WHERE source='Geofabrik / OpenStreetMap'
                      AND NOT EXISTS (SELECT 1 FROM global_feature_datasets d WHERE d.feature_id=global_features.feature_id)""")
        db.commit()
        remaining = int(db.execute("SELECT COUNT(*) FROM global_feature_datasets WHERE dataset_id=?", (dataset_id,)).fetchone()[0])
    return {"dataset_feature_count": remaining, "database_bytes": path.stat().st_size if path.exists() else 0}
