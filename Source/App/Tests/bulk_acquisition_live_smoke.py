from __future__ import annotations

import json
import time
from pathlib import Path
import sys
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bulk_acquisition


def main() -> None:
    output = Path("Validation/bulk-acquisition-live-smoke.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = bulk_acquisition.list_extracts()
        if not result.get("extracts"):
            raise RuntimeError("Geofabrik returned no regional PBF extracts.")
        probe_id = result["extracts"][0]["id"]
        probe = bulk_acquisition.list_extracts(measure_ids={probe_id})
        measured = next((row for row in probe.get("extracts", []) if row["id"] == probe_id), None)
        result["measurement_probe"] = measured
        if measured and measured.get("size_bytes") is not None:
            result["status"] = "passed"
        else:
            result["status"] = "partial"
            result["error"] = "The selected catalogue metadata probe did not return a measurable PBF size."
        result["scope"] = "Complete regional hierarchy plus one selected HEAD/checksum metadata probe; no PBF data file was downloaded."
        result["full_world_download_started"] = False
    except Exception as exc:
        result = {
            "status": "unavailable",
            "source": bulk_acquisition.INDEX_URL,
            "error": f"{type(exc).__name__}: {str(exc)[:500]}",
            "full_world_download_started": False,
            "scope": "Catalogue request only; no PBF data file was downloaded.",
        }
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "extract_count": len(result.get("extracts") or []),
        "total_download_bytes": result.get("total_download_bytes"),
        "available_disk_bytes": result.get("available_disk_bytes"),
        "error": result.get("error"),
        "unmeasured_extracts": result.get("unmeasured_extracts"),
        "full_world_download_started": False,
    }, indent=2))
    if result["status"] != "passed":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
