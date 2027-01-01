"""Verified Wikidata/Commons logos for spaceport controlling and operating entities."""
from __future__ import annotations

import netutil
import html
import json
import os
import re
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

WIKIDATA_ENTITY = "https://www.wikidata.org/wiki/Special:EntityData/"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "Context/1.2 (spaceport entity logo verification; public open-data client)"
DATA_DIR = Path(os.environ.get("CONTEXT_DATA_DIR", Path(__file__).resolve().parent / "data")).resolve()

def _request_json(url: str, timeout: int = 20) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with netutil.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Source returned HTTP {response.status}")
        payload = json.loads(response.read(3_000_000).decode("utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError("Source returned an invalid JSON object")
    return payload

WIKIDATA_SPARQL_ENDPOINT = "https://query-next.wikidata.org/sparql"
SPACEPORT_SPARQL_QUERY = """SELECT ?item ?itemLabel ?coord ?countryLabel ?operator ?operatorLabel ?owner ?ownerLabel WHERE {
  VALUES ?class { wd:Q194188 wd:Q1933026 wd:Q136563003 }
  ?item wdt:P31/wdt:P279* ?class;
        wdt:P625 ?coord.
  OPTIONAL { ?item wdt:P17 ?country. }
  OPTIONAL { ?item wdt:P137 ?operator. }
  OPTIONAL { ?item wdt:P127 ?owner. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
LIMIT 500
"""

def _request_sparql(query: str = SPACEPORT_SPARQL_QUERY, timeout: int = 45) -> dict[str, Any]:
    body = urllib.parse.urlencode({"query": query}).encode("utf-8")
    request = urllib.request.Request(
        WIKIDATA_SPARQL_ENDPOINT,
        data=body,
        headers={
            "User-Agent": USER_AGENT + " (spaceport geodata; contact: repository issue tracker)",
            "Accept": "application/sparql-results+json",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        },
        method="POST",
    )
    with netutil.urlopen(request, timeout=timeout) as response:
        raw = response.read(6_000_000)
        if response.status != 200:
            raise RuntimeError(f"Wikidata Query Service returned HTTP {response.status}")
    payload = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), dict):
        raise ValueError("Wikidata Query Service returned an invalid SPARQL result.")
    return payload


def _qid_from_uri(value: Any) -> str | None:
    match = re.search(r"/(Q[1-9][0-9]*)$", str(value or ""))
    return match.group(1) if match else None


def _point_from_wkt(value: Any) -> tuple[float, float] | None:
    match = re.search(r"Point\s*\(\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s*\)", str(value or ""), re.I)
    if not match:
        return None
    lon, lat = float(match.group(1)), float(match.group(2))
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        return None
    return lon, lat


def load_wikidata_spaceports(data_dir: Path | None = None, requester=None,
                             max_age_seconds: int = 86400) -> dict[str, Any]:
    """Return cached, coordinate-bearing Wikidata spaceports/rocket launch sites."""
    directory = Path(data_dir or DATA_DIR).resolve()
    path = directory / "spaceports-wikidata.json"
    cached = None
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        age = time.time() - float(cached.get("_cached_at", 0))
        if age < max_age_seconds and isinstance(cached.get("items"), list):
            return {
                "status": "cached", "source": "Wikidata Query Service (CC0)",
                "retrieved_at": cached.get("retrieved_at"), "items": cached["items"],
                "stale": False, "cache_age_seconds": max(0, int(age)),
            }
    except (OSError, ValueError, TypeError):
        cached = None
    try:
        payload = (requester or _request_sparql)()
        bindings = ((payload.get("results") or {}).get("bindings") or [])
        merged: dict[str, dict[str, Any]] = {}
        for row in bindings:
            item_uri = (row.get("item") or {}).get("value")
            qid = _qid_from_uri(item_uri)
            point = _point_from_wkt((row.get("coord") or {}).get("value"))
            if not qid or not point:
                continue
            lon, lat = point
            item = merged.setdefault(qid, {
                "qid": qid,
                "name": _clean((row.get("itemLabel") or {}).get("value")) or qid,
                "lon": lon, "lat": lat,
                "country": _clean((row.get("countryLabel") or {}).get("value")),
                "operator": "", "operator_qid": "",
                "owner": "", "owner_qid": "",
                "wikidata_url": f"https://www.wikidata.org/wiki/{qid}",
            })
            operator = row.get("operator") or {}
            operator_qid = _qid_from_uri(operator.get("value"))
            if operator_qid and not item["operator_qid"]:
                item["operator_qid"] = operator_qid
                item["operator"] = _clean((row.get("operatorLabel") or {}).get("value"))
            owner = row.get("owner") or {}
            owner_qid = _qid_from_uri(owner.get("value"))
            if owner_qid and not item["owner_qid"]:
                item["owner_qid"] = owner_qid
                item["owner"] = _clean((row.get("ownerLabel") or {}).get("value"))
        items = list(merged.values())
        if not items and cached and isinstance(cached.get("items"), list) and cached["items"]:
            return {
                "status": "stale", "source": "Wikidata Query Service (CC0)",
                "retrieved_at": cached.get("retrieved_at"), "items": cached["items"],
                "stale": True, "error": "The provider returned an empty result; previously cached spaceports were preserved.",
            }
        result = {
            "status": "live", "source": "Wikidata Query Service (CC0)",
            "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "items": items, "stale": False,
        }
        directory.mkdir(parents=True, exist_ok=True)
        stored = dict(result, _cached_at=time.time())
        fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(stored, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, path)
        except Exception:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise
        return result
    except Exception as exc:
        if cached and isinstance(cached.get("items"), list):
            return {
                "status": "stale", "source": "Wikidata Query Service (CC0)",
                "retrieved_at": cached.get("retrieved_at"), "items": cached["items"],
                "stale": True, "error": f"{type(exc).__name__}: {str(exc)[:240]}",
            }
        raise


