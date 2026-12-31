"""Live evidence only: real providers, real sizes, no regional download."""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["CONTEXT_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import empire_data
import global_master
import server

failures = []


def check(name, action):
    try:
        print(name, json.dumps(action(), ensure_ascii=False), flush=True)
    except Exception as exc:
        failures.append(name)
        print(name, "FAILED", type(exc).__name__, str(exc)[:300], flush=True)


def plan():
    result = global_master.build_plan(Path(os.environ["CONTEXT_DATA_DIR"]))
    return {"packets": result["packet_count"], "bytes": result["download_bytes"], "largest": result["largest_packet_bytes"],
            "unavailable": [x["id"] for x in result["unavailable"]], "ids": [x["id"] for x in result["extracts"]]}


check("PLAN", plan)
for dataset_id, _name, _layer, _source, loader in server.global_supplements():
    check(dataset_id, lambda: {"records": len(loader())})
def launch_sites():
    wanted = ("kennedy", "canaveral", "baikonur", "vostochny", "plesetsk")
    result = server.spaceport_data.load_wikidata_spaceport_features((-180, -90, 180, 90), data_dir=server.DATA_DIR)
    return [f["properties"]["name"] for f in result["geojson"]["features"]
            if any(w in f["properties"]["name"].lower() for w in wanted)]


check("LAUNCH_SITES", launch_sites)
for year in (-666, -91, 1066, 1500, 1800, 1914, 1980, 1991):
    check(f"CLIOPATRIA {year}", lambda: {k: v for k, v in empire_data.load_cliopatria_polities(year, (-180, -60, 180, 75)).items() if k in ("count", "snapshot_year")})
sys.exit(1 if failures else 0)
