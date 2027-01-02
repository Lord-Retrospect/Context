"""Resumable bulk acquisition of approved OpenStreetMap infrastructure extracts.

Geofabrik provides free regional OSM PBF extracts. This module stages one
non-overlapping top-level extract at a time, verifies it, and imports only the
approved Context infrastructure tags into the existing SQLite cache. It never
starts automatically: the caller must explicitly confirm a selected set.
"""
from __future__ import annotations

import netutil
import hashlib
import json
import os
import re
import shutil
import sqlite3
import threading
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import global_data

INDEX_URL = "https://download.geofabrik.de/index-v1-nogeom.json"
USER_AGENT = "Context/1.3 (local open-data bulk acquisition; OSM attribution retained)"
CHUNK_BYTES = 1024 * 1024
MAX_RESPONSE_BYTES = 8_000_000
CATALOGUE_MAX_WORKERS = 4
MAX_SELECTED_EXTRACTS = 50
MAX_PBF_PACKET_BYTES = 9_000_000_000
CATALOGUE_RETRY_ATTEMPTS = 3
CATALOGUE_RETRY_BASE_SECONDS = 0.5
STATE_NAME = "bulk-acquisition-state.json"
STAGING_DIR = "bulk/osm"
LAYER_BY_TAG = {
    ("Data Centres", "industrial", "data_centre"): "comms-data-centres",
    ("Data Centres", "industrial", "data_center"): "comms-data-centres",
    ("Data Centres", "man_made", "data_centre"): "comms-data-centres",
    ("Data Centres", "man_made", "data_center"): "comms-data-centres",
    ("Data Centres", "building", "data_center"): "comms-data-centres",
    ("Data Centres", "building", "data_centre"): "comms-data-centres",
    ("Data Centres", "telecom", "data_center"): "comms-data-centres",
    ("Data Centres", "telecom", "data_centre"): "comms-data-centres",
}
_VALUE_LAYER = {
    "solar": "energy-solar", "wind": "energy-wind", "hydro": "energy-hydro",
    "biomass": "energy-bioenergy", "biogas": "energy-bioenergy",
    "geothermal": "energy-geothermal", "oil": "energy-oil",
    "petroleum": "energy-oil", "gas": "energy-gas", "natural_gas": "energy-gas",
    "coal": "energy-coal", "nuclear": "energy-nuclear",
}

_lock = threading.RLock()
_worker: threading.Thread | None = None
_cancel = threading.Event()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _state_path(data_dir: Path) -> Path:
    return Path(data_dir).resolve() / STATE_NAME


def _write_state(data_dir: Path, payload: dict[str, Any]) -> None:
    global_data._atomic_json(_state_path(data_dir), payload)


def _write_state_file(path: Path, payload: dict[str, Any]) -> None:
    global_data._atomic_json(path, {key: value for key, value in payload.items() if not key.startswith("_")})