def load_wikidata_spaceport_features(bbox: tuple[float, float, float, float],
                                     data_dir: Path | None = None, requester=None) -> dict[str, Any]:
    west, south, east, north = bbox
    records = load_wikidata_spaceports(data_dir=data_dir, requester=requester)
    features = []
    for item in records.get("items", []):
        lon, lat = float(item["lon"]), float(item["lat"])
        if not (west <= lon <= east and south <= lat <= north):
            continue
        props = {
            "name": item.get("name") or item["qid"],
            "wikidata": item["qid"],
            "wikidata_url": item.get("wikidata_url"),
            "country": item.get("country") or "",
            "source": "Wikidata Query Service (CC0)",
            "dataset": "Wikidata",
            "licence": "CC0 1.0",
            "spaceport_source": "Wikidata",
            "asset_status": "unknown",
        }
        if item.get("operator"):
            props["operator"] = item["operator"]
        if item.get("operator_qid"):
            props["operator:wikidata"] = item["operator_qid"]
        if item.get("owner"):
            props["owner"] = item["owner"]
        if item.get("owner_qid"):
            props["owner:wikidata"] = item["owner_qid"]
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": props,
        })
    return {
        "status": records.get("status", "unknown"),
        "source": records.get("source", "Wikidata Query Service (CC0)"),
        "retrieved_at": records.get("retrieved_at"),
        "stale": bool(records.get("stale")),
        "error": records.get("error"),
        "feature_count": len(features),
        "geojson": {"type": "FeatureCollection", "features": features},
    }


def _clean(value: Any) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", str(value or ""))).strip()

def _allowed_license(name: str) -> bool:
    normalized = name.lower()
    if re.search(r"non.?commercial|\bnc\b|\bnd\b|all rights reserved|proprietary", normalized):
        return False
    return bool(re.search(r"public domain|cc0|cc by(?:-sa)?(?:\s|$)|creative commons attribution", normalized))

