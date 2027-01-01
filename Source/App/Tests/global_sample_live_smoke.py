"""Bounded live smoke for Context's six-continent global-data sample preflight.

This smoke test measures only the configured small sample regions; it never starts
or approves a full-world acquisition.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import run_global_data_sample_preflight

def main():
    result = run_global_data_sample_preflight()
    if len(result.get("regions") or []) != 6:
        raise RuntimeError("Global sample preflight must remain bounded to exactly six approved continent sample regions.")
    evidence = {
        "status": result.get("status"),
        "confidence": result.get("confidence"),
        "successful_regions": result.get("successful_regions"),
        "sample_feature_count": result.get("sample_feature_count"),
        "viewport_feature_count": sum(int(region.get("features_returned_by_viewport_query") or 0) for region in result.get("regions") or []),
        "regions": result.get("regions"),
        "bulk_download_started": False,
        "full_world_data_requested": False,
        "approved_region_limit": 6,
        "actual_region_count": len(result.get("regions") or []),
    }
    path = Path("Validation/global-sample-live-smoke.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    if result.get("status") != "measured":
        raise SystemExit("Six-continent infrastructure sample was incomplete; inspect region-level evidence.")

if __name__ == "__main__":
    main()