def read_state(data_dir: Path | None = None) -> dict[str, Any]:
    directory = Path(data_dir or global_data.APP_DATA).resolve()
    try:
        value = json.loads(_state_path(directory).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {"status": "not_started"}
    except (OSError, ValueError):
        return {"status": "not_started", "download_started": False, "download_active": False}


def _request_json(url: str, timeout: int = 45) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    last_error = None
    for attempt in range(CATALOGUE_RETRY_ATTEMPTS):
        try:
            with netutil.urlopen(request, timeout=timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError("Geofabrik index exceeded the safe response-size limit")
            payload = json.loads(raw.decode("utf-8-sig"))
            if not isinstance(payload, dict):
                raise ValueError("Geofabrik returned an invalid index")
            return payload
        except (OSError, urllib.error.URLError, TimeoutError, ValueError) as exc:
            last_error = exc
            if attempt + 1 < CATALOGUE_RETRY_ATTEMPTS:
                time.sleep(CATALOGUE_RETRY_BASE_SECONDS * (2 ** attempt))
    if last_error:
        raise last_error
    raise RuntimeError("Geofabrik index request failed without an error detail")


def _head_size(url: str, timeout: int = 30) -> int | None:
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    for attempt in range(CATALOGUE_RETRY_ATTEMPTS):
        try:
            with netutil.urlopen(request, timeout=timeout) as response:
                value = response.headers.get("Content-Length")
                return int(value) if value and value.isdigit() else None
        except (OSError, urllib.error.URLError, TimeoutError, ValueError):
            if attempt + 1 < CATALOGUE_RETRY_ATTEMPTS:
                time.sleep(CATALOGUE_RETRY_BASE_SECONDS * (2 ** attempt))
    return None


def _remote_md5(url: str, timeout: int = 20) -> str | None:
    request = urllib.request.Request(url + ".md5", headers={"User-Agent": USER_AGENT})
    for attempt in range(CATALOGUE_RETRY_ATTEMPTS):
        try:
            with netutil.urlopen(request, timeout=timeout) as response:
                text = response.read(4096).decode("ascii", "replace")
            match = re.search(r"\b([a-fA-F0-9]{32})\b", text)
            return match.group(1).lower() if match else None
        except (OSError, urllib.error.URLError, TimeoutError):
            if attempt + 1 < CATALOGUE_RETRY_ATTEMPTS:
                time.sleep(CATALOGUE_RETRY_BASE_SECONDS * (2 ** attempt))
    return None


def list_extracts(index_fetcher: Callable[[str], dict[str, Any]] = _request_json,
                  size_fetcher: Callable[[str], int | None] = _head_size,
                  md5_fetcher: Callable[[str], str | None] = _remote_md5,
                  measure_ids: set[str] | None = None) -> dict[str, Any]:
    """Return the complete Geofabrik hierarchy; probe PBF sizes only for selected IDs."""
    payload = index_fetcher(INDEX_URL)
    features = payload.get("features") or []
    candidates: list[tuple[str, str, str, str | None]] = []
    for feature in features:
        props = feature.get("properties") or {}
        urls = props.get("urls") or {}
        url = urls.get("pbf")
        extract_id = str(props.get("id") or feature.get("id") or "").strip("/")
        if not extract_id or not isinstance(url, str) or not url.startswith("https://download.geofabrik.de/"):
            continue
        parent = props.get("parent")
        parent_id = str(parent).strip("/") if parent not in (None, "") else (extract_id.rsplit("/", 1)[0] if "/" in extract_id else None)
        candidates.append((extract_id, str(props.get("name") or extract_id.rsplit("/", 1)[-1]), url, parent_id))

    requested = {str(value).strip("/") for value in (measure_ids or set())}
    names = {extract_id: name for extract_id, name, _url, _parent in candidates}

    def measure(candidate: tuple[str, str, str, str | None]) -> dict[str, Any]:
        extract_id, name, url, parent_id = candidate
        should_measure = extract_id in requested
        size = size_fetcher(url) if should_measure else None
        checksum = md5_fetcher(url) if should_measure else None
        parts = extract_id.split("/")
        ancestor_ids = ["/".join(parts[:index]) for index in range(1, len(parts))]
        path_name = " / ".join([names.get(value, value) for value in ancestor_ids] + [name])
        return {
            "id": extract_id, "name": name, "path_name": path_name,
            "parent_id": parent_id, "depth": len(parts) - 1, "url": url,
            "size_bytes": size, "size_status": ("measured" if size is not None else "unknown") if should_measure else "not_measured",
            "source_version": checksum, "source": "Geofabrik / OpenStreetMap",
            "license": "ODbL 1.0; attribution required",
        }

    extracts: list[dict[str, Any]] = []
    if candidates:
        with ThreadPoolExecutor(max_workers=min(CATALOGUE_MAX_WORKERS, len(candidates))) as executor:
            futures = [executor.submit(measure, candidate) for candidate in candidates]
            for future in as_completed(futures):
                extracts.append(future.result())
    extracts.sort(key=lambda row: (row["depth"], row["id"]))
    measured = [item for item in extracts if item["size_bytes"] is not None]
    all_sizes_measured = bool(extracts) and len(measured) == len(extracts)
    status = "measured" if all_sizes_measured else "partial" if measured else "catalogued"
    return {
        "status": status, "source": INDEX_URL, "created_at": _now(),
        "extracts": extracts,
        "total_download_bytes": sum(int(x["size_bytes"]) for x in extracts) if all_sizes_measured else None,
        "measured_download_bytes": sum(int(x["size_bytes"]) for x in measured),
        "measured_extract_count": len(measured), "all_sizes_measured": all_sizes_measured,
        "available_disk_bytes": shutil.disk_usage(global_data.APP_DATA).free,
        "database_and_processing_space": "not_measured",
        "temporary_processing_bytes": None, "final_database_bytes": None,
        "required_free_disk_bytes": None, "maximum_selected_extracts": MAX_SELECTED_EXTRACTS,
        "maximum_packet_bytes": MAX_PBF_PACKET_BYTES,
        "download_started": False,
    }


def overlapping_extract_ids(region_ids: list[str] | set[str]) -> list[tuple[str, str]]:
    """Return selected parent/child pairs that would download overlapping geography."""
    ids = sorted({str(value).strip("/") for value in region_ids})
    return [(parent, child) for parent in ids for child in ids
            if parent != child and child.startswith(parent + "/")]



class BadGeometry(RuntimeError):
    """One tagged object could not be turned into geometry; skip it, keep the extract."""


def _site_relations(osmium, path: Path) -> dict[tuple[str, int], tuple[int, dict[str, str]]]:
    """Map a member of each tagged type=site spaceport relation to that relation."""
    members: dict[tuple[str, int], tuple[int, dict[str, str]]] = {}
    for relation in osmium.FileProcessor(str(path), osmium.osm.RELATION):
        tags = {str(tag.k): str(tag.v) for tag in relation.tags}
        if tags.get("type") != "site" or "ports-spaceports" not in _layer_for_tags(tags):
            continue
        for member in relation.members:
            if member.type in ("n", "w"):
                members[(member.type, int(member.ref))] = (int(relation.id), tags)
                break
    return members


NON_ENERGY_CONTENTS = {"water", "drinking_water", "rainwater", "wastewater", "sewage", "slurry", "manure", "milk", "wine", "beer", "grain", "silage"}


def _layer_for_tags(tags: dict[str, str]) -> set[str]:
    layers: set[str] = set()
    for category, key, value in global_data.TAG_REGISTER:
        if tags.get(key) != value:
            continue
        mapped = LAYER_BY_TAG.get((category, key, value))
        if mapped:
            layers.add(mapped)
        elif category in ("Renewable energy", "Non-renewable energy"):
            layer = _VALUE_LAYER.get(value)
            if layer:
                layers.add(layer)
        elif category == "Energy transfer/support":
            if key == "man_made" and value == "pipeline":
                layers.add("energy-pipelines")
            elif key == "industrial" and value == "refinery":
                layers.add("energy-refineries")
            elif key == "power" and value == "substation":
                layers.add("energy-substations")
            elif key == "industrial" and value == "lng_terminal":
                layers.add("energy-lng-terminals")
            elif value in {"tank_farm", "storage", "storage_tank"}:
                layers.add("energy-storage-facilities")
        elif category == "Ports / Air":
            layers.add("ports-airports")
        elif category == "Ports / Sea":
            layers.add("ports-seaports")
        elif category == "Ports / Land":
            layers.add("ports-border-crossings")
        elif category == "Ports / Space":
            layers.add("ports-spaceports")
    # Energy pipelines may be identified by multiple source-specific commodity fields.
    pipeline_fields = ("substance", "content", "product", "commodity", "resource", "pipeline", "pipeline:type")
    commodities = {part.strip().lower() for key in pipeline_fields for part in str(tags.get(key) or "").split(";") if part.strip()}
    energy_commodities = {"gas", "natural_gas", "natural gas", "oil", "crude_oil", "crude oil", "petroleum",
                          "petroleum_products", "petroleum products", "refined_products", "refined products",
                          "fuel", "diesel", "petrol", "gasoline", "kerosene", "aviation_fuel", "aviation fuel",
                          "hydrogen", "lpg", "ngl", "condensate"}
    pipeline_lifecycle = any(tags.get(key) == "pipeline" for key in
                             ("disused:man_made", "abandoned:man_made", "construction:man_made",
                              "proposed:man_made", "planned:man_made"))
    if (tags.get("man_made") == "pipeline" or pipeline_lifecycle or tags.get("man_made") == "petroleum_pipeline"):
        if tags.get("man_made") == "petroleum_pipeline" or not commodities or commodities.intersection(energy_commodities):
            layers.add("energy-pipelines")
        else:
            layers.discard("energy-pipelines")
    # Water, sewage and farm pipelines or tanks are not energy infrastructure.
    non_energy = {part.strip().lower() for key in ("substance", "content") for part in str(tags.get(key) or "").split(";") if part.strip()}
    if non_energy and non_energy.issubset(NON_ENERGY_CONTENTS) and not commodities.intersection(energy_commodities):
        layers -= {"energy-pipelines", "energy-storage-facilities"}
    return layers


def _feature_from_object(obj: Any, factory: Any) -> tuple[str, dict[str, Any], str] | None:
    tags = {str(tag.k): str(tag.v) for tag in obj.tags}
    layers = _layer_for_tags(tags)
    if not layers:
        return None
    try:
        if obj.is_node():
            if not obj.location.valid():
                return None
            geometry = json.loads(factory.create_point(obj.location))
            osm_type, osm_id = "node", int(obj.id)
        elif obj.is_way():
            if obj.is_closed() or len(obj.nodes) < 2:
                return None
            geometry = json.loads(factory.create_linestring(obj))
            osm_type, osm_id = "way", int(obj.id)
        elif obj.is_area():
            geometry = json.loads(factory.create_multipolygon(obj))
            osm_type = "way" if obj.from_way() else "relation"
            osm_id = int(obj.orig_id())
        else:
            return None
    except Exception as exc:
        raise BadGeometry(f"{getattr(obj, 'id', 'unknown')}: {str(exc)[:160]}") from exc
    if not isinstance(geometry, dict) or not geometry.get("coordinates"):
        raise BadGeometry(f"{getattr(obj, 'id', 'unknown')}: no usable geometry")
    raw_status = next((str(tags.get(key) or "").strip().lower() for key in
                       ("operational_status", "pipeline:status", "pipeline_status", "status", "operational")
                       if tags.get(key) not in (None, "")), "")
    construction_value = str(tags.get("construction") or tags.get("construction:state") or "").strip().lower()
    if (construction_value and construction_value not in {"no", "false", "0"}) or tags.get("construction:man_made") == "pipeline":
        pipeline_status = "under construction"
    elif tags.get("abandoned") == "yes" or tags.get("abandoned:man_made") == "pipeline":
        pipeline_status = "abandoned"
    elif tags.get("disused") == "yes" or tags.get("disused:man_made") == "pipeline":
        pipeline_status = "disused"
    elif tags.get("proposed:man_made") == "pipeline" or tags.get("planned:man_made") == "pipeline":
        pipeline_status = "planned"
    elif raw_status in {"operational", "operating", "active", "in_service", "in service", "functional", "open", "yes", "true", "1"}:
        pipeline_status = "operational"
    elif raw_status in {"damaged", "out_of_service", "out of service", "not_in_service", "temporarily_inactive", "decommissioned", "inactive", "offline", "closed", "no", "false", "0"}:
        pipeline_status = "out of service"
    else:
        pipeline_status = raw_status
    properties = {
        **tags,
        "osm_type": osm_type,
        "osm_id": osm_id,
        "name": tags.get("name") or tags.get("name:en") or "",
        "tags": tags,
        "asset_status": pipeline_status,
        "source": "Geofabrik / OpenStreetMap",
    }
    return geometry, properties, osm_type


def import_pbf(path: Path, data_dir: Path, dataset_id: str,
               progress: Callable[[int, int], None] | None = None, batch_size: int = 500) -> dict[str, Any]:
    """Stream a regional PBF into SQLite using a disk-backed OSM node-location index."""
    try:
        import osmium
    except ImportError as exc:
        raise RuntimeError("The PyOsmium parser is not installed in this Context build.") from exc
    global_data.begin_global_dataset_refresh(dataset_id, data_dir)
    index_dir = Path(data_dir) / STAGING_DIR
    index_dir.mkdir(parents=True, exist_ok=True)
    index_file = index_dir / f"{dataset_id.replace('/', '_')}.node-locations.idx"
    index_file.unlink(missing_ok=True)
    processor = osmium.FileProcessor(str(path)).with_locations(f"sparse_file_array,{index_file}").with_areas()
    factory = osmium.geom.GeoJSONFactory()
    batches: dict[str, list[dict[str, Any]]] = {}
    sites = _site_relations(osmium, path)
    skipped = 0
    written = 0
    seen = 0
    try:
        for obj in processor:
            if _cancel.is_set():
                raise InterruptedError("Bulk acquisition was paused by the user.")
            seen += 1
            if sites and (obj.is_node() or obj.is_way()):
                site = sites.get(("n" if obj.is_node() else "w", int(obj.id)))
                point = None
                if site and obj.is_node() and obj.location.valid():
                    point = [obj.location.lon, obj.location.lat]
                elif site and obj.is_way():
                    point = next(([n.location.lon, n.location.lat] for n in obj.nodes if n.location.valid()), None)
                if point:
                    relation_id, tags = site
                    batches.setdefault("ports-spaceports", []).append({"type": "Feature",
                        "geometry": {"type": "Point", "coordinates": point},
                        "properties": {"osm_type": "relation", "osm_id": relation_id, "name": tags.get("name:en") or tags.get("name") or "",
                                       "tags": tags, "source": "Geofabrik / OpenStreetMap"}})
            try:
                parsed = _feature_from_object(obj, factory)
            except BadGeometry:
                skipped += 1
                continue
            if parsed is None:
                continue
            geometry, properties, _ = parsed
            for layer in _layer_for_tags(properties["tags"]):
                batches.setdefault(layer, []).append({
                    "type": "Feature", "geometry": geometry, "properties": properties,
                })
                if len(batches[layer]) >= batch_size:
                    result = global_data.upsert_global_features(
                        layer, {"type": "FeatureCollection", "features": batches[layer]},
                        source="Geofabrik / OpenStreetMap", data_dir=data_dir, dataset_id=dataset_id,
                    )
                    written += result["written"]
                    batches[layer].clear()
            if progress and seen % 100_000 == 0:
                progress(seen, written)
        for layer, features in batches.items():
            if features:
                result = global_data.upsert_global_features(
                    layer, {"type": "FeatureCollection", "features": features},
                    source="Geofabrik / OpenStreetMap", data_dir=data_dir, dataset_id=dataset_id,
                )
                written += result["written"]
        if progress:
            progress(seen, written)
        snapshot = global_data.finish_global_dataset_refresh(dataset_id, data_dir)
        return {"objects_scanned": seen, "features_written": written, "objects_skipped": skipped,
                "dataset_feature_count": snapshot["dataset_feature_count"],
                "database_bytes": snapshot["database_bytes"]}
    finally:
        processor = None
        import gc
        gc.collect()
        try:
            index_file.unlink(missing_ok=True)
        except OSError:
            pass

def _download_resumable(url: str, destination: Path, expected_size: int | None,
                        progress: Callable[[int], None]) -> tuple[int, str]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file() and (expected_size is None or destination.stat().st_size == expected_size):
        digest = hashlib.sha256()
        with destination.open("rb") as stream:
            for chunk in iter(lambda: stream.read(CHUNK_BYTES), b""):
                digest.update(chunk)
        return destination.stat().st_size, digest.hexdigest()
    partial = destination.with_suffix(destination.suffix + ".part")
    offset = partial.stat().st_size if partial.exists() else 0
    if expected_size is not None and offset > expected_size:
        partial.unlink()
        offset = 0
    headers = {"User-Agent": USER_AGENT}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    request = urllib.request.Request(url, headers=headers)
    with netutil.urlopen(request, timeout=90) as response:
        append = offset > 0 and response.status == 206
        if append:
            content_range = response.headers.get("Content-Range", "")
            if not content_range.startswith(f"bytes {offset}-"):
                partial.unlink(missing_ok=True)
                raise IOError("Provider returned a mismatched Content-Range; partial extract was discarded.")
        if not append:
            offset = 0
        mode = "ab" if append else "wb"
        total = offset
        with partial.open(mode) as stream:
            while True:
                if _cancel.is_set():
                    raise InterruptedError("Bulk acquisition was paused by the user.")
                chunk = response.read(CHUNK_BYTES)
                if not chunk:
                    break
                stream.write(chunk)
                total += len(chunk)
                progress(total)
            stream.flush()
            os.fsync(stream.fileno())
    if expected_size is not None and total != expected_size:
        raise IOError(f"Extract size mismatch: expected {expected_size} bytes, received {total}.")
    digest = hashlib.sha256()
    with partial.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_BYTES), b""):
            digest.update(chunk)
    os.replace(partial, destination)
    return total, digest.hexdigest()


