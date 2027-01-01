"""One indivisible offline Empire dataset (1.3 mandate 4.2-4.4), built in resumable stages.

Stage 1 acquires boundary snapshots and derives the timeline and polity index.
The package is never reported complete while any required component is missing.
"""
from __future__ import annotations

import gzip
import json
import threading
import urllib.parse
from pathlib import Path
from typing import Any, Callable

import empire_data

# name -> (label, whether this build can acquire it)
COMPONENTS = {
    "boundaries": ("Territorial boundary snapshots", True),
    "index": ("Timeline, polity names, identifiers and Wikipedia links", True),
    "briefs": ("Polity briefs and summaries", False),
    "capitals": ("Capitals and historical metadata", False),
    "heraldry": ("Heraldry, including period variations", False),
}
_LOCK = threading.Lock()
_RUNNING: dict[str, Any] = {"thread": None, "stop": False, "error": None}


def root(data_dir: Path) -> Path:
    return Path(data_dir) / "empire" / "package"


def _year_file(data_dir: Path, year: int) -> Path:
    return root(data_dir) / "boundaries" / f"{year}.json.gz"


def _write_gzip(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(gzip.compress(json.dumps(payload).encode("utf-8")))
    partial.replace(path)


def read_year(data_dir: Path, year: int) -> list[dict[str, Any]] | None:
    try:
        return json.loads(gzip.decompress(_year_file(data_dir, year).read_bytes()))
    except (OSError, ValueError, EOFError):
        return None


def fetch_year(year: int, requester: Callable[[str], dict[str, Any]]) -> list[dict[str, Any]]:
    features: list[dict[str, Any]] = []
    for _page in range(20):
        params = urllib.parse.urlencode({
            "where": f"Year = {year} AND Type = 'POLITY'",
            "outFields": "Year,Name,AreaSqKM,Color,Type,Wikipedia,Wikidata,SeshatID",
            "returnGeometry": "true", "outSR": "4326", "maxAllowableOffset": "0.05",
            "resultOffset": str(len(features)), "resultRecordCount": "500", "f": "geojson"})
        payload = requester(empire_data.CLIOPATRIA_SERVICE_URL + "/query?" + params)
        page = payload.get("features")
        if not isinstance(page, list):
            raise RuntimeError(str(payload.get("error") or "No feature list returned.")[:200])
        features += page
        more = payload.get("exceededTransferLimit") or (payload.get("properties") or {}).get("exceededTransferLimit")
        if not page or not more:
            if not features:
                raise RuntimeError(f"Snapshot {year} returned no polities.")
            return features
    raise RuntimeError(f"Snapshot {year} exceeded the page limit; refusing a partial snapshot.")


def status(data_dir: Path, years: list[int] | None = None) -> dict[str, Any]:
    years = years or empire_data.cliopatria_available_years()
    done = [year for year in years if _year_file(data_dir, year).is_file()]
    index_path = root(data_dir) / "index.json.gz"
    present = {"boundaries": len(done) == len(years), "index": index_path.is_file()}
    files = [p for p in root(data_dir).rglob("*.gz")] if root(data_dir).is_dir() else []
    running = bool(_RUNNING["thread"] and _RUNNING["thread"].is_alive())
    missing = [name for name in COMPONENTS if not present.get(name)]
    return {
        "name": "Empire – Complete Historical Polity Dataset",
        "complete": not missing,
        "state": "downloading" if running else "complete" if not missing else "incomplete" if done else "not_downloaded",
        "snapshots_done": len(done), "snapshots_total": len(years),
        "coverage": {"first_year": min(years), "last_year": max(years)},
        "local_bytes": sum(p.stat().st_size for p in files),
        "estimated_download_bytes": None,
        "components": [{"id": name, "label": label, "available_in_this_build": can, "present": bool(present.get(name))}
                       for name, (label, can) in COMPONENTS.items()],
        "license": empire_data.CLIOPATRIA_LICENSE, "attribution": empire_data.CLIOPATRIA_ATTRIBUTION,
        "error": _RUNNING["error"],
    }


def acquire(data_dir: Path, years: list[int] | None = None,
            requester: Callable[[str], dict[str, Any]] = empire_data._request_json,
            should_stop: Callable[[], bool] = lambda: False) -> None:
    """Fetch missing snapshots, then rebuild the index. Finished files are kept on failure."""
    years = years or empire_data.cliopatria_available_years()
    for year in years:
        if should_stop():
            return
        if read_year(data_dir, year) is None:
            _write_gzip(_year_file(data_dir, year), fetch_year(year, requester))
    polities: dict[str, dict[str, Any]] = {}
    for year in years:
        features = read_year(data_dir, year)
        if features is None:
            raise RuntimeError(f"Snapshot {year} failed validation.")
        for feature in features:
            p = feature.get("properties") or {}
            key = str(p.get("Wikidata") or p.get("Name") or "").strip()
            if not key:
                continue
            entry = polities.setdefault(key, {"name": p.get("Name"), "wikidata": p.get("Wikidata"),
                                              "wikipedia": p.get("Wikipedia"), "seshat_id": p.get("SeshatID"), "years": []})
            if year not in entry["years"]:
                entry["years"].append(year)
    _write_gzip(root(data_dir) / "index.json.gz", {"years": years, "polities": polities})


def start(data_dir: Path) -> dict[str, Any]:
    with _LOCK:
        if not (_RUNNING["thread"] and _RUNNING["thread"].is_alive()):
            _RUNNING.update(stop=False, error=None)

            def run() -> None:
                try:
                    acquire(data_dir, should_stop=lambda: _RUNNING["stop"])
                except Exception as exc:
                    _RUNNING["error"] = f"{type(exc).__name__}: {str(exc)[:240]}"
            _RUNNING["thread"] = threading.Thread(target=run, daemon=True)
            _RUNNING["thread"].start()
    return status(data_dir)


def pause() -> None:
    _RUNNING["stop"] = True
