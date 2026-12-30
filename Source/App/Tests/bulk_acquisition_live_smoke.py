from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bulk_acquisition


def main() -> None:
    result = bulk_acquisition.list_extracts()
    if not result.get("extracts"):
        raise RuntimeError("Geofabrik returned no top-level PBF extracts.")
    if not result.get("all_sizes_measured"):
        missing = [row["id"] for row in result["extracts"] if row.get("size_bytes") is None]
        raise RuntimeError(f"Geofabrik extract sizes were not measurable: {missing}")
    result["status"] = "passed"
    result["scope"] = "Catalogue and HTTP metadata only; no PBF data file was downloaded."
    result["full_world_download_started"] = False
    output = Path("Validation/bulk-acquisition-live-smoke.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "extract_count": len(result["extracts"]),
        "total_download_bytes": result["total_download_bytes"],
        "available_disk_bytes": result["available_disk_bytes"],
        "full_world_download_started": False,
    }, indent=2))


if __name__ == "__main__":
    main()