def _verify_md5(url: str, file_path: Path) -> dict[str, Any]:
    request = urllib.request.Request(url + ".md5", headers={"User-Agent": USER_AGENT})
    try:
        with netutil.urlopen(request, timeout=20) as response:
            text = response.read(4096).decode("ascii", "replace")
        match = re.search(r"\b([a-fA-F0-9]{32})\b", text)
        if not match:
            return {"status": "unavailable", "verified": False}
        digest = hashlib.md5()
        with file_path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(CHUNK_BYTES), b""):
                digest.update(chunk)
        valid = digest.hexdigest().lower() == match.group(1).lower()
        return {"status": "passed" if valid else "failed", "verified": valid}
    except (OSError, urllib.error.URLError, TimeoutError):
        return {"status": "unavailable", "verified": False}


def _set_sync_state(data_dir: Path, dataset_id: str, **values: Any) -> None:
    global_data.initialize_global_cache(data_dir)
    allowed = {"source", "source_version", "last_checked_at", "last_success_at", "record_count",
               "download_bytes", "database_bytes", "status", "error"}
    fields = {key: value for key, value in values.items() if key in allowed}
    with sqlite3.connect(global_data._db_path(data_dir)) as db:
        existing = db.execute("SELECT dataset_id FROM global_sync_state WHERE dataset_id=?", (dataset_id,)).fetchone()
        if existing:
            assignments = ",".join(f"{key}=?" for key in fields)
            db.execute(f"UPDATE global_sync_state SET {assignments} WHERE dataset_id=?", (*fields.values(), dataset_id))
        else:
            row = {"dataset_id": dataset_id, **fields}
            columns = ",".join(row)
            placeholders = ",".join("?" for _ in row)
            db.execute(f"INSERT INTO global_sync_state({columns}) VALUES({placeholders})", tuple(row.values()))
        db.commit()


