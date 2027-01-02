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
    "data_centres": 'nwr["telecom"="data_center"](50.8,6.8,51.4,7.4);',
}


def run_overpass() -> dict:
    # Exercise Context's actual provider failover path, not a hard-coded
    # single Overpass host. Keep the query local to the Entebbe area.
    query = '[out:json][timeout:25];nwr["aeroway"="aerodrome"](-0.1,32.3,0.2,32.6);out body geom;'
    body = urllib.parse.urlencode({"data": query}).encode()
    bbox = (32.3, -0.1, 32.6, 0.2)
    started = time.monotonic()
    raw, metadata, provider_errors = server.fetch_overpass(body, bbox)
    if raw is None:
        raise RuntimeError(f"Context Overpass provider returned no usable payload: {provider_errors}")
    payload = json.loads(raw.decode("utf-8-sig"))
    elements = payload.get("elements") or []
    if not elements:
        raise RuntimeError("Context Overpass provider returned no aerodrome features for the bounded Entebbe-area query.")
    names = sorted({
        str((element.get("tags") or {}).get("name"))
        for element in elements
        if (element.get("tags") or {}).get("name")
    })
    return {
        "provider": metadata.get("provider"),
        "provider_host": metadata.get("provider_host"),
        "http_status": metadata.get("http_status"),
        "attempts": metadata.get("attempts"),
        "provider_errors": provider_errors,
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "returned_elements": len(elements),
        "named_features": names[:12],
        "bbox": bbox,
        "query_scope": "Entebbe-area aerodromes only",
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


def run_regional_coverage_samples() -> dict:
    """Exercise Context's real layer loaders outside Africa in Florida and Russia."""
    samples = [
        ("Florida / Miami airports", "ports-airports", (-80.45, 25.65, -80.05, 26.0), True),
        ("Florida / PortMiami seaports", "ports-seaports", (-80.35, 25.72, -80.08, 25.86), True),
        ("Russia / Moscow airports", "ports-airports", (37.30, 55.85, 37.55, 56.05), True),
        ("Russia / St Petersburg airports", "ports-airports", (29.5, 59.6, 30.6, 60.2), True),
        ("Russia / St Petersburg seaports", "ports-seaports", (29.7, 59.7, 30.7, 60.1), True),
        ("Russia / Moscow energy pipelines", "energy-pipelines", (37.1, 55.5, 37.9, 56.1), True),
        ("Texas / Houston oil and gas pipelines", "energy-pipelines", (-95.6, 29.6, -95.2, 29.9), True),
        ("Florida / Turkey Point nuclear plant", "energy-nuclear", (-80.5, 25.3, -80.1, 25.6), True),
        ("Russia / Leningrad nuclear plant", "energy-nuclear", (28.9, 59.7, 29.3, 60.1), True),
    ]
    expected_name_tokens = {
        "Florida / Miami airports": ["miami international"],
        "Florida / PortMiami seaports": ["portmiami", "port of miami"],
        "Russia / Moscow airports": ["sheremetyevo", "шереметьево", "uuee", "svo"],
        "Russia / St Petersburg airports": ["pulkovo", "пулково", "ulli", "led"],
        "Russia / St Petersburg seaports": ["санкт-петербург", "saint petersburg", "st petersburg"],
        "Florida / Turkey Point nuclear plant": ["turkey point"],
        "Russia / Leningrad nuclear plant": ["leningrad", "ленинград"],
    }
    results = []
    missing_required = []
    for label, layer, bbox, required in samples:
        started = time.monotonic()
        try:
            result = server.load_infrastructure(layer, bbox)
            features = ((result.get("geojson") or {}).get("features") or [])
            names = sorted({
                str((feature.get("properties") or {}).get(field) or "").strip()
                for feature in features
                for field in ("name", "name:en", "name:ru", "operator", "icao", "icao_code", "gps_code", "iata_code", "ref")
                if (feature.get("properties") or {}).get(field)
            })
            expected = expected_name_tokens.get(label, [])
            matched_names = [name for name in names if any(token.casefold() in name.casefold() for token in expected)]
            detail_fields = ("name", "name:en", "name:ru", "official_name:en", "operator", "operator:en", "owner", "owner:en", "wikidata", "wikipedia", "power", "plant:source", "generator:source", "ref", "description:en", "site", "brand")
            sample_details = [{key: props.get(key) for key in detail_fields if props.get(key)} for props in [(feature.get("properties") or {}) for feature in features[:6]]]
            line_features = [feature for feature in features
                             if (feature.get("geometry") or {}).get("type") in {"LineString", "MultiLineString"}]
            status_counts = {}
            for feature in features:
                status = str((feature.get("properties") or {}).get("asset_status") or "unknown")
                status_counts[status] = status_counts.get(status, 0) + 1
            row = {
                "area": label, "layer": layer, "status": result.get("status"),
                "count": len(features), "line_geometry_count": len(line_features) if layer == "energy-pipelines" else None,
                "pipeline_status_counts": status_counts if layer == "energy-pipelines" else None,
                "sample_names": names[:12], "sample_details": sample_details,
                "expected_name_tokens": expected, "matched_expected_names": matched_names,
                "expected_name_match": bool(matched_names) if expected else None,
                "provider": result.get("provider"),
                "provider_host": result.get("provider_host"),
                "source": result.get("source"),
                "elapsed_seconds": round(time.monotonic() - started, 2),
                "bbox_wsen": bbox,
                "required_sample": required,
            }
            if required and not features:
                missing_required.append(label)
            if layer == "energy-pipelines" and features and not line_features:
                missing_required.append(label + " (no line geometry returned)")
            if required and expected and not matched_names:
                missing_required.append(label + " (expected named asset not found)")
            if result.get("status") in {"unavailable", "split_required"}:
                row["error"] = result.get("error") or result.get("split_reason") or result.get("status")
                if required:
                    missing_required.append(label)
        except Exception as exc:
            row = {
                "area": label, "layer": layer, "status": "error",
                "error": f"{type(exc).__name__}: {str(exc)[:240]}",
                "elapsed_seconds": round(time.monotonic() - started, 2),
                "bbox_wsen": bbox, "required_sample": required,
            }
            if required:
                missing_required.append(label)
        results.append(row)
    return {
        "status": "passed" if not missing_required else "partial",
        "samples": results,
        "required_samples_missing_or_unavailable": sorted(set(missing_required)),
        "scope": "Bounded Florida, Russia and Houston layer-loader samples; six-continent category counts are measured separately by the global sample preflight, and neither smoke is a complete global coverage proof.",
    }


def main() -> None:
    report = {"status": "passed", "providers": {}}
    try:
        regional = run_regional_coverage_samples()
        report["regional_coverage"] = regional
        if regional["status"] != "passed":
            report["status"] = "partial"
    except Exception as exc:
        report["regional_coverage"] = {"status": "unavailable", "error": f"{type(exc).__name__}: {str(exc)[:240]}"}
        report["status"] = "partial"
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
    evidence = Path("Validation/infrastructure-live-smoke.json")
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["status"] != "passed":
        raise RuntimeError("One or more live infrastructure providers were unavailable; see the recorded provider results.")


if __name__ == "__main__":
    main()
