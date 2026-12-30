"""Verified Wikidata/Commons logos for spaceport controlling and operating entities."""
from __future__ import annotations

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
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Source returned HTTP {response.status}")
        payload = json.loads(response.read(3_000_000).decode("utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError("Source returned an invalid JSON object")
    return payload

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
        if time.time() - float(cached.get("_cached_at", 0)) < 30 * 86400:
            return {key: value for key, value in cached.items() if key != "_cached_at"}
    except (OSError, ValueError, TypeError):
        pass
    result = fetcher(qid)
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
