"""One-action, whole-globe offline acquisition.

Builds a non-overlapping set of Geofabrik extracts (each within the approved
per-operation ceiling), then imports them one at a time beside the approved small
worldwide point datasets. Each dataset succeeds or fails on its own, and
completed datasets are not downloaded again.
"""
from __future__ import annotations

import shutil
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

import bulk_acquisition as bulk
import global_data

PLAN_NAME = "global-acquisition-plan.json"
STATE_NAME = "global-acquisition-state.json"
# Geofabrik convenience bundles that repeat geography available elsewhere.
COMPOSITE_EXTRACTS = {"alps", "dach", "britain-and-ireland", "sea",
                      "us-midwest", "us-northeast", "us-pacific", "us-south", "us-west"}
LIVE_ONLY = ["Earthquakes and natural events", "Weather and alerts", "Aircraft", "Satellites", "News and markets",
             "Basemap, terrain and historical boundary tiles (cached only as viewed)"]
_worker: threading.Thread | None = None
_cancel_pending = threading.Event()
_stop_requested = threading.Event()

Supplement = tuple[str, str, str, str, Callable[[], list[dict[str, Any]]]]  # id, name, layer, source, loader


def _leaf(extract_id: str) -> str:
    return extract_id.rsplit("/", 1)[-1]


