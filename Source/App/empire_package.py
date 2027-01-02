"""Resumable, indivisible offline Empire dataset.

The package keeps boundaries, polity index, Wikipedia briefs, date-qualified
capital records and licence-verified Commons heraldry together. Missing or
unlicensed source material is recorded explicitly; it is never represented as
an acquired image or an inferred historical fact.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import mimetypes
import re
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

import empire_data

COMPONENTS = {
    "boundaries": ("Historical territorial boundary snapshots", True),
    "index": ("Timeline, polity names, identifiers and source links", True),
    "briefs": ("Offline polity briefs and summaries", True),
    "capitals": ("Capital records and date-qualified historical metadata", True),
    "heraldry": ("Licence-verified heraldry and recorded period variations", True),
}
_LOCK = threading.RLock()
_PROGRESS: dict[str, Any] = {
    "thread": None, "stop": False, "error": None, "state": "not_downloaded",
    "stage": "Not started", "current": None, "completed_units": 0,
    "total_units": None, "started_at": None, "downloaded_bytes": 0,
}
MAX_HERALDRY_BYTES = 8 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}


def root(data_dir: Path) -> Path:
    return Path(data_dir) / "empire" / "package"


def _year_file(data_dir: Path, year: int) -> Path:
    return root(data_dir) / "boundaries" / f"{year}.json.gz"


def _read_gzip(path: Path) -> Any:
    try:
        return json.loads(gzip.decompress(path.read_bytes()))
    except (OSError, ValueError, EOFError, TypeError):
        return None


def _write_gzip(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(gzip.compress(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")))
    partial.replace(path)


def read_year(data_dir: Path, year: int) -> list[dict[str, Any]] | None:
    value = _read_gzip(_year_file(data_dir, year))
    return value if isinstance(value, list) else None


def _progress(**values: Any) -> None:
    with _LOCK:
        _PROGRESS.update(values)


def _record_bytes(count: int) -> None:
    if count > 0:
        with _LOCK:
            _PROGRESS["downloaded_bytes"] = int(_PROGRESS.get("downloaded_bytes") or 0) + int(count)


def _measured_request(url: str) -> dict[str, Any]:
    return empire_data._request_json(url, on_bytes=_record_bytes)


def _valid_qid(value: Any) -> str | None:
    text = str(value or "").strip()
    return text if re.fullmatch(r"Q[1-9][0-9]*", text) else None


def _qid_from_statement(statement: dict[str, Any]) -> str | None:
    value = ((statement.get("mainsnak") or {}).get("datavalue") or {}).get("value")
    if isinstance(value, dict):
        return _valid_qid(value.get("id"))
    return None


def _time_year(value: Any) -> int | None:
    try:
        return empire_data._year_from_time(value)
    except Exception:
        return None


def _statement_period(statement: dict[str, Any]) -> dict[str, Any]:
    qualifiers = statement.get("qualifiers") or {}
    starts = [_time_year(item.get("datavalue", {}).get("value")) for item in qualifiers.get("P580") or []]
    ends = [_time_year(item.get("datavalue", {}).get("value")) for item in qualifiers.get("P582") or []]
    starts = [value for value in starts if value is not None]
    ends = [value for value in ends if value is not None]
    return {
        "valid_from": min(starts) if starts else None,
        "valid_to": max(ends) if ends else None,
        "date_qualified": bool(starts or ends),
    }


def _wikipedia_title(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.startswith("https://") or text.startswith("http://"):
        try:
            path = urllib.parse.urlsplit(text).path
            marker = "/wiki/"
            if marker in path:
                title = urllib.parse.unquote(path.split(marker, 1)[1]).replace("_", " ").strip()
                return title or None
        except ValueError:
            return None
    return text.replace("_", " ").strip() or None


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    partial.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    partial.replace(path)


def _download_commons_asset(url: str, destination: Path) -> dict[str, Any]:
    parsed = urllib.parse.urlsplit(str(url or ""))
    if parsed.scheme != "https" or parsed.hostname not in {"upload.wikimedia.org", "commons.wikimedia.org"}:
        raise ValueError("Heraldry asset URL is outside the verified Wikimedia Commons hosts.")
    request = urllib.request.Request(url, headers={"User-Agent": empire_data.USER_AGENT, "Accept": "image/png,image/jpeg,image/webp"})
    with empire_data.netutil.urlopen(request, timeout=35) as response:
        content_type = str(response.headers.get("Content-Type") or "").split(";", 1)[0].lower()
        extension = ALLOWED_IMAGE_TYPES.get(content_type)
        if not extension:
            raise ValueError("Commons thumbnail format is not an approved offline raster image: " + content_type)
        payload = response.read(MAX_HERALDRY_BYTES + 1)
    if not payload or len(payload) > MAX_HERALDRY_BYTES:
        raise ValueError("Commons thumbnail was empty or exceeded the 8 MiB asset limit.")
    digest = hashlib.sha256(payload).hexdigest()
    target = destination.with_suffix(extension)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    partial.write_bytes(payload)
    partial.replace(target)
    _record_bytes(len(payload))
    return {"path": str(target.relative_to(destination.parents[1])).replace("\\", "/"),
            "sha256": digest, "bytes": len(payload), "mime_type": content_type}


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


def _build_index(data_dir: Path, years: list[int]) -> dict[str, Any]:
    polities: dict[str, dict[str, Any]] = {}
    for year in years:
        features = read_year(data_dir, year)
        if features is None:
            raise RuntimeError(f"Snapshot {year} failed validation.")
        for feature in features:
            p = feature.get("properties") or {}
            qid = _valid_qid(p.get("Wikidata"))
            name = str(p.get("Name") or "").strip()
            key = qid or name
            if not key:
                continue
            entry = polities.setdefault(key, {
                "name": name or key, "wikidata": qid, "wikipedia": p.get("Wikipedia"),
                "seshat_id": p.get("SeshatID"), "years": [], "osm_ids": [],
            })
            if year not in entry["years"]:
                entry["years"].append(year)
            osm_id = feature.get("id") or p.get("OBJECTID")
            if osm_id is not None and str(osm_id) not in entry["osm_ids"]:
                entry["osm_ids"].append(str(osm_id))
    for entry in polities.values():
        entry["years"].sort()
        entry["osm_ids"].sort()
    index = {"years": years, "polity_count": len(polities), "polities": polities,
             "sources": ["Cliopatria historical polity service", "Wikidata (CC0)"]}
    _write_gzip(root(data_dir) / "index.json.gz", index)
    return index


def _read_manifest(path: Path) -> dict[str, Any]:
    value = _read_gzip(path)
    return value if isinstance(value, dict) else {}


def _acquire_claims(data_dir: Path, polities: dict[str, Any], claims_fetcher: Callable[[list[str]], dict[str, Any]],
                    should_stop: Callable[[], bool], total_units: int) -> dict[str, Any]:
    path = root(data_dir) / "wikidata-claims.json.gz"
    claims = _read_manifest(path)
    qid_to_key = {_valid_qid(item.get("wikidata")): key for key, item in polities.items() if _valid_qid(item.get("wikidata"))}
    missing = [qid for qid in qid_to_key if qid not in claims]
    for offset in range(0, len(missing), 20):
        if should_stop():
            break
        batch = missing[offset:offset + 20]
        try:
            response = claims_fetcher(batch)
            for qid in batch:
                entity = response.get(qid) if isinstance(response, dict) else None
                if isinstance(entity, dict):
                    claims[qid] = {"labels": entity.get("labels") or {}, "claims": entity.get("claims") or {},
                                   "descriptions": entity.get("descriptions") or {}, "aliases": entity.get("aliases") or {},
                                   "sitelinks": entity.get("sitelinks") or {}, "status": "available"}
                else:
                    claims[qid] = {"status": "unavailable", "reason": "Wikidata returned no entity for this identifier."}
        except Exception as exc:
            for qid in batch:
                claims[qid] = {"status": "failed", "reason": f"{type(exc).__name__}: {str(exc)[:180]}"}
        _write_gzip(path, claims)
    for key, item in polities.items():
        qid = _valid_qid(item.get("wikidata"))
        if qid and qid not in claims:
            claims[qid] = {"status": "failed" if not should_stop() else "pending", "reason": "Wikidata claims have not yet been acquired."}
        _progress(stage="Wikidata entity claims", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
    _write_gzip(path, claims)
    return claims


def _acquire_briefs(data_dir: Path, polities: dict[str, Any], claims: dict[str, Any],
                    summary_fetcher: Callable[[str], dict[str, Any]], should_stop: Callable[[], bool]) -> dict[str, Any]:
    path = root(data_dir) / "briefs.json.gz"
    briefs = _read_manifest(path)
    for key, item in polities.items():
        if should_stop():
            break
        old = briefs.get(key)
        if old and old.get("status") in {"available", "unavailable"}:
            _progress(stage="Polity briefs", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
            continue
        qid = _valid_qid(item.get("wikidata"))
        claim = claims.get(qid, {}) if qid else {}
        title = _wikipedia_title(item.get("wikipedia"))
        if not title:
            title = (((claim.get("sitelinks") or {}).get("enwiki") or {}).get("title"))
        if not title:
            briefs[key] = {"status": "unavailable", "reason": "No linked English Wikipedia page is recorded.",
                           "polity": item.get("name"), "wikidata": qid}
        else:
            try:
                summary = summary_fetcher(title)
                briefs[key] = {**summary, "polity": item.get("name"), "wikidata": qid, "title": title,
                               "source_url": summary.get("url") or "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
                               "summary_scope": "Current encyclopedia overview; not a period-specific historical assertion",
                               "license": summary.get("license") or "CC BY-SA 4.0",
                               "attribution": summary.get("attribution") or "Wikipedia contributors"}
            except Exception as exc:
                briefs[key] = {"status": "failed", "reason": f"{type(exc).__name__}: {str(exc)[:180]}",
                               "polity": item.get("name"), "wikidata": qid, "title": title}
        _write_gzip(path, briefs)
        _progress(stage="Polity briefs", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
    return briefs


def _acquire_capitals(data_dir: Path, polities: dict[str, Any], claims: dict[str, Any],
                      claims_fetcher: Callable[[list[str]], dict[str, Any]], should_stop: Callable[[], bool]) -> dict[str, Any]:
    path = root(data_dir) / "capitals.json.gz"
    capitals = _read_manifest(path)
    capital_ids: set[str] = set()
    for key, item in polities.items():
        old = capitals.get(key)
        if old and old.get("status") in {"available", "unknown"}:
            continue
        qid = _valid_qid(item.get("wikidata"))
        for statement in ((claims.get(qid) or {}).get("claims") or {}).get("P36", []) if qid else []:
            cap = _qid_from_statement(statement)
            if cap:
                capital_ids.add(cap)
    entities: dict[str, Any] = {}
    missing = [qid for qid in sorted(capital_ids) if qid not in entities]
    for offset in range(0, len(missing), 20):
        if should_stop():
            break
        batch = missing[offset:offset + 20]
        try:
            response = claims_fetcher(batch)
            for qid in batch:
                if isinstance(response.get(qid), dict):
                    entities[qid] = response[qid]
        except Exception:
            continue
    for key, item in polities.items():
        if should_stop():
            break
        old = capitals.get(key)
        if old and old.get("status") in {"available", "unknown"}:
            _progress(stage="Capital records", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
            continue
        qid = _valid_qid(item.get("wikidata"))
        polity_claims = (claims.get(qid) or {}).get("claims") or {} if qid else {}
        records = []
        for statement in polity_claims.get("P36", []) or []:
            cap_qid = _qid_from_statement(statement)
            if not cap_qid:
                continue
            entity = entities.get(cap_qid) or {}
            labels = entity.get("labels") or {}
            label = ((labels.get("en") or {}).get("value") or (labels.get("en") or {}).get("label"))
            coords = []
            for coordinate in (entity.get("claims") or {}).get("P625", []) or []:
                value = ((coordinate.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if isinstance(value, dict) and isinstance(value.get("latitude"), (int, float)) and isinstance(value.get("longitude"), (int, float)):
                    coords.append({"latitude": value["latitude"], "longitude": value["longitude"],
                                   "coordinate_date_qualified": _statement_period(coordinate)["date_qualified"]})
            records.append({"wikidata": cap_qid, "name": label, **_statement_period(statement),
                            "coordinates": coords, "coordinate_source": "Wikidata P625",
                            "coordinate_note": "Coordinates are not assumed historical unless the coordinate statement is date-qualified."})
        capitals[key] = {"status": "available" if records else "unknown", "polity": item.get("name"),
                         "wikidata": qid, "records": records,
                         "reason": None if records else "No documented P36 capital statement was returned."}
        _write_gzip(path, capitals)
        _progress(stage="Capital records", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
    return capitals


def _acquire_heraldry(data_dir: Path, polities: dict[str, Any], claims: dict[str, Any],
                      commons_verifier: Callable[[str], dict[str, Any]],
                      asset_downloader: Callable[[str, Path], dict[str, Any]],
                      should_stop: Callable[[], bool]) -> dict[str, Any]:
    directory = root(data_dir) / "heraldry"
    path = directory / "index.json.gz"
    manifest = _read_manifest(path)
    commons_cache_path = directory / "commons-cache.json.gz"
    commons_cache = _read_manifest(commons_cache_path)
    for key, item in polities.items():
        if should_stop():
            break
        old = manifest.get(key)
        if old and old.get("status") in {"verified", "unavailable", "excluded_license"}:
            _progress(stage="Heraldry and period variations", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
            continue
        qid = _valid_qid(item.get("wikidata"))
        polity_claims = (claims.get(qid) or {}).get("claims") or {} if qid else {}
        claims_for_images = []
        for prop, kind in (("P94", "coat of arms"), ("P41", "flag")):
            for statement in polity_claims.get(prop, []) or []:
                if statement.get("rank") == "deprecated":
                    continue
                filename = ((statement.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if isinstance(filename, str) and filename.strip():
                    claims_for_images.append({"filename": filename.strip(), "kind": kind, **_statement_period(statement)})
        if not claims_for_images:
            manifest[key] = {"status": "unavailable", "polity": item.get("name"), "wikidata": qid,
                             "assets": [], "reason": "No P94 coat-of-arms or P41 flag claim is recorded."}
            _write_gzip(path, manifest)
            _progress(stage="Heraldry and period variations", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
            continue
        assets = []
        for source in claims_for_images:
            if should_stop():
                break
            filename = source["filename"]
            verified = commons_cache.get(filename)
            if verified is None:
                try:
                    verified = commons_verifier(filename)
                except Exception as exc:
                    verified = {"status": "failed", "license_eligible": False,
                                "reason": f"{type(exc).__name__}: {str(exc)[:160]}"}
                commons_cache[filename] = verified
                _write_gzip(commons_cache_path, commons_cache)
            if not verified.get("license_eligible"):
                assets.append({**source, "status": "excluded_license" if verified.get("status") != "failed" else "failed",
                               "license": verified.get("license"), "reason": verified.get("reason") or "Commons licence was not eligible."})
                continue
            url = verified.get("emblem_url")
            if not isinstance(url, str) or not url.startswith("https://"):
                assets.append({**source, "status": "failed", "reason": "Commons did not return a verified HTTPS thumbnail."})
                continue
            digest = hashlib.sha256((filename + url).encode("utf-8")).hexdigest()
            destination = directory / "assets" / digest
            try:
                downloaded = asset_downloader(url, destination)
                assets.append({**source, "status": "verified", **downloaded,
                               "filename": filename, "commons_url": verified.get("commons_url"),
                               "license": verified.get("license"), "license_url": verified.get("license_url"),
                               "attribution": verified.get("attribution")})
            except Exception as exc:
                assets.append({**source, "status": "failed", "reason": f"{type(exc).__name__}: {str(exc)[:180]}",
                               "license": verified.get("license"), "commons_url": verified.get("commons_url")})
        states = {asset.get("status") for asset in assets}
        overall = "verified" if "verified" in states and not ({"failed", "excluded_license"} & states) else "partial" if "verified" in states else "excluded_license" if "excluded_license" in states else "failed"
        manifest[key] = {"status": overall, "polity": item.get("name"), "wikidata": qid, "assets": assets}
        _write_gzip(path, manifest)
        _progress(stage="Heraldry and period variations", current=item.get("name"), completed_units=int(_PROGRESS.get("completed_units") or 0) + 1)
    return manifest


def _manifest_complete(manifest: dict[str, Any], keys: set[str], allowed: set[str]) -> bool:
    return keys.issubset(manifest) and all((manifest.get(key) or {}).get("status") in allowed for key in keys)


def status(data_dir: Path, years: list[int] | None = None) -> dict[str, Any]:
    base = root(data_dir)
    index = _read_manifest(base / "index.json.gz")
    if years is None:
        stored_years = index.get("years") if isinstance(index.get("years"), list) else []
        years = [int(year) for year in stored_years if str(year).isdigit()]
    done = [year for year in years if read_year(data_dir, year) is not None]
    polities = index.get("polities") if isinstance(index.get("polities"), dict) else {}
    keys = set(polities)
    briefs = _read_manifest(base / "briefs.json.gz")
    capitals = _read_manifest(base / "capitals.json.gz")
    heraldry = _read_manifest(base / "heraldry" / "index.json.gz")
    boundaries_present = len(done) == len(years) and bool(years)
    index_present = bool(keys) and set(index.get("years") or []) == set(years)
    briefs_present = _manifest_complete(briefs, keys, {"available", "unavailable"})
    capitals_present = _manifest_complete(capitals, keys, {"available", "unknown"})
    heraldry_present = _manifest_complete(heraldry, keys, {"verified", "unavailable", "excluded_license", "partial"})
    # A verified image is only present when its local bytes exist and match the recorded checksum.
    heraldry_files_ok = True
    for record in heraldry.values():
        for asset in record.get("assets") or []:
            if asset.get("status") != "verified":
                continue
            path = base / "heraldry" / str(asset.get("path") or "")
            try:
                payload = path.read_bytes()
                heraldry_files_ok = heraldry_files_ok and hashlib.sha256(payload).hexdigest() == asset.get("sha256")
            except OSError:
                heraldry_files_ok = False
    components_present = {
        "boundaries": boundaries_present, "index": index_present, "briefs": briefs_present,
        "capitals": capitals_present, "heraldry": heraldry_present and heraldry_files_ok,
    }
    brief_unavailable = sum(1 for value in briefs.values() if value.get("status") == "unavailable")
    brief_failed = sum(1 for value in briefs.values() if value.get("status") == "failed")
    capital_unknown = sum(1 for value in capitals.values() if value.get("status") == "unknown")
    heraldry_unavailable = sum(1 for value in heraldry.values() if value.get("status") == "unavailable")
    heraldry_excluded = sum(1 for value in heraldry.values() if value.get("status") in {"excluded_license", "partial", "failed"})
    all_present = all(components_present.values())
    no_gaps = brief_unavailable == 0 and brief_failed == 0 and heraldry_unavailable == 0 and heraldry_excluded == 0
    complete = all_present and no_gaps
    files = [p for p in base.rglob("*") if p.is_file()] if base.is_dir() else []
    with _LOCK:
        running = bool(_PROGRESS.get("thread") and _PROGRESS["thread"].is_alive())
        started = _PROGRESS.get("started_at")
        elapsed = max(0.0, time.time() - started) if started else 0.0
        downloaded = int(_PROGRESS.get("downloaded_bytes") or 0)
        speed = downloaded / elapsed if elapsed > 0 else 0.0
        total_units = _PROGRESS.get("total_units")
        completed_units = int(_PROGRESS.get("completed_units") or 0)
        task_percent = min(100.0, completed_units * 100.0 / total_units) if total_units else None
        current_state = _PROGRESS.get("state")
        stage = _PROGRESS.get("stage")
        current = _PROGRESS.get("current")
        error = _PROGRESS.get("error")
    if running:
        state = "downloading"
    elif complete:
        state = "complete"
    elif current_state == "failed" or error:
        state = "failed"
    elif current_state == "paused":
        state = "paused"
    elif done or files:
        state = "incomplete"
    else:
        state = "not_downloaded"
    return {
        "name": "Empire – Complete Historical Polity Dataset",
        "complete": complete, "state": state, "stage": stage, "current": current,
        "progress_percent": task_percent, "progress_basis": "records and components processed; providers do not publish a reliable total byte size",
        "downloaded_bytes": downloaded, "download_speed_bytes_per_second": speed,
        "total_download_bytes": None, "remaining_bytes": None, "eta_seconds": None,
        "snapshots_done": len(done), "snapshots_total": len(years),
        "polity_count": len(polities), "qid_count": sum(1 for item in polities.values() if _valid_qid(item.get("wikidata"))),
        "coverage": {"first_year": min(years) if years else None, "last_year": max(years) if years else None},
        "local_bytes": sum(p.stat().st_size for p in files),
        "components": [{"id": name, "label": label, "available_in_this_build": can,
                        "present": bool(components_present.get(name)),
                        "complete": bool(components_present.get(name))
                        and (name != "briefs" or (brief_unavailable == 0 and brief_failed == 0))
                        and (name != "heraldry" or (heraldry_unavailable == 0 and heraldry_excluded == 0))}
                       for name, (label, can) in COMPONENTS.items()],
        "gaps": {"briefs_unavailable": brief_unavailable, "briefs_failed": brief_failed,
                 "capitals_unknown": capital_unknown, "heraldry_unavailable": heraldry_unavailable,
                 "heraldry_excluded_or_failed": heraldry_excluded},
        "license": {"boundaries": empire_data.CLIOPATRIA_LICENSE, "Wikidata": "CC0",
                    "Wikipedia summaries": "CC BY-SA 4.0", "Commons images": "verified per file; licence and attribution retained"},
        "attribution": empire_data.CLIOPATRIA_ATTRIBUTION,
        "error": error,
    }


def acquire(data_dir: Path, years: list[int] | None = None,
            requester: Callable[[str], dict[str, Any]] = empire_data._request_json,
            should_stop: Callable[[], bool] = lambda: False,
            claims_fetcher: Callable[[list[str]], dict[str, Any]] | None = None,
            summary_fetcher: Callable[[str], dict[str, Any]] | None = None,
            commons_verifier: Callable[[str], dict[str, Any]] | None = None,
            asset_downloader: Callable[[str, Path], dict[str, Any]] = _download_commons_asset) -> None:
    """Acquire all package components resumably; unavailable material stays explicit."""
    years = years or empire_data.cliopatria_available_years()
    existing_years = {year for year in years if read_year(data_dir, year) is not None}
    with _LOCK:
        if _PROGRESS.get("started_at") is None or _PROGRESS.get("state") != "running":
            _PROGRESS.update(started_at=time.time(), downloaded_bytes=0, error=None)
        _PROGRESS.update(state="running", stop=False, total_units=len(years) + 1,
                         completed_units=len(existing_years))
    measured_request = _measured_request if requester is empire_data._request_json else requester
    claims_fetcher = claims_fetcher or (lambda qids: empire_data.fetch_wikidata_claims(qids, requester=_measured_request))
    summary_fetcher = summary_fetcher or (lambda title: empire_data.fetch_wikipedia_summary(title, requester=_measured_request))
    commons_verifier = commons_verifier or (lambda filename: empire_data.verify_commons_emblem(filename, requester=_measured_request))
    for year in years:
        if should_stop():
            _progress(state="paused", stage="Paused", current=None)
            return
        if year not in existing_years:
            _progress(stage="Historical boundary snapshots", current=str(year))
            _write_gzip(_year_file(data_dir, year), fetch_year(year, measured_request))
            existing_years.add(year)
        _progress(completed_units=len(existing_years))
    index = _build_index(data_dir, years)
    polities = index["polities"]
    total_units = len(years) + 1 + len(polities) * 4
    _progress(stage="Building polity index", current=None, completed_units=int(_PROGRESS.get("completed_units") or 0) + 1, total_units=total_units)
    if should_stop():
        _progress(state="paused", stage="Paused", current=None)
        return
    # Claims, briefs, capitals and heraldry each account for one unit per polity.
    claims = _acquire_claims(data_dir, polities, claims_fetcher, should_stop, total_units)
    if should_stop():
        _progress(state="paused", stage="Paused", current=None)
        return
    briefs = _acquire_briefs(data_dir, polities, claims, summary_fetcher, should_stop)
    if should_stop():
        _progress(state="paused", stage="Paused", current=None)
        return
    capitals = _acquire_capitals(data_dir, polities, claims, claims_fetcher, should_stop)
    if should_stop():
        _progress(state="paused", stage="Paused", current=None)
        return
    heraldry = _acquire_heraldry(data_dir, polities, claims, commons_verifier, asset_downloader, should_stop)
    result = status(data_dir, years)
    _progress(state="complete" if result["complete"] else "incomplete",
              stage="Validation complete" if result["complete"] else "Validation found documented source gaps",
              current=None, error=None if result["complete"] else "Some polities have unavailable summaries or licence-ineligible/unavailable heraldry; see the component gap counts.")
    return None


def polity_details(data_dir: Path, qid: str, year: int) -> dict[str, Any] | None:
    """Return the acquired, licence-checked offline Empire record for a QID and historical year."""
    normalized = empire_data._qid(qid)
    if not normalized:
        return None
    index = _read_manifest(root(data_dir) / "index.json.gz")
    polities = index.get("polities") if isinstance(index.get("polities"), dict) else {}
    key = next((name for name, item in polities.items()
                if _valid_qid(item.get("wikidata")) == normalized), None)
    if key is None:
        return None
    item = polities[key]
    claims_manifest = _read_manifest(root(data_dir) / "wikidata-claims.json.gz")
    claim_record = claims_manifest.get(normalized) or {}
    brief = _read_manifest(root(data_dir) / "briefs.json.gz").get(key) or {}
    capital_record = _read_manifest(root(data_dir) / "capitals.json.gz").get(key) or {}
    heraldry_record = _read_manifest(root(data_dir) / "heraldry" / "index.json.gz").get(key) or {}
    active_capitals = []
    for capital in capital_record.get("records", []) or []:
        start, end = capital.get("valid_from"), capital.get("valid_to")
        if start is None and end is None:
            continue
        if (start is None or int(start) <= int(year)) and (end is None or int(end) >= int(year)):
            active_capitals.append(capital)
    assets = []
    heraldry_root = (root(data_dir) / "heraldry").resolve()
    for asset in heraldry_record.get("assets", []) or []:
        if asset.get("status") != "verified" or not asset.get("path") or not asset.get("sha256"):
            continue
        start, end = asset.get("valid_from"), asset.get("valid_to")
        if start is None or end is None or not int(start) <= int(year) <= int(end):
            continue
        asset_path = (heraldry_root / str(asset["path"])).resolve()
        if heraldry_root not in asset_path.parents or not asset_path.is_file():
            continue
        if hashlib.sha256(asset_path.read_bytes()).hexdigest() != asset["sha256"]:
            continue
        assets.append(asset)
    emblem = next((asset for asset in assets if asset.get("kind") == "coat of arms"), None)
    if emblem is None:
        emblem = next((asset for asset in assets if asset.get("kind") == "flag"), None)
    entity_description = ((claim_record.get("descriptions") or {}).get("en") or {}).get("value")
    aliases = [entry.get("value") for entry in ((claim_record.get("aliases") or {}).get("en") or []) if entry.get("value")]
    summary = brief.get("extract") or entity_description or "No offline English polity brief is available."
    wiki_url = item.get("wikipedia") or brief.get("source_url")
    warnings = []
    boundary_snapshot_available = int(year) in [int(value) for value in (item.get("years") or [])]
    if not boundary_snapshot_available:
        warnings.append("No boundary snapshot for this polity in the selected year; only stored general metadata is shown.")
    if brief.get("status") != "available":
        warnings.append(brief.get("reason") or "The offline polity brief is unavailable.")
    if not active_capitals:
        warnings.append("No capital record with date coverage for the selected year is available.")
    if not emblem:
        warnings.append(heraldry_record.get("reason") or "No licence-verified, date-qualified heraldry asset is available for the selected year.")
    emblem_url = None
    if emblem:
        emblem_url = "/api/empire/package/heraldry/" + urllib.parse.quote(str(emblem["path"]).replace("\\", "/"), safe="/")
    return {
        "status": "cached" if not warnings else "partial",
        "qid": normalized, "year": int(year), "name": item.get("name") or normalized,
        "boundary_snapshot_available": boundary_snapshot_available, "boundary_snapshot_years": item.get("years") or [],
        "name_language": "en" if item.get("name") else "unavailable",
        "description": entity_description, "aliases": list(dict.fromkeys(aliases))[:30],
        "administrative_seat": active_capitals[0].get("name") if active_capitals else None,
        "capital_records": active_capitals, "head_of_state": None, "government": None,
        "subordinate_territories": None, "summary": summary,
        "summary_note": brief.get("summary_scope") or "Offline encyclopedia overview; not a complete year-specific historical assertion.",
        "summary_source_url": brief.get("source_url"), "summary_source_license": brief.get("license"),
        "summary_attribution": brief.get("attribution"),
        "emblem_url": emblem_url, "emblem_license_eligible": bool(emblem),
        "emblem_status": "verified" if emblem else heraldry_record.get("status", "unavailable"),
        "emblem_type": emblem.get("kind") if emblem else None, "emblem_date_qualified": bool(emblem),
        "emblem_license": emblem.get("license") if emblem else None,
        "emblem_license_url": emblem.get("license_url") if emblem else None,
        "emblem_attribution": emblem.get("attribution") if emblem else None,
        "emblem_commons_url": emblem.get("commons_url") if emblem else None,
        "emblem_reason": None if emblem else (heraldry_record.get("reason") or "No verified emblem is stored for this period."),
        "historical_claims_note": "Offline package data is limited to the acquired, date-qualified records. Unknown rulers, governments and subordinate territories remain unknown.",
        "wikidata_url": "https://www.wikidata.org/wiki/" + normalized, "wikipedia_url": wiki_url,
        "source": "Context complete historical polity dataset (offline)", "offline": True,
        "provider_warnings": warnings, "cache_schema_version": 1,
    }


def start(data_dir: Path) -> dict[str, Any]:
    with _LOCK:
        thread = _PROGRESS.get("thread")
        if not (thread and thread.is_alive()):
            _PROGRESS.update(stop=False, error=None, state="running", started_at=time.time(),
                             downloaded_bytes=0, completed_units=0, total_units=None,
                             stage="Preparing package", current=None)
            def run() -> None:
                try:
                    acquire(data_dir, should_stop=lambda: bool(_PROGRESS.get("stop")))
                except Exception as exc:
                    _progress(state="failed", error=f"{type(exc).__name__}: {str(exc)[:240]}", stage="Failed", current=None)
            thread = threading.Thread(target=run, daemon=True)
            _PROGRESS["thread"] = thread
            thread.start()
    return status(data_dir)


def pause() -> None:
    with _LOCK:
        _PROGRESS["stop"] = True
