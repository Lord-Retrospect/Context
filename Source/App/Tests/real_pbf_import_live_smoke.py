"""Real-provider smoke test: download, verify, import and reread a small Geofabrik PBF.

This deliberately downloads only the small Malta regional extract. It does not
start the whole-globe acquisition plan.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

with tempfile.TemporaryDirectory(prefix="context-real-pbf-") as folder:
    os.environ["CONTEXT_DATA_DIR"] = str(Path(folder) / "data")
    import bulk_acquisition as bulk
    import global_data

    data_dir = Path(os.environ["CONTEXT_DATA_DIR"]).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    url = "https://download.geofabrik.de/europe/malta-latest.osm.pbf"
    result = {
        "status": "failed",
        "source": url,
        "full_world_download_started": False,
        "scope": "One small real Malta PBF only; no whole-globe packet was downloaded.",
    }
    try:
        size = bulk._head_size(url)
        if size is None or size <= 0:
            raise RuntimeError("Geofabrik did not publish a measurable Content-Length for the Malta PBF.")
        if size > 100 * 1024 * 1024:
            raise RuntimeError(f"Safety limit exceeded: Malta sample is {size} bytes; maximum is 100 MiB.")

        destination = data_dir / bulk.STAGING_DIR / "malta-live-smoke.osm.pbf"
        destination.parent.mkdir(parents=True, exist_ok=True)
        bulk._cancel.clear()
        received, sha256 = bulk._download_resumable(url, destination, size, lambda _value: None)
        if received != size:
            raise IOError(f"Downloaded {received} bytes but expected {size}.")

        verification = bulk._verify_md5(url, destination)
        if verification.get("status") == "failed":
            raise IOError("Geofabrik MD5 verification failed for the downloaded Malta PBF.")

        imported = bulk.import_pbf(destination, data_dir, dataset_id="live-smoke-malta")
        bulk._set_sync_state(
            data_dir,
            "live-smoke-malta",
            source="Geofabrik / OpenStreetMap",
            source_version=verification.get("md5"),
            last_checked_at=bulk._now(),
            last_success_at=bulk._now(),
            record_count=imported["dataset_feature_count"],
            download_bytes=received,
            database_bytes=imported["database_bytes"],
            status="complete",
            error=None,
        )

        if imported["objects_scanned"] <= 0 or imported["dataset_feature_count"] <= 0:
            raise RuntimeError(f"Real PBF import produced no stored infrastructure features: {imported}")

        # A new query connection verifies that the imported database is persisted
        # and readable after the importer has completed.
        layer_counts = {}
        for layer in sorted(global_data.GLOBAL_LAYER_KEYS):
            query = global_data.query_global_features(
                layer, (-180.0, -90.0, 180.0, 90.0), limit=20000, data_dir=data_dir
            )
            if query["records"]:
                layer_counts[layer] = query["records"]

        cache = global_data.global_cache_status(data_dir)
        sync = next((row for row in cache.get("sync_state", []) if row.get("dataset_id") == "live-smoke-malta"), None)
        if not sync or sync.get("status") != "complete":
            raise RuntimeError(f"Persisted dataset sync state is not complete: {sync}")

        result.update({
            "status": "passed" if verification.get("status") == "passed" else "partial",
            "packet_bytes": received,
            "sha256": sha256,
            "provider_md5": verification,
            "import": imported,
            "persisted_database_bytes": cache.get("database_bytes"),
            "persisted_record_count": cache.get("record_count"),
            "persisted_layer_counts": layer_counts,
            "restart_reread": "passed",
            "full_world_download_started": False,
            "note": None if verification.get("status") == "passed" else "Import and persistence passed, but the provider MD5 sidecar was unavailable; SHA-256 was recorded locally.",
        })
        destination.unlink(missing_ok=True)
    except Exception as exc:
        result.update({"status": "failed", "error": f"{type(exc).__name__}: {str(exc)[:700]}"})
    finally:
        output = APP / "Validation" / "real-pbf-import-live-smoke.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2))

if result["status"] == "failed":
    raise SystemExit(2)