def select_extracts(extracts: list[dict[str, Any]], size_of: Callable[[str], int | None],
                    ceiling: int = bulk.MAX_PBF_PACKET_BYTES) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Walk the hierarchy from the top, descending only where an extract exceeds the ceiling."""
    by_id = {item["id"]: item for item in extracts if _leaf(item["id"]) not in COMPOSITE_EXTRACTS}
    children: dict[str | None, list[dict[str, Any]]] = {}
    for item in by_id.values():
        parent = item["id"].rsplit("/", 1)[0] if "/" in item["id"] and item["id"].rsplit("/", 1)[0] in by_id else item.get("parent_id")
        children.setdefault(parent if parent in by_id else None, []).append(item)
    chosen: list[dict[str, Any]] = []
    unavailable: list[dict[str, Any]] = []
    level = list(children.get(None, []))
    while level:
        with ThreadPoolExecutor(max_workers=bulk.CATALOGUE_MAX_WORKERS) as pool:
            sizes = list(pool.map(lambda item: size_of(item["url"]), level))
        following: list[dict[str, Any]] = []
        for item, size in zip(level, sizes):
            kids = children.get(item["id"], [])
            if size is not None and size <= ceiling:
                chosen.append({**item, "size_bytes": size})
            elif kids:
                # "Great Britain" sits inside "United Kingdom" when both are siblings.
                leaves = {_leaf(kid["id"]) for kid in kids}
                following += [kid for kid in kids if not (_leaf(kid["id"]) == "great-britain" and "united-kingdom" in leaves)]
            else:
                unavailable.append({**item, "size_bytes": size, "reason": "Size could not be measured." if size is None
                                    else "Larger than the per-packet 9 GB processing ceiling and the provider offers no smaller parts."})
        level = following
    return sorted(chosen, key=lambda row: row["id"]), unavailable


def build_plan(data_dir: Path, catalog_fetcher: Callable[[], dict[str, Any]] | None = None,
               size_of: Callable[[str], int | None] | None = None) -> dict[str, Any]:
    directory = Path(data_dir).resolve()
    catalogue = (catalog_fetcher or bulk.list_extracts)()
    chosen, unavailable = select_extracts(catalogue.get("extracts", []), size_of or bulk._head_size)
    if not chosen:
        raise RuntimeError("No downloadable extracts could be measured. Check the connection and retry.")
    completed = _completed(directory)
    reused = [item for item in chosen if item["id"] in completed]
    pending = [item for item in chosen if item["id"] not in completed]
    total = sum(item["size_bytes"] for item in pending)
    reused_bytes = sum(item["size_bytes"] for item in reused)
    largest_packet_bytes = max((item["size_bytes"] for item in pending), default=0)
    available_disk_bytes = shutil.disk_usage(directory).free
    minimum_required_disk_bytes = (largest_packet_bytes * 3 + 5 * 1024 ** 3) if pending else 0
    plan = {
        "status": "ready", "created_at": bulk._now(), "extracts": chosen, "unavailable": unavailable,
        "packet_count": len(pending), "selected_packet_count": len(chosen),
        "reused_packet_count": len(reused), "reused_bytes": reused_bytes,
        "download_bytes": total,
        "largest_packet_bytes": largest_packet_bytes,
        "available_disk_bytes": available_disk_bytes,
        "minimum_required_disk_bytes": minimum_required_disk_bytes,
        "disk_space_assessment": "sufficient" if available_disk_bytes >= minimum_required_disk_bytes else "insufficient",
        "final_storage_bytes": None, "temporary_bytes": None,
        "storage_note": "Final database and temporary index sizes are not yet measured. Downloaded files are deleted "
                        "after import. Keep several times the largest packet free; each packet is checked before it starts.",
        "restrictions": "Geofabrik / OpenStreetMap, ODbL 1.0. Downloads run one at a time.",
        "live_only": LIVE_ONLY,
    }
    global_data._atomic_json(directory / PLAN_NAME, plan)
    return plan


def _load(path: Path) -> dict[str, Any] | None:
    import json
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else None
    except (OSError, ValueError):
        return None


def status(data_dir: Path) -> dict[str, Any]:
    directory = Path(data_dir).resolve()
    state = _load(directory / STATE_NAME) or {"status": "not_started", "datasets": []}
    if state.get("status") == "running" and not (_worker and _worker.is_alive()):
        state["status"] = "paused"
        state["error"] = "Context closed during acquisition. Press the button to resume."
    state["plan"] = _load(directory / PLAN_NAME) if state.get("include_osm", True) else None
    return state


def stop(data_dir: Path) -> dict[str, Any]:
    """Stop the active global acquisition at its next safe transfer/import boundary."""
    directory = Path(data_dir).resolve()
    state = _load(directory / STATE_NAME) or {"status": "not_started", "datasets": []}
    if not (_worker and _worker.is_alive()):
        return {"status": state.get("status", "idle"), "stop_requested": False,
                "message": "No active global acquisition is running."}
    _stop_requested.set()
    _cancel_pending.set()
    bulk._cancel.set()
    state.update(status="stopping", stop_requested=True,
                 error="Stop requested. The active operation is stopping safely; completed packages are retained.")
    bulk._write_state_file(directory / STATE_NAME, state)
    return {"status": "stopping", "stop_requested": True, "current": state.get("current")}


def cancel_pending(data_dir: Path) -> dict[str, Any]:
    """Finish the active dataset, then cancel all datasets that have not started."""
    _cancel_pending.set()
    directory = Path(data_dir).resolve()
    state = _load(directory / STATE_NAME) or {"status": "not_started", "datasets": []}
    if _worker and _worker.is_alive():
        return {"status": "cancelling_pending", "current": state.get("current")}
    cancelled = 0
    for row in state.get("datasets", []):
        if row.get("status") == "pending":
            row.update(status="cancelled", error="Cancelled before starting by the user.")
            cancelled += 1
    if cancelled:
        counts = {name: sum(1 for row in state.get("datasets", []) if row.get("status") == name)
                  for name in ("pending", "downloading", "processing", "complete", "failed", "unavailable", "cancelled")}
        state.update(status="cancelled", current=None, counts=counts,
                     error="Pending datasets were cancelled by the user.")
        bulk._write_state_file(directory / STATE_NAME, state)
    return {"status": "cancelled" if cancelled else "no_pending", "cancelled": cancelled}



def _completed(directory: Path) -> dict[str, tuple[str | None, int]]:
    global_data.initialize_global_cache(directory)
    with sqlite3.connect(global_data._db_path(directory)) as db:
        return {row[0]: (row[1], row[2]) for row in db.execute(
            "SELECT dataset_id,source_version,record_count FROM global_sync_state WHERE status='complete'")}


def _run(directory: Path, state: dict[str, Any], plan: dict[str, Any], supplements: list[Supplement]) -> None:
    last_write = 0.0

    def save(force: bool = True) -> None:
        nonlocal last_write
        if not force and time.monotonic() - last_write < 0.5:
            return
        last_write = time.monotonic()
        rows = state["datasets"]
        state["downloaded_bytes"] = sum(row["downloaded_bytes"] for row in rows)
        state["counts"] = {name: sum(row["status"] == name for row in rows)
                           for name in ("pending", "downloading", "processing", "complete", "failed", "unavailable", "cancelled")}
        bulk._write_state_file(directory / STATE_NAME, state)

    rows = {row["id"]: row for row in state["datasets"]}
    try:
        for dataset_id, _name, layer, source, loader in supplements:
            if _cancel_pending.is_set():
                for pending_row in rows.values():
                    if pending_row.get("status") == "pending":
                        pending_row.update(status="cancelled", error="Cancelled before starting by the user.")
                save()
                break
            if bulk._cancel.is_set():
                raise InterruptedError
            row = rows[dataset_id]
            if row.get("status") == "complete":
                continue
            row["status"], row["error"] = "downloading", None
            state["current"] = row["name"]
            save()
            try:
                features = loader()
                if not features:
                    raise RuntimeError("The provider returned no records.")
                result = global_data.upsert_global_features(layer, {"type": "FeatureCollection", "features": features},
                                                            source=source, data_dir=directory, dataset_id=dataset_id)
                row.update(status="complete", records=result["written"])
                bulk._set_sync_state(directory, dataset_id, source=source, status="complete", error=None,
                                     record_count=result["written"], last_success_at=bulk._now())
            except Exception as exc:
                row.update(status="failed", error=f"{type(exc).__name__}: {str(exc)[:300]}")
            save()

        for extract in plan["extracts"]:
            if _cancel_pending.is_set():
                for pending_row in rows.values():
                    if pending_row.get("status") == "pending":
                        pending_row.update(status="cancelled", error="Cancelled before starting by the user.")
                save()
                break
            row = rows[extract["id"]]
            if row["status"] == "complete":
                continue
            if bulk._cancel.is_set():
                raise InterruptedError
            state["current"] = row["name"]
            destination = directory / bulk.STAGING_DIR / f"{extract['id'].replace('/', '_')}.osm.pbf"
            try:
                free = shutil.disk_usage(directory).free
                needed = extract["size_bytes"] * 3 + 5 * 1024 ** 3
                if free < needed:
                    raise OSError(f"Not enough disk space: {free // 10**9} GB free, about {needed // 10**9} GB wanted.")
                row.update(status="downloading", error=None)
                save()
                checksum = bulk._remote_md5(extract["url"])

                def on_bytes(value: int, row=row) -> None:
                    now = time.monotonic()
                    mark = state.setdefault("_mark", [now, value])
                    if now - mark[0] >= 2:
                        state["speed_bytes_per_s"] = max(0, (value - mark[1]) / (now - mark[0]))
                        state["_mark"] = [now, value]
                    row["downloaded_bytes"] = value
                    save(False)

                for attempt in range(3):
                    try:
                        state.pop("_mark", None)
                        received, _sha = bulk._download_resumable(extract["url"], destination, extract["size_bytes"], on_bytes)
                        break
                    except InterruptedError:
                        raise
                    except OSError:
                        if attempt == 2:
                            raise
                        time.sleep(5 * (attempt + 1))
                row.update(status="processing", downloaded_bytes=received)
                state["speed_bytes_per_s"] = 0
                save()
                if bulk._verify_md5(extract["url"], destination)["status"] == "failed":
                    destination.unlink(missing_ok=True)
                    raise OSError("Checksum failed; the file was discarded.")

                def on_objects(objects: int, written: int, row=row) -> None:
                    row["records"] = written
                    save(False)

                imported = bulk.import_pbf(destination, directory, dataset_id=extract["id"], progress=on_objects)
                row.update(status="complete", records=imported["dataset_feature_count"], skipped=imported["objects_skipped"])
                bulk._set_sync_state(directory, extract["id"], source="Geofabrik / OpenStreetMap", source_version=checksum,
                                     status="complete", error=None, record_count=row["records"],
                                     download_bytes=received, last_success_at=bulk._now())
                destination.unlink(missing_ok=True)
            except InterruptedError:
                row["status"] = "pending"
                raise
            except Exception as exc:
                row.update(status="failed", error=f"{type(exc).__name__}: {str(exc)[:300]}")
            save()
        failed = any(row["status"] in ("failed", "unavailable") for row in state["datasets"])
        cancelled = any(row["status"] == "cancelled" for row in state["datasets"])
        state.update(status="cancelled" if cancelled else "completed_with_errors" if failed else "complete", current=None)
        if cancelled:
            state["error"] = "Pending datasets were cancelled after the active dataset finished."
    except InterruptedError:
        stopped = _stop_requested.is_set()
        state.update(status="stopped" if stopped else "paused", current=None,
                     stop_requested=stopped,
                     error="Stopped safely. Completed packages are retained; pending work can be resumed." if stopped
                     else "Paused safely. Completed packages are retained; pending work can be resumed.")
    except Exception as exc:
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
        cancelled = False
        if _cancel_pending.is_set():
            for row in state["datasets"]:
                if row.get("status") == "pending":
                    row.update(status="cancelled", error="Cancelled before starting by the user.")
                    cancelled = True
        state.update(status="cancelled" if cancelled else "failed", current=None,
                      error=error + (" Pending datasets were also cancelled." if cancelled else ""))
    state["speed_bytes_per_s"] = 0
    save()


def start(data_dir: Path, confirm: bool, supplements: list[Supplement],
          selected_datasets: list[str] | None = None, include_osm: bool = True) -> dict[str, Any]:
    """Start only selected independent supplements and, when selected, the shared OSM bundle."""
    global _worker
    directory = Path(data_dir).resolve()
    if confirm is not True:
        return {"status": "blocked", "code": "confirmation_required"}
    directory.mkdir(parents=True, exist_ok=True)
    _cancel_pending.clear()
    _stop_requested.clear()
    if selected_datasets is None:
        selected_supplements = list(supplements)
        include_osm = True
        selected_ids = [item[0] for item in supplements] + ["osm-infrastructure"]
    else:
        selected_ids = list(dict.fromkeys(str(value) for value in selected_datasets))
        if not selected_ids:
            return {"status": "blocked", "code": "no_selection"}
        selected_supplements = [item for item in supplements if item[0] in selected_ids]
        include_osm = bool(include_osm and any(value.startswith("osm-") for value in selected_ids))
    if not include_osm and not selected_supplements:
        return {"status": "blocked", "code": "no_datasets_selected"}
    if include_osm:
        plan = _load(directory / PLAN_NAME)
        if not plan:
            return {"status": "blocked", "code": "plan_required"}
    else:
        plan = {"status": "ready", "extracts": [], "unavailable": [], "packet_count": 0,
                "download_bytes": 0, "largest_packet_bytes": 0, "available_disk_bytes": shutil.disk_usage(directory).free,
                "final_storage_bytes": None, "temporary_bytes": None,
                "storage_note": "No OSM packet was selected; provider-specific final storage is not measured.",
                "restrictions": "Only selected independent public datasets will be acquired.", "live_only": LIVE_ONLY}
    if include_osm and plan.get("packet_count", 0):
        # Re-measure immediately before confirmation; disk may have changed since planning.
        free_bytes = shutil.disk_usage(directory).free
        largest_packet = int(plan.get("largest_packet_bytes") or 0)
        required_bytes = max(int(plan.get("minimum_required_disk_bytes") or 0),
                             largest_packet * 3 + 5 * 1024 ** 3)
        if not largest_packet or any(item.get("size_bytes") is None for item in plan.get("extracts", [])):
            return {"status": "blocked", "code": "download_size_unknown",
                    "message": "At least one selected packet has no verified size. Measure the packet catalogue again before downloading."}
        if free_bytes < required_bytes or plan.get("disk_space_assessment") != "sufficient":
            return {"status": "blocked", "code": "insufficient_disk_space", "available_disk_bytes": free_bytes,
                    "minimum_required_disk_bytes": required_bytes, "largest_packet_bytes": largest_packet,
                    "message": "Insufficient free space for the largest packet, extraction/import working set and safety reserve. No download was started."}
        if free_bytes < required_bytes:
            return {"status": "blocked", "code": "insufficient_disk_space", "available_disk_bytes": free_bytes,
                    "minimum_required_disk_bytes": required_bytes, "largest_packet_bytes": largest_packet,
                    "message": "The largest sequential PBF packet and processing headroom do not fit in available disk space."}
    with bulk._lock:
        if (bulk._worker and bulk._worker.is_alive()):
            return {"status": "busy", "message": "An acquisition is already running."}
        done = _completed(directory)
        datasets = [{"id": item[0], "name": item[1], "size_bytes": None, "downloaded_bytes": 0,
                     "status": "complete" if item[0] in done else "pending",
                     "records": done[item[0]][1] if item[0] in done else 0, "error": None,
                     "reused_records": done[item[0]][1] if item[0] in done else 0}
                    for item in selected_supplements]
        for extract in plan["extracts"]:
            complete = extract["id"] in done
            datasets.append({"id": extract["id"], "name": extract.get("path_name") or extract["name"],
                             "size_bytes": extract["size_bytes"], "downloaded_bytes": 0,
                             "reused_bytes": extract["size_bytes"] if complete else 0,
                             "status": "complete" if complete else "pending",
                             "records": done[extract["id"]][1] if complete else 0, "error": None})
        datasets += [{"id": item["id"], "name": item["name"], "size_bytes": item["size_bytes"], "downloaded_bytes": 0,
                      "status": "unavailable", "records": 0, "error": item["reason"]} for item in plan["unavailable"]]
        reused_bytes = sum(int(row.get("reused_bytes") or 0) for row in datasets)
        state = {"status": "running", "started_at": bulk._now(), "current": None, "datasets": datasets,
                 "total_bytes": plan["download_bytes"], "downloaded_bytes": 0, "reused_bytes": reused_bytes,
                 "include_osm": include_osm, "selected_datasets": selected_ids,
                 "speed_bytes_per_s": 0, "error": None}
        bulk._cancel.clear()
        bulk._write_state_file(directory / STATE_NAME, state)
        _worker = bulk._worker = threading.Thread(target=_run, args=(directory, state, plan, selected_supplements),
                                                  name="ContextGlobalAcquisition", daemon=True)
        _worker.start()
    return {"status": "started", "selected_datasets": selected_ids, "include_osm": include_osm}
