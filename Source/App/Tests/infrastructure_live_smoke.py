from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
os.environ.setdefault("CONTEXT_DATA_DIR", str(Path(tempfile.gettempdir()) / "context-11-live-smoke"))
sys.path.insert(0, str(APP_DIR))
import server  # noqa: E402

URL = "https://overpass-api.de/api/interpreter"
BBOXES = {
    "airports": 'nwr["aeroway"~"^(aerodrome|airfield|heliport|airstrip)$"](-0.2,32.3,0.2,32.7);',
    "ports": 'nwr["industrial"="port"](-4.2,39.5,-3.8,39.9);',
    "border_crossings": 'nwr["barrier"="border_control"](-0.5,34.0,0.5,34.7);nwr["border_control"="yes"](-0.5,34.0,0.5,34.7);',
    "gas_pipelines": 'way["man_made"="pipeline"]["substance"~"^(gas|natural_gas)$"](50.8,6.8,51.4,7.4);',
    "energy_storage": 'nwr["man_made"="storage_tank"]["content"~"."](50.8,6.8,51.4,7.4);',
    "submarine_cables": 'way["communication"="line"]["submarine"="yes"](-5.0,38.0,-3.5,41.0);',
    "cable_landings": 'nwr["telecom"="cable_landing_station"](-5.0,38.0,-3.5,41.0);',
    "internet_exchanges": 'nwr["telecom"="internet_exchange"](-1.5,36.6,-1.1,37.0);',
    "data_centres": 'nwr["telecom"="data_center"](50.8,6.8,51.4,7.4);',
}


def run_overpass() -> dict:
    query = "[out:json][timeout:35];(" + "".join(BBOXES.values()) + ");out body geom;"
    body = urllib.parse.urlencode({"data": query}).encode()
    request = urllib.request.Request(
        URL,
        data=body,
        headers={
            "User-Agent": "Context-OSINT/1.1 source validation",
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    started = time.monotonic()
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.loads(response.read().decode("utf-8-sig"))
        elements = payload.get("elements", [])
        counts = {key: 0 for key in BBOXES}
        for item in elements:
            tags = item.get("tags") or {}
            kind = item.get("type")
            if tags.get("aeroway") in {"aerodrome", "airfield", "heliport", "airstrip"}:
                counts["airports"] += 1
            if tags.get("industrial") == "port" or tags.get("landuse") == "port" or tags.get("harbour"):
                counts["ports"] += 1
            if tags.get("barrier") == "border_control" or tags.get("border_control") == "yes":
                counts["border_crossings"] += 1
            if tags.get("man_made") == "pipeline" and (tags.get("substance") in {"gas", "natural_gas"} or tags.get("content") in {"gas", "natural gas"}):
                counts["gas_pipelines"] += 1
            if tags.get("man_made") == "storage_tank" and (tags.get("content") or tags.get("substance")):
                counts["energy_storage"] += 1
            if kind == "way" and (tags.get("communication") == "line" and (tags.get("submarine") == "yes" or tags.get("location") in {"underwater", "undersea"}) or tags.get("seamark:type") == "cable_submarine"):
                counts["submarine_cables"] += 1
            if tags.get("telecom") == "cable_landing_station":
                counts["cable_landings"] += 1
            if tags.get("telecom") == "internet_exchange":
                counts["internet_exchanges"] += 1
            if tags.get("telecom") == "data_center":
                counts["data_centres"] += 1
        return {
            "provider": URL,
            "http_status": response.status,
            "elapsed_seconds": round(time.monotonic() - started, 2),
            "returned_elements": len(elements),
            "layer_counts": counts,
            "empty_layers": [key for key, value in counts.items() if not value],
        }


def run_ourairports() -> dict:
    result = server.load_ourairports_airports((-0.5, 51.2, 0.5, 51.8))
    names = [str((feature.get("properties") or {}).get("name") or "") for feature in result.get("features", [])]
    if not any("Heathrow" in name for name in names):
        raise RuntimeError("OurAirports public-domain CSV did not return the expected Heathrow-area airport record.")
    return {
        "provider": server.OURAIRPORTS_URL,
        "status": result.get("status"),
        "count": result.get("count"),
        "stale": result.get("stale"),
        "sample": names[:8],
        "licence": result.get("licence"),
    }


def main() -> None:
    report = {"status": "passed", "providers": {}}
    try:
        report["providers"]["openstreetmap_overpass"] = run_overpass()
    except Exception as exc:
        report["providers"]["openstreetmap_overpass"] = {"status": "unavailable", "error": str(exc)}
        report["status"] = "partial"
    try:
        report["providers"]["ourairports"] = run_ourairports()
    except Exception as exc:
        report["providers"]["ourairports"] = {"status": "unavailable", "error": str(exc)}
        report["status"] = "partial"
    print(json.dumps(report, indent=2))
    if report["status"] != "passed":
        raise RuntimeError("One or more live infrastructure providers were unavailable; see the recorded provider results.")


if __name__ == "__main__":
    main()