def _run_worker(data_dir: Path, extracts: list[dict[str, Any]], total_bytes: int) -> None:
    started = time.time()
    state = {"status": "running", "started_at": _now(), "finished_at": None,
             "download_started": True, "download_active": True, "total_bytes": total_bytes, "downloaded_bytes": 0,
             "current_extract": None, "phase": "preparing", "phase_started_at": _now(),
             "current_extract_size_bytes": 0, "current_extract_downloaded_bytes": 0,
             "current_extract_initial_bytes": 0, "extracts": [], "objects_scanned": 0,
             "features_written": 0, "error": None, "source": "Geofabrik / OpenStreetMap"}
    _write_state(data_dir, state)
    completed_bytes = 0
    active_extract_id: str | None = None
    try:
        for extract in extracts:
            active_extract_id = None
            if _cancel.is_set():
                raise InterruptedError("Bulk acquisition was paused by the user.")
            extract_id = extract["id"]
            active_extract_id = extract_id
            destination = data_dir / STAGING_DIR / f"{extract_id.replace('/', '_')}.osm.pbf"
            free_bytes = shutil.disk_usage(data_dir).free
            required_free_bytes = int(extract["size_bytes"]) * 3 + 5 * 1024**3
            if free_bytes < required_free_bytes:
                raise OSError(f"Insufficient disk space before downloading {extract_id}: {free_bytes} bytes free; {required_free_bytes} bytes required for this packet and processing headroom.")
            state["current_extract"] = extract["name"]
            partial_path = destination.with_suffix(destination.suffix + ".part")
            initial_bytes = partial_path.stat().st_size if partial_path.exists() else 0
            state.update({"phase": "downloading", "phase_started_at": _now(),
                          "current_extract_size_bytes": extract["size_bytes"],
                          "current_extract_downloaded_bytes": initial_bytes,
                          "current_extract_initial_bytes": initial_bytes})
            state["extracts"].append({"id": extract_id, "name": extract["name"], "status": "downloading"})
            _write_state(data_dir, state)

            def download_progress(value: int) -> None:
                if value < state["current_extract_initial_bytes"]:
                    state["current_extract_initial_bytes"] = 0
                    state["phase_started_at"] = _now()
                state["current_extract_downloaded_bytes"] = value
                state["downloaded_bytes"] = completed_bytes + value
                state["progress_percent"] = round(100 * state["downloaded_bytes"] / total_bytes, 2) if total_bytes else None
                _write_state(data_dir, state)

            received, sha256 = _download_resumable(extract["url"], destination, extract["size_bytes"], download_progress)
            state["current_extract_downloaded_bytes"] = received
            state["downloaded_bytes"] = completed_bytes + received
            state["progress_percent"] = round(100 * state["downloaded_bytes"] / total_bytes, 2) if total_bytes else None
            state.update({"phase": "processing", "phase_started_at": _now()})
            _write_state(data_dir, state)
            verification = _verify_md5(extract["url"], destination)
            if verification["status"] == "failed":
                destination.unlink(missing_ok=True)
                raise IOError(f"Geofabrik checksum failed for {extract_id}; invalid staged file was discarded.")
            _set_sync_state(data_dir, extract_id, source="Geofabrik / OpenStreetMap",
                            source_version=extract.get("source_version"), last_checked_at=_now(),
                            download_bytes=received, status="processing", error=None)
            base_objects = state["objects_scanned"]
            base_features = state["features_written"]
            def import_progress(objects: int, written: int) -> None:
                state["objects_scanned"] = base_objects + objects
                state["features_written"] = base_features + written
                _write_state(data_dir, state)
            imported = import_pbf(destination, data_dir, dataset_id=extract_id, progress=import_progress)
            completed_bytes += received
            _set_sync_state(data_dir, extract_id, source="Geofabrik / OpenStreetMap",
                            source_version=extract.get("source_version"), last_checked_at=_now(),
                            last_success_at=_now(), record_count=imported["dataset_feature_count"],
                            download_bytes=received, database_bytes=imported["database_bytes"],
                            status="complete", error=None)
            state["extracts"][-1].update({"status": "complete", "download_bytes": received,
                                          "sha256": sha256, "provider_checksum": verification,
                                          "imported": imported})
            state["downloaded_bytes"] = completed_bytes
            _write_state(data_dir, state)
            try:
                destination.unlink(missing_ok=True)
            except OSError as cleanup_error:
                state["extracts"][-1]["cleanup_warning"] = str(cleanup_error)[:300]
            active_extract_id = None
        state.update({"status": "complete", "phase": "complete", "finished_at": _now(), "current_extract": None,
                      "progress_percent": 100, "elapsed_seconds": round(time.time() - started, 1)})
    except InterruptedError as exc:
        state.update({"status": "paused", "phase": "paused", "error": str(exc), "finished_at": _now()})
        if active_extract_id:
            try:
                _set_sync_state(data_dir, active_extract_id, source="Geofabrik / OpenStreetMap",
                                last_checked_at=_now(), status="paused", error=str(exc)[:500])
            except Exception as sync_error:
                state["sync_state_error"] = str(sync_error)[:300]
            for item in reversed(state["extracts"]):
                if item.get("id") == active_extract_id:
                    item.update({"status": "paused", "error": str(exc)[:300]})
                    break
    except Exception as exc:
        error_text = f"{type(exc).__name__}: {str(exc)[:500]}"
        state.update({"status": "failed", "phase": "failed", "error": error_text,
                      "finished_at": _now()})
        if active_extract_id:
            try:
                _set_sync_state(data_dir, active_extract_id, source="Geofabrik / OpenStreetMap",
                                last_checked_at=_now(), status="failed", error=error_text)
            except Exception as sync_error:
                state["sync_state_error"] = str(sync_error)[:300]
            for item in reversed(state["extracts"]):
                if item.get("id") == active_extract_id:
                    item.update({"status": "failed", "error": error_text[:300]})
                    break
    finally:
        state["download_active"] = state.get("status") == "running"
        _write_state(data_dir, state)


