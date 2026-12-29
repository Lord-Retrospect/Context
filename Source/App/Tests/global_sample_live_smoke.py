"""Bounded live smoke for Context's four-region global-data sample preflight."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import run_global_data_sample_preflight

def main():
    result = run_global_data_sample_preflight()
    print(json.dumps({
        "status": result.get("status"),
        "confidence": result.get("confidence"),
        "successful_regions": result.get("successful_regions"),
        "sample_feature_count": result.get("sample_feature_count"),
        "regions": result.get("regions"),
        "bulk_download_started": False,
        "full_world_data_requested": False,
    }, indent=2))
    if result.get("status") == "unavailable":
        raise SystemExit("No bounded regional sample could be measured.")

if __name__ == "__main__":
    main()
