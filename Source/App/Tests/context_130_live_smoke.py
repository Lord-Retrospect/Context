"""Live checks for 1.3 work. Bounded: one timeline, two boundary snapshots, HEAD size requests."""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ["CONTEXT_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import empire_data
import empire_package
import global_master
import server

report, failed = {}, []


def check(name, run):
    started = time.time()
    try:
        report[name] = {"ok": True, "detail": run()}
    except Exception as exc:
        report[name] = {"ok": False, "detail": f"{type(exc).__name__}: {str(exc)[:300]}"}
        failed.append(name)
    report[name]["seconds"] = round(time.time() - started, 1)
    print(name, json.dumps(report[name]), flush=True)


def timeline():
    result = empire_data.load_cliopatria_timeline(Path(tempfile.mkdtemp()))
    assert result["status"] == "live", result.get("reason", result["status"])
    return {"segments": len(result["segments"])}


def snapshot(year):
    def run():
        data = Path(tempfile.mkdtemp())
        features = empire_package.fetch_year(year, empire_data._request_json)
        empire_package._write_gzip(empire_package._year_file(data, year), features)
        return {"features": len(features), "stored_bytes": empire_package._year_file(data, year).stat().st_size}
    return run


check("cliopatria_timeline", timeline)
check("package_snapshot_1000", snapshot(1000))
check("package_snapshot_2024", snapshot(2024))


def six_continent_infrastructure():
    result = global_master.run_global_data_sample_preflight()
    if result.get("status") != "measured":
        raise RuntimeError("Six-continent infrastructure preflight was incomplete: " + json.dumps(result.get("regions", []))[:900])
    return result


check("global_infrastructure_six_continent_preflight", six_continent_infrastructure)
for key in ("ourairports", "owid-co2", "conflicts", "commodities", "orbital"):
    # "unavailable" is a valid answer; only an exception is a failure of this check.
    check("size_" + key, lambda: {k: v for k, v in server.estimate_dataset_size(key).items() if k != "sources"})

out = Path(__file__).resolve().parents[1] / "Validation"
out.mkdir(exist_ok=True)
(out / "context-130-live-smoke.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
sys.exit(1 if failed else 0)