def _entity_logo(qid: str, requester=_request_json) -> dict[str, Any]:
    payload = requester(WIKIDATA_ENTITY + urllib.parse.quote(qid) + ".json")
    entity = (payload.get("entities") or {}).get(qid) or {}
    label = (entity.get("labels") or {}).get("en", {}).get("value") or qid
    claims = entity.get("claims") or {}
    statements = claims.get("P154") or []
    filename = None
    for statement in statements:
        if statement.get("rank") == "deprecated":
            continue
        filename = (statement.get("mainsnak") or {}).get("datavalue", {}).get("value")
        if filename:
            break
    if not isinstance(filename, str) or not filename.strip():
        return {"status": "no_verified_logo", "qid": qid, "entity_name": label, "wikidata_url": f"https://www.wikidata.org/wiki/{qid}"}
    params = urllib.parse.urlencode({
        "action": "query",
        "titles": "File:" + filename,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": "360",
        "format": "json",
    })
    commons = requester(COMMONS_API + "?" + params)
    pages = ((commons.get("query") or {}).get("pages") or {})
    page = next(iter(pages.values()), {})
    info = (page.get("imageinfo") or [{}])[0]
    metadata = info.get("extmetadata") or {}
    license_name = _clean((metadata.get("LicenseShortName") or {}).get("value"))
    license_url_html = str((metadata.get("LicenseUrl") or {}).get("value") or "")
    license_url_match = re.search(r"""href=["'](https?://[^"']+)""", license_url_html)
    license_url = html.unescape(license_url_match.group(1)) if license_url_match else None
    artist = _clean((metadata.get("Artist") or {}).get("value"))
    credit = _clean((metadata.get("Credit") or {}).get("value"))
    attribution = artist or credit or _clean((metadata.get("Attribution") or {}).get("value"))
    needs_attribution = bool(re.search(r"cc by", license_name, re.I)) and not bool(re.search(r"public domain|cc0", license_name, re.I))
    if not info.get("thumburl") or not _allowed_license(license_name) or (needs_attribution and not attribution):
        return {
            "status": "excluded",
            "qid": qid,
            "entity_name": label,
            "wikidata_url": f"https://www.wikidata.org/wiki/{qid}",
            "commons_url": info.get("descriptionurl"),
            "license": license_name or "not stated",
            "license_url": license_url or None,
            "attribution": attribution or None,
            "reason": "No reusable verified logo licence and attribution were established.",
        }
    return {
        "status": "verified",
        "qid": qid,
        "entity_name": label,
        "logo_url": info["thumburl"],
        "commons_url": info.get("descriptionurl"),
        "wikidata_url": f"https://www.wikidata.org/wiki/{qid}",
        "license": license_name,
        "license_url": license_url or None,
        "attribution": attribution or None,
        "filename": filename,
    }

def load_spaceport_entity_logo(qid: str, data_dir: Path | None = None, fetcher=_entity_logo) -> dict[str, Any]:
    qid = str(qid or "").strip()
    if not re.fullmatch(r"Q[1-9][0-9]*", qid):
        raise ValueError("A valid Wikidata QID is required")
    directory = Path(data_dir or DATA_DIR).resolve()
    path = directory / "spaceport-logos" / f"{qid}.json"
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        ttl = 900 if cached.get("status") == "unavailable" else 30 * 86400
        if time.time() - float(cached.get("_cached_at", 0)) < ttl:
            return {key: value for key, value in cached.items() if key != "_cached_at"}
    except (OSError, ValueError, TypeError):
        pass
    try:
        result = fetcher(qid)
    except Exception as exc:
        # Remember failures briefly so a reload does not repeat the request at once.
        result = {"status": "unavailable", "qid": qid, "error": f"{type(exc).__name__}: {str(exc)[:180]}"}
    stored = dict(result)
    stored["_cached_at"] = time.time()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(stored, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return result

def load_spaceport_entity_logos(owner_qid: str | None, operator_qid: str | None,
                                data_dir: Path | None = None, logo_loader=load_spaceport_entity_logo,
                                controller_qid: str | None = None) -> dict[str, Any]:
    def first_qid(value: str | None) -> str | None:
        match = re.search(r"Q[1-9][0-9]*", str(value or ""))
        return match.group(0) if match else None

    owner_id, operator_id, controller_id = first_qid(owner_qid), first_qid(operator_qid), first_qid(controller_qid)
    result: dict[str, Any] = {"status": "partial", "owner": None, "operator": None, "controller": None}
    resolved: dict[str, dict[str, Any]] = {}
    for key, qid in (("owner", owner_id), ("operator", operator_id), ("controller", controller_id)):
        if not qid:
            continue
        if qid in resolved:
            result[key] = resolved[qid]
            continue
        try:
            item = logo_loader(qid, data_dir=data_dir)
        except Exception as exc:
            item = {"status": "unavailable", "qid": qid, "error": f"{type(exc).__name__}: {str(exc)[:180]}"}
        result[key] = item
        resolved[qid] = item
    result["status"] = "ok" if any(item and item.get("status") == "verified" for item in (result["owner"], result["operator"], result["controller"])) else "partial"
    return result
