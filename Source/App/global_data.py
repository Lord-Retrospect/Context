"""Context 1.2 global-data preflight.

This module deliberately performs metadata-only sizing. It never downloads OSM
planet data or starts bulk acquisition. Taginfo counts are object-tag counts,
not unique feature counts or byte-size measurements; overlapping tags are
reported as a lower/upper object-count interval.
"""
from __future__ import annotations

import json
import os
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
    ("Renewable energy", "plant:source", "geothermal"), ("Renewable energy", "generator:source", "geothermal"),
    # Non-renewable generation.
    ("Non-renewable energy", "plant:source", "oil"), ("Non-renewable energy", "generator:source", "oil"),
    ("Non-renewable energy", "plant:source", "petroleum"), ("Non-renewable energy", "generator:source", "petroleum"),
    ("Non-renewable energy", "plant:source", "gas"), ("Non-renewable energy", "generator:source", "gas"),
    ("Non-renewable energy", "plant:source", "natural_gas"), ("Non-renewable energy", "generator:source", "natural_gas"),
    ("Non-renewable energy", "plant:source", "coal"), ("Non-renewable energy", "generator:source", "coal"),
    ("Non-renewable energy", "plant:source", "nuclear"), ("Non-renewable energy", "generator:source", "nuclear"),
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
    with urllib.request.urlopen(request, timeout=timeout) as response:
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
    result: dict[str, Any] = {
        "status": "measured",
        "created_at": _utc_now(),
        "application_version": "1.2",
        "scope": "approved OSM infrastructure tag register; separate providers and dynamic feeds are not included",
        "source": "OpenStreetMap Taginfo API v4",
        "source_freshness": None,
        "tag_count_rows": len({(key, value) for _, key, value in TAG_REGISTER}),
        "tag_counts": {},
        "matched_object_count_lower_bound": None,
        "matched_object_count_upper_bound": None,
        "download_size_bytes": None,
        "download_size_label": "Not yet measurable from Taginfo metadata",
        "temporary_processing_bytes": None,
        "final_database_bytes": None,
        "spatial_index_bytes": None,
        "available_disk_bytes": disk.free,
        "required_disk_bytes": None,
        "size_estimate_status": "incomplete",
        "size_estimate_note": (
            "Taginfo reports object counts, not filtered geometry payload sizes. "
            "A representative extraction and database/index calibration are required "
            "before a defensible byte estimate can be shown."
        ),
        "download_started": False,
        "bulk_download_started": False,
        "user_approval_required": True,
        "bulk_download_included_in_candidate": False,
    }
    try:
        metadata = count_fetcher()
        counts = metadata.get("counts") or {}
        result["tag_counts"] = counts
        present = [int(v) for v in counts.values() if int(v) > 0]
        if present:
            # Max count is a conservative lower bound; sum is an upper bound before deduplication.
            result["matched_object_count_lower_bound"] = max(present)
            result["matched_object_count_upper_bound"] = sum(present)
        result["source_freshness"] = metadata.get("data_until")
        result["taginfo_response_bytes"] = metadata.get("response_bytes")
        result["status"] = "partial" if len(counts) < len(TAG_REGISTER) else "measured"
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

def acquisition_not_included_response() -> tuple[dict[str, Any], int]:
    """Fail closed: 1.2 validation candidates never start bulk acquisition."""
    return ({
        "status": "blocked",
        "code": "bulk_acquisition_not_included",
        "message": "Bulk global-data acquisition is not included in this Context 1.2 validation candidate. No download was started. A separate implementation and explicit user approval are required.",
        "download_started": False,
        "user_approval_required": True,
    }, 409)
