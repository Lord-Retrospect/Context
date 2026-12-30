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
            raise RuntimeError("Geofabrik returned no top-level PBF extracts.")
        if not result.get("all_sizes_measured"):
            missing = [row["id"] for row in result["extracts"] if row.get("size_bytes") is None]
            result["status"] = "partial"
            result["unmeasured_extracts"] = missing
            result["error"] = "One or more regional PBF sizes could not be measured."
        else:
            result["status"] = "passed"
        result["scope"] = "Catalogue and HTTP metadata only; no PBF data file was downloaded."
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
