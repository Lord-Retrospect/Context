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


def eonet_event_positions():
    result = server.load_natural_events()
    items = result.get("items") or []
    methods, cells, exact_positions = {}, {}, {}
    positioned = 0
    unpositioned = 0
    for item in items:
        geometry = item.get("geometry") or {}
        geometry_type = str(geometry.get("type") or "")
        coordinates = geometry.get("coordinates")
        if "lat" not in item or "lon" not in item:
            unpositioned += 1
            continue
        lat, lon = float(item["lat"]), float(item["lon"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise AssertionError("NASA EONET returned an out-of-range map position.")
        positioned += 1
        method = str(item.get("position_method") or "unspecified")
        methods[method] = methods.get(method, 0) + 1
        cell = (int(lat // 2), int(lon // 2))
        cells.setdefault(cell, []).append(str(item.get("title") or item.get("id") or "Untitled event"))
        exact_key = (round(lat, 5), round(lon, 5))
        exact_positions.setdefault(exact_key, []).append(str(item.get("title") or item.get("id") or "Untitled event"))
        def inside_polygon(polygon):
            rings = [server._event_ring_points(ring) for ring in polygon or []]
            rings = [ring for ring in rings if ring]
            if not rings:
                return False
            centre = sum(x for x, _ in rings[0]) / len(rings[0])
            adjusted = min((lon + 360 * shift for shift in (-1, 0, 1)), key=lambda value: abs(value - centre))
            return server._event_polygon_contains((adjusted, lat), rings)
        if geometry_type.lower() == "point":
            if not isinstance(coordinates, (list, tuple)) or len(coordinates) < 2 or (lon, lat) != (float(coordinates[0]), float(coordinates[1])):
                raise AssertionError("A Point event marker differs from its source coordinates.")
        elif geometry_type.lower() == "multipoint":
            first = next((point for point in coordinates or [] if isinstance(point, (list, tuple)) and len(point) >= 2), None)
            if first is None or (lon, lat) != (float(first[0]), float(first[1])):
                raise AssertionError("A MultiPoint event marker differs from its first source observation.")
        elif geometry_type.lower() == "polygon" and not inside_polygon(coordinates):
            raise AssertionError("A polygon event marker fell outside its source geometry.")
        elif geometry_type.lower() == "multipolygon" and not any(inside_polygon(polygon) for polygon in coordinates or []):
            raise AssertionError("A MultiPolygon event marker fell outside all source components.")
        elif geometry_type.lower() in {"linestring", "multilinestring"} and not item.get("position_method"):
            raise AssertionError("A line event marker has no documented representative-position method.")
    top_cells = sorted(cells.items(), key=lambda row: len(row[1]), reverse=True)[:10]
    return {
        "event_count": len(items), "positioned_event_count": positioned, "unpositioned_geometry_only_count": unpositioned,
        "position_methods": methods,
        "repeated_exact_positions": [
            {"latitude": point[0], "longitude": point[1], "count": len(titles), "sample_titles": titles[:8]}
            for point, titles in sorted(exact_positions.items(), key=lambda row: len(row[1]), reverse=True)[:10] if len(titles) > 1
        ],
        "densest_two_degree_cells": [
            {"latitude_band": [lat * 2, lat * 2 + 2], "longitude_band": [lon * 2, lon * 2 + 2],
             "count": len(titles), "sample_titles": titles[:5]}
            for (lat, lon), titles in top_cells
        ],
        "position_policy": "Point and MultiPoint markers are checked against source coordinates; polygon and multipolygon markers must be inside the source geometry; line markers must declare their representative method; original geometry is preserved. Concentrated and repeated coordinates are reported for review.",
    }


def snapshot(year):
    def run():
        data = Path(tempfile.mkdtemp())
        features = empire_package.fetch_year(year, empire_data._request_json)
        empire_package._write_gzip(empire_package._year_file(data, year), features)
        return {"features": len(features), "stored_bytes": empire_package._year_file(data, year).stat().st_size}
    return run


check("eonet_event_positions", eonet_event_positions)
check("cliopatria_timeline", timeline)
check("package_snapshot_1000", snapshot(1000))
check("package_snapshot_2024", snapshot(2024))


def energy_counters():
    data = server.load_operational_energy_counters()
    if len(data["items"]) != 4:
        raise AssertionError(f"Energy counters incomplete: {data['errors']}")
    return {key: [item["value"], item["unit"], item["year"]] for key, item in data["items"].items()}


check("operational_energy_counters", energy_counters)

for key in ("ourairports", "owid-co2", "conflicts", "commodities", "orbital"):
    # "unavailable" is a valid answer; only an exception is a failure of this check.
    check("size_" + key, lambda: {k: v for k, v in server.estimate_dataset_size(key).items() if k != "sources"})

out = Path(__file__).resolve().parents[1] / "Validation"
out.mkdir(exist_ok=True)
(out / "context-130-live-smoke.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
sys.exit(1 if failed else 0)