def start_acquisition(region_ids: list[str], confirm: bool, data_dir: Path | None = None,
                      catalog_fetcher: Callable[[], dict[str, Any]] | None = None,
                      expected_sizes: dict[str, int] | None = None) -> dict[str, Any]:
    """Start explicitly confirmed selected regional extracts in a background worker."""
    global _worker
    directory = Path(data_dir or global_data.APP_DATA).resolve()
    if confirm is not True:
        return {"status": "blocked", "code": "confirmation_required", "download_started": False}
    wanted = {str(value).strip("/") for value in region_ids}
    if not wanted:
        return {"status": "error", "code": "invalid_extract_selection", "download_started": False}
    if len(wanted) > MAX_SELECTED_EXTRACTS:
        return {"status": "blocked", "code": "selection_too_large", "download_started": False,
                "maximum_selected_extracts": MAX_SELECTED_EXTRACTS}
    overlaps = overlapping_extract_ids(wanted)
    if overlaps:
        return {"status": "blocked", "code": "overlapping_extract_selection", "download_started": False,
                "overlapping_pairs": overlaps}
    with _lock:
        if _worker and _worker.is_alive():
            return {"status": "busy", "download_started": False, "message": "A bulk acquisition is already running."}
        catalog = catalog_fetcher() if catalog_fetcher else list_extracts(measure_ids=wanted)
        by_id = {str(item.get("id")): item for item in catalog.get("extracts", [])}
        selected = [by_id.get(value) for value in sorted(wanted)]
        if len(selected) != len(wanted) or any(item is None for item in selected):
            return {"status": "error", "code": "invalid_extract_selection", "download_started": False}
        if any(item.get("size_bytes") is None for item in selected):
            return {"status": "blocked", "code": "download_size_unknown", "download_started": False}
        if expected_sizes is not None:
            changed = [{"id": item["id"], "size_bytes": int(item["size_bytes"]), "source_version": item.get("source_version")}
                       for item in selected if str(expected_sizes.get(item["id"], "")) != str(item["size_bytes"])]
            if changed:
                return {"status": "blocked", "code": "measurement_changed", "download_started": False,
                        "measured_extracts": changed,
                        "message": "One or more PBF sizes changed since the user reviewed the catalogue. Review the updated measurements and confirm again."}
        current = {}
        with sqlite3.connect(global_data._db_path(directory)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='global_sync_state'").fetchone():
                current = {row[0]: (row[1], row[2]) for row in db.execute("SELECT dataset_id,source_version,status FROM global_sync_state").fetchall()}
        skipped = [item["id"] for item in selected if item.get("source_version") and current.get(item["id"]) == (item.get("source_version"), "complete")]
        selected = [item for item in selected if item["id"] not in skipped]
        if not selected:
            return {"status": "complete", "download_started": False, "message": "All selected extracts already match their latest verified source checksum.", "skipped_current": skipped}
        oversized = [{"id": item["id"], "size_bytes": int(item["size_bytes"])}
                     for item in selected if int(item["size_bytes"]) > MAX_PBF_PACKET_BYTES]
        if oversized:
            return {"status": "blocked", "code": "extract_exceeds_packet_limit", "download_started": False,
                    "oversized_extracts": oversized, "maximum_packet_bytes": MAX_PBF_PACKET_BYTES,
                    "message": "Select smaller non-overlapping child extracts; each packet must remain within the processing ceiling."}
        total_bytes = sum(int(item["size_bytes"]) for item in selected)
        largest_packet_bytes = max(int(item["size_bytes"]) for item in selected)
        free_bytes = shutil.disk_usage(directory).free
        safety_headroom = 2 * largest_packet_bytes + 5 * 1024**3
        minimum_required_bytes = largest_packet_bytes + safety_headroom
        if free_bytes < minimum_required_bytes:
            return {"status": "blocked", "code": "insufficient_disk_space", "download_started": False,
                    "download_bytes": total_bytes, "largest_packet_bytes": largest_packet_bytes,
                    "available_disk_bytes": free_bytes, "minimum_required_disk_bytes": minimum_required_bytes,
                    "minimum_download_headroom_bytes": safety_headroom,
                    "database_and_processing_space": "not_measured"}
        _cancel.clear()
        _worker = threading.Thread(target=_run_worker, args=(directory, selected, total_bytes),
                                   name="ContextBulkAcquisition", daemon=True)
        _worker.start()
        return {"status": "started", "download_started": True, "selected_extracts": [x["id"] for x in selected],
                "skipped_current": skipped, "download_bytes": total_bytes, "largest_packet_bytes": largest_packet_bytes, "available_disk_bytes": free_bytes, "minimum_required_disk_bytes": minimum_required_bytes,
                "maximum_packet_bytes": MAX_PBF_PACKET_BYTES,
                "database_and_processing_space": "not_measured",
                "warning": "The measured PBF payload does not include temporary location-index or final SQLite database growth."}


def pause_acquisition() -> dict[str, Any]:
    with _lock:
        if not _worker or not _worker.is_alive():
            return {"status": "idle", "download_started": False, "download_active": False}
        _cancel.set()
        return {"status": "pause_requested", "download_started": True, "download_active": True}
