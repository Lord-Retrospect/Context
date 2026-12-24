from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "Source" / "App"
sys.path.insert(0, str(APP_DIR))

import server  # noqa: E402


# This is one actual 18° × 12° Context infrastructure tile, aligned to the
# app's -180/-90 grid and containing Kampala. It is not a world sync.
TILE_BBOX = (18.0, -6.0, 36.0, 6.0)

# If a layer requires subdivision, sample only the 9° × 6° child containing
# Kampala. Do not recursively fetch the entire parent tile in this diagnostic.
KAMPALA_CHILD_BBOX = (27.0, 0.0, 36.0, 6.0)

# These are the five layers that appeared in the previously reported Overpass
# 429/504 warnings. The first pass is intentionally limited to this set.
LAYERS = [
    "oil-facilities",
    "renewables",
    "fuel-stations",
    "power-lines",
    "power-plants",
]

OUTPUT_DIR = ROOT / "Artifacts"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def provider_error_summary(items: Any) -> list[dict[str, Any]]:
    result = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        result.append({
            "provider": item.get("provider"),
            "status": item.get("status"),
            "source_bytes_received": item.get("source_bytes_received"),
            "source_bytes_declared": item.get("source_bytes_declared"),
            "elapsed_ms": item.get("elapsed_ms"),
            "retry_after_seconds": item.get("retry_after_seconds"),
            "error": str(item.get("error") or "")[:500],
            "excerpt": str(item.get("excerpt") or "")[:240],
        })
    return result


def measure(layer: str, bbox: tuple[float, float, float, float], sample: str,
            parent_status: str | None = None) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        raw = server.load_infrastructure(layer, bbox)
        wall_ms = round((time.perf_counter() - started) * 1000)
        return {
            "layer": layer,
            "sample": sample,
            "parent_status": parent_status,
            "bbox": list(bbox),
            "status": raw.get("status"),
            "provider": raw.get("provider"),
            "provider_host": raw.get("provider_host"),
            "http_status": raw.get("http_status"),
            "content_type": raw.get("content_type"),
            "source_bytes": raw.get("source_bytes"),
            "source_bytes_received": raw.get("source_bytes_received"),
            "source_bytes_declared": raw.get("source_bytes_declared"),
            "source_bytes_exact": raw.get("source_bytes_exact"),
            "processed_geojson_bytes": raw.get("geojson_bytes"),
            "feature_count": raw.get("feature_count", raw.get("count")),
            "response_ms": raw.get("response_ms"),
            "wall_elapsed_ms": wall_ms,
            "attempts": raw.get("attempts"),
            "retry_count": raw.get("retry_count"),
            "empty_result": raw.get("empty_result"),
            "split_required": bool(raw.get("split_required")),
            "split_reason": raw.get("split_reason"),
            "children_count": len(raw.get("children") or []),
            "retry_after_seconds": raw.get("retry_after_seconds"),
            "error": str(raw.get("error") or "")[:600],
            "provider_errors": provider_error_summary(raw.get("provider_errors")),
            "retrieved_at": raw.get("retrieved_at"),
        }
    except Exception as exc:
        return {
            "layer": layer,
            "sample": sample,
            "parent_status": parent_status,
            "bbox": list(bbox),
            "status": "benchmark_error",
            "wall_elapsed_ms": round((time.perf_counter() - started) * 1000),
            "error": f"{type(exc).__name__}: {exc}"[:600],
        }


def fmt_bytes(value: Any) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{value:,.0f}"


def main() -> int:
    # Direct calls bypass the app's tile cache. This process is isolated and
    # does not access the user's browser, IndexedDB, SQLite or raster cache.
    server.OVERPASS_PROVIDER_STATE.clear()
    server.OVERPASS_TASK_LOCKS.clear()

    results: list[dict[str, Any]] = []
    for index, layer in enumerate(LAYERS):
        parent = measure(layer, TILE_BBOX, "18x12 parent tile")
        results.append(parent)
        print(json.dumps(parent, ensure_ascii=False), flush=True)

        if parent.get("status") == "split_required":
            time.sleep(2)
            child = measure(layer, KAMPALA_CHILD_BBOX, "Kampala child sample",
                            parent_status=parent.get("status"))
            results.append(child)
            print(json.dumps(child, ensure_ascii=False), flush=True)

        if index < len(LAYERS) - 1:
            time.sleep(2)

    report = {
        "title": "Context 0.5.1 limited infrastructure layer diagnostic",
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "layers": LAYERS,
            "parent_tile_bbox_wsen": list(TILE_BBOX),
            "parent_tile_dimensions_degrees": {"longitude": 18, "latitude": 12},
            "child_sample_bbox_wsen": list(KAMPALA_CHILD_BBOX),
            "child_sample_dimensions_degrees": {"longitude": 9, "latitude": 6},
            "child_sample_note": "Only the child quadrant containing Kampala is sampled when the parent response requires subdivision.",
            "cache": "Cold direct server-function calls; app cache bypassed. No browser or user cache accessed.",
            "provider_policy": "Sequential requests with a 2-second pause between requests; server's provider cooldown, Retry-After and bounded fallback behaviour retained.",
            "limitations": [
                "One geographic tile only; results are not a global ranking.",
                "Only the five layers previously seen in Overpass warnings are included.",
                "For split-required parent tiles, only the Kampala child quadrant is sampled; the other children are not fetched.",
                "Processed GeoJSON bytes are not physical IndexedDB or disk allocation.",
                "No full-world or full-tile recursive sync is performed.",
            ],
        },
        "results": results,
    }

    json_path = OUTPUT_DIR / "sync_layer_benchmark.json"
    md_path = OUTPUT_DIR / "sync_layer_benchmark.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    table = [
        "# Context 0.5.1 — limited infrastructure layer diagnostic",
        "",
        f"Measured: {report['measured_at']}",
        "",
        "Scope: one 18° × 12° Context tile containing Kampala; five layers previously associated with Overpass warnings. Split-required parent responses are followed only by the Kampala 9° × 6° child sample.",
        "",
        "This is a cold direct server-function diagnostic. It bypasses the app cache and does not access or clear the user's browser, IndexedDB, SQLite or raster cache. It is not a full sync or a global layer ranking.",
        "",
        "| Layer | Sample | Status | Provider | Upstream received bytes | Declared bytes | Processed GeoJSON bytes | Features | Provider ms | Wall ms | Attempts |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in results:
        table.append(
            f"| {row.get('layer','—')} | {row.get('sample','—')} | {row.get('status','—')} | "
            f"{row.get('provider') or '—'} | {fmt_bytes(row.get('source_bytes_received', row.get('source_bytes')))} | "
            f"{fmt_bytes(row.get('source_bytes_declared'))} | {fmt_bytes(row.get('processed_geojson_bytes'))} | "
            f"{fmt_bytes(row.get('feature_count'))} | {fmt_bytes(row.get('response_ms'))} | "
            f"{fmt_bytes(row.get('wall_elapsed_ms'))} | {fmt_bytes(row.get('attempts'))} |"
        )
    table.extend(["", "## Provider errors and caveats", ""])
    for row in results:
        if row.get("provider_errors") or row.get("error") or row.get("split_reason"):
            table.append(f"### {row.get('layer')} — {row.get('sample')}")
            if row.get("error"):
                table.append(f"- Error: {row['error']}")
            if row.get("split_reason"):
                table.append(f"- Split reason: {row['split_reason']}")
            for error in row.get("provider_errors") or []:
                table.append(f"- {error.get('provider')}: HTTP {error.get('status') or '—'}; "
                             f"received {fmt_bytes(error.get('source_bytes_received'))} bytes; "
                             f"declared {fmt_bytes(error.get('source_bytes_declared'))}; "
                             f"{error.get('error') or 'provider error'}")
            table.append("")
    table.extend([
        "## Interpretation limits",
        "",
        "- Compare upstream received bytes and processed GeoJSON bytes separately.",
        "- A valid empty result is not a provider failure.",
        "- A split-required parent response is not a completed tile; only the recorded child sample was fetched.",
        "- Do not use these five-layer, one-tile results to infer whole-world storage or sync duration.",
        "- Physical browser storage allocation is not measured.",
        "",
    ])
    md_path.write_text("\n".join(table), encoding="utf-8")
    print(f"JSON report: {json_path}", flush=True)
    print(f"Markdown report: {md_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
