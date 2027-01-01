"""Historical polity metadata retrieval for the Context 1.2 Empire workspace.

Geometry is served as viewport vector tiles by OpenHistoricalMap. This module
retrieves only one selected boundary relation's tags and its linked Wikidata
entity; it does not download a global historical dataset.
"""
from __future__ import annotations

import netutil
import html
import math
import hashlib
import json
import email.utils
import threading
import os
import re
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

OHM_OVERPASS = "https://overpass-api.openhistoricalmap.org/api/interpreter"
WIKIDATA_ENTITY = "https://www.wikidata.org/wiki/Special:EntityData/"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WIKIPEDIA_SUMMARY_API = "https://en.wikipedia.org/api/rest_v1/page/summary/"
CACHE_SCHEMA_VERSION = 4
USER_AGENT = "Context/1.2 (local historical map; contact via project repository)"
DATA_DIR = Path(os.environ.get("CONTEXT_DATA_DIR", Path(__file__).resolve().parent / "data")).resolve()

_PROVIDER_GATES_LOCK = threading.Lock()
_PROVIDER_GATES: dict[str, dict[str, Any]] = {}


def _request_json(url: str, data: bytes | None = None, timeout: int = 25,
                  on_bytes: Callable[[int], None] | None = None) -> dict[str, Any]:
    request = urllib.request.Request(url, data=data, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded" if data else "application/json",
    })
    host = urllib.parse.urlsplit(url).netloc.lower()
    # Wikidata and Commons enforce stricter public-client limits than the
    # other historical providers. Keep one process-wide serial gate per host.
    minimum_interval = 1.0 if host.endswith("wikidata.org") else 0.5 if host.endswith("wikimedia.org") else 0.2
    with _PROVIDER_GATES_LOCK:
        gate = _PROVIDER_GATES.setdefault(host, {"lock": threading.Lock(), "next_at": 0.0, "interval": minimum_interval})
        gate["interval"] = max(float(gate.get("interval", 0.0)), minimum_interval)
    raw = b""
    with gate["lock"]:
        for attempt in range(4):
            wait = max(0.0, float(gate["next_at"]) - time.monotonic())
            if wait:
                time.sleep(wait)
            try:
                with netutil.urlopen(request, timeout=timeout) as response:
                    if response.status != 200:
                        raise RuntimeError(f"Source returned HTTP {response.status}")
                    raw = response.read(40_000_000)
                    if on_bytes is not None:
                        on_bytes(len(raw))
                gate["next_at"] = time.monotonic() + minimum_interval
                break
            except urllib.error.HTTPError as exc:
                status = int(exc.code)
                if status == 429 or status in (500, 502, 503, 504):
                    retry_after = 0.0
                    raw_retry = exc.headers.get("Retry-After") if exc.headers else None
                    if raw_retry:
                        try:
                            retry_after = max(0.0, float(raw_retry))
                        except (TypeError, ValueError):
                            try:
                                retry_after = max(0.0, email.utils.parsedate_to_datetime(raw_retry).timestamp() - time.time())
                            except (TypeError, ValueError, OverflowError):
                                retry_after = 0.0
                    delay = min(90.0, max(retry_after, minimum_interval * (2 ** (attempt + 1))))
                    gate["next_at"] = time.monotonic() + delay
                    if attempt < 3:
                        continue
                raise RuntimeError(f"Historical metadata provider returned HTTP {status}") from exc
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Historical metadata provider returned malformed JSON") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("Historical metadata provider returned a non-object JSON response")
    return payload

def fetch_ohm_relation(osm_id: int) -> dict[str, Any]:
    query = f"[out:json][timeout:20];nwr(id:{int(osm_id)});out tags;"
    body = urllib.parse.urlencode({"data": query}).encode("utf-8")
    payload = _request_json(OHM_OVERPASS, body)
    elements = payload.get("elements") or []
    element = next((row for row in elements if row.get("type") in {"node", "way", "relation"}), None)
    if not element:
        raise LookupError(f"OpenHistoricalMap boundary element {osm_id} was not found")
    return {"osm_type": element.get("type"), "tags": element.get("tags") or {}, "version": element.get("version"), "timestamp": element.get("timestamp")}

def fetch_wikidata_entity(qid: str) -> dict[str, Any]:
    return _request_json(WIKIDATA_ENTITY + urllib.parse.quote(qid) + ".json")

def fetch_wikidata_labels(qids: list[str], requester: Callable[[str], dict[str, Any]] = _request_json) -> dict[str, Any]:
    if not qids:
        return {}
    params = urllib.parse.urlencode({
        "action": "wbgetentities", "ids": "|".join(qids[:40]),
        "props": "labels|descriptions", "languages": "en", "format": "json",
    })
    payload = requester(WIKIDATA_API + "?" + params)
    return payload.get("entities") or {}

def _qid(value: Any) -> str | None:
    if isinstance(value, dict):
        value = value.get("id")
    match = re.fullmatch(r"Q[1-9][0-9]*", str(value or ""))
    return match.group(0) if match else None

def _year_from_time(value: Any) -> int | None:
    if isinstance(value, dict):
        value = value.get("time")
    match = re.match(r"^([+-])(\d+)-", str(value or ""))
    if not match:
        return None
    year = int(match.group(2))
    return -year if match.group(1) == "-" else year

def _claim_values(claims: dict[str, Any], prop: str, year: int, limit: int = 20, require_date: bool = False) -> list[Any]:
    result = []
    for statement in claims.get(prop, []) or []:
        if statement.get("rank") == "deprecated":
            continue
        qualifiers = statement.get("qualifiers") or {}
        start_values = qualifiers.get("P580") or []
        end_values = qualifiers.get("P582") or []
        if require_date and not start_values and not end_values:
            continue
        starts = [_year_from_time(item.get("datavalue", {}).get("value")) for item in start_values]
        ends = [_year_from_time(item.get("datavalue", {}).get("value")) for item in end_values]
        starts = [value for value in starts if value is not None]
        ends = [value for value in ends if value is not None]
        if starts and max(starts) > year:
            continue
        if ends and min(ends) < year:
            continue
        value = (statement.get("mainsnak") or {}).get("datavalue", {}).get("value")
        if value is not None:
            result.append(value)
        if len(result) >= limit:
            break
    return result

def _text_values(claims: dict[str, Any], prop: str, year: int, require_date: bool = False) -> list[str]:
    values = _claim_values(claims, prop, year, require_date=require_date)
    result = []
    for value in values:
        if isinstance(value, str) and value:
            result.append(value)
        elif isinstance(value, dict) and value.get("text"):
            result.append(str(value["text"]))
    return result

def _qid_values(claims: dict[str, Any], prop: str, year: int, limit: int = 20, require_date: bool = False) -> list[str]:
    values = _claim_values(claims, prop, year, limit, require_date=require_date)
    return [qid for qid in (_qid(value) for value in values) if qid]

def _entity_item(payload: dict[str, Any], qid: str) -> dict[str, Any]:
    entities = payload.get("entities") or {}
    return entities.get(qid) or {}

def _label(item: dict[str, Any]) -> str | None:
    return (item.get("labels") or {}).get("en", {}).get("value")

def _description(item: dict[str, Any]) -> str | None:
    return (item.get("descriptions") or {}).get("en", {}).get("value")

def _image_url(filename: str | None) -> str | None:
    if not filename:
        return None
    return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(filename.replace(" ", "_"), safe="()!,'")

def _first_text_claim(claims: dict[str, Any], prop: str, year: int) -> str | None:
    values = _text_values(claims, prop, year)
    return values[0] if values else None

def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _plain_commons_text(value: Any) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", str(value or "")))).strip()

def verify_commons_emblem(filename: str, requester: Callable[[str], dict[str, Any]] = _request_json) -> dict[str, Any]:
    """Return a Commons image URL only when its reuse licence and attribution are verified."""
    from spaceport_data import _allowed_license

    normalized = str(filename or "").strip()
    if normalized.lower().startswith("file:"):
        normalized = normalized[5:].strip()
    if not normalized:
        return {"status": "unverified", "license_eligible": False, "reason": "No Commons file title was supplied."}
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "titles": "File:" + normalized,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": "360",
    })
    payload = requester(COMMONS_API + "?" + params)
    pages = ((payload.get("query") or {}).get("pages") or {})
    page = next(iter(pages.values()), {})
    info = (page.get("imageinfo") or [{}])[0]
    metadata = info.get("extmetadata") or {}
    license_name = _plain_commons_text((metadata.get("LicenseShortName") or {}).get("value"))
    license_url_html = str((metadata.get("LicenseUrl") or {}).get("value") or "")
    license_url_match = re.search(r"""href=["'](https?://[^"']+)""", license_url_html)
    license_url = html.unescape(license_url_match.group(1)) if license_url_match else (license_url_html if license_url_html.startswith("https://") else None)
    artist = _plain_commons_text((metadata.get("Artist") or {}).get("value"))
    credit = _plain_commons_text((metadata.get("Credit") or {}).get("value"))
    attribution = artist or credit or _plain_commons_text((metadata.get("Attribution") or {}).get("value"))
    needs_attribution = bool(re.search(r"cc by", license_name, re.I)) and not bool(re.search(r"public domain|cc0", license_name, re.I))
    eligible = bool(info.get("thumburl")) and _allowed_license(license_name) and not (needs_attribution and not attribution)
    result = {
        "status": "verified" if eligible else "excluded",
        "license_eligible": bool(eligible),
        "emblem_url": info.get("thumburl") if eligible else None,
        "commons_url": info.get("descriptionurl"),
        "license": license_name or "not stated",
        "license_url": license_url,
        "attribution": attribution or None,
        "filename": normalized,
    }
    if not eligible:
        result["reason"] = "Commons reuse licence or required attribution was not verified; heraldry image withheld."
    return result


def fetch_wikipedia_summary(title: str, requester: Callable[[str], dict[str, Any]] = _request_json) -> dict[str, Any]:
    """Fetch the short English Wikipedia lead extract for the linked entity."""
    normalized = str(title or "").strip().replace(" ", "_")
    if not normalized:
        return {"status": "unavailable", "extract": None}
    payload = requester(WIKIPEDIA_SUMMARY_API + urllib.parse.quote(normalized, safe="_()'!,.-"))
    extract = re.sub(r"\s+", " ", str(payload.get("extract") or "")).strip()
    content_url = (((payload.get("content_urls") or {}).get("desktop") or {}).get("page"))
    return {
        "status": "available" if extract else "unavailable",
        "extract": extract[:1800] if extract else None,
        "url": content_url if isinstance(content_url, str) and content_url.startswith("https://") else None,
        "license": "CC BY-SA 4.0",
        "attribution": "Wikipedia contributors",
    }

def load_empire_details(
    osm_id: int,
    year: int,
    name: str | None = None,
    data_dir: Path | None = None,
    relation_fetcher: Callable[[int], dict[str, Any]] = fetch_ohm_relation,
    entity_fetcher: Callable[[str], dict[str, Any]] = fetch_wikidata_entity,
    labels_fetcher: Callable[[list[str]], dict[str, Any]] = fetch_wikidata_labels,
    commons_verifier: Callable[[str], dict[str, Any]] | None = None,
    wikipedia_fetcher: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if int(osm_id) <= 0:
        raise ValueError("A positive OpenHistoricalMap relation ID is required")
    year = int(year)
    if not -3000 <= year <= 2026:
        raise ValueError("Historical year must be between 3000 BCE and 2026 CE")
    directory = Path(data_dir or DATA_DIR).resolve()
    cache_path = directory / "empire" / f"{int(osm_id)}-{year}.json"
    cached = None
    try:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached.get("cache_schema_version") == CACHE_SCHEMA_VERSION and time.time() - float(cached.get("_cached_at", 0)) < 86400:
            return {key: value for key, value in cached.items() if key != "_cached_at"}
    except (OSError, ValueError, TypeError):
        cached = None

    def stale_cache(reason: str) -> dict[str, Any] | None:
        if isinstance(cached, dict) and cached.get("cache_schema_version") == CACHE_SCHEMA_VERSION:
            value = {key: item for key, item in cached.items() if key != "_cached_at"}
            value.update(status="stale", provider_warning=reason)
            return value
        return None

    try:
        relation = relation_fetcher(int(osm_id))
        if not isinstance(relation, dict) or not isinstance(relation.get("tags"), dict) or not relation.get("tags"):
            stale = stale_cache("OpenHistoricalMap returned an empty boundary record; previously cached details were retained.")
            if stale is not None:
                return stale
            raise RuntimeError("OpenHistoricalMap returned an empty boundary record.")
    except Exception as exc:
        stale = stale_cache(f"OpenHistoricalMap metadata temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
        if stale is not None:
            return stale
        raise
    tags = relation.get("tags") or {}
    qid_match = re.search(r"Q[1-9][0-9]*", str(tags.get("wikidata") or ""))
    qid = qid_match.group(0) if qid_match else None
    license_fields = [(key, str(tags.get(key) or "").strip()) for key in ("license", "source:license", "copyright:license", "data:license")]
    license_source, feature_license = next(((key, value) for key, value in license_fields if value), ("OpenHistoricalMap default", "Public domain unless otherwise noted"))
    copyright_notice = str(tags.get("copyright") or tags.get("source:copyright") or "").strip()
    license_lower = feature_license.lower()
    license_eligible = (
        not re.search(r"non.?commercial|\bNC\b|\bND\b|no.?derivatives|proprietary|all rights reserved", feature_license, re.I)
        and bool(re.search(r"cc0|public domain|cc[- ]?by|odbl", license_lower, re.I))
        and not (copyright_notice and license_source == "OpenHistoricalMap default")
    )
    result: dict[str, Any] = {
        "status": "partial",
        "osm_id": int(osm_id),
        "osm_type": relation.get("osm_type") or "relation",
        "name": str(tags.get("name:en") or name or tags.get("name") or f"Historical territory {osm_id}")[:240],
        "name_language": "en" if tags.get("name:en") else "source",
        "source_name": str(tags.get("name") or name or f"Historical territory {osm_id}")[:240],
        "year": year,
        "start_date": tags.get("start_date"),
        "end_date": tags.get("end_date"),
        "admin_level": tags.get("admin_level"),
        "boundary_type": tags.get("type") or tags.get("boundary"),
        "territory_note": "Boundary geometry and its effective date come from OpenHistoricalMap vector tiles.",
        "historical_name": tags.get("official_name:en") or tags.get("name:en"),
        "aliases": [value for value in (tags.get("alt_name:en"), tags.get("old_name:en"), tags.get("short_name:en")) if value],
        "administrative_seat": None,
        "head_of_state": None,
        "government": None,
        "subordinate_territories": None,
        "subordinate_territories_note": "Only date-qualified Wikidata P150 administrative subentities are listed. They are not confirmed vassals and the register may be incomplete.",
        "summary": tags.get("description:en") or "No verified English description is available for this boundary.",
        "summary_note": "Wikidata or boundary descriptions are general entity descriptions; a dated historical summary may not be available.",
        "summary_source_url": None,
        "summary_source_license": None,
        "summary_attribution": None,
        "historical_claims_note": "Capital, ruler, government and heraldry are displayed only when the Wikidata statement has date qualifiers matching the selected year.",
        "wikidata_id": qid,
        "emblem_url": None,
        "emblem_license_eligible": False,
        "emblem_status": "not_date_qualified",
        "emblem_license": None,
        "emblem_license_url": None,
        "emblem_attribution": None,
        "emblem_commons_url": None,
        "logo_url": None,
        "wikipedia_url": ("https://en.wikipedia.org/wiki/" + urllib.parse.quote(str(tags.get("wikipedia")).split(":", 1)[-1].replace(" ", "_")) if tags.get("wikipedia") else None),
        "source_reference_url": tags.get("source:url"),
        "wikidata_url": f"https://www.wikidata.org/wiki/{qid}" if qid else None,
        "ohm_url": f"https://www.openhistoricalmap.org/{relation.get('osm_type') or 'relation'}/{int(osm_id)}",
        "source": "OpenHistoricalMap (CC0 unless the individual feature specifies another licence)",
        "source_license": tags.get("license") or "CC0 default; verify feature-specific licence tags",
        "license_status": "default-cc0" if not feature_license else ("approved-open" if license_eligible else "unverified-or-restricted"),
        "license_eligible": license_eligible,
        "feature_license": feature_license,
        "license_source": license_source,
        "copyright_notice": copyright_notice or None,
        "source_tags": {key: tags[key] for key in ("wikidata", "wikipedia", "source", "source:name", "source:url", "license") if tags.get(key)},
    }
    if not license_eligible:
        result["status"] = "excluded"
        result["excluded_reason"] = "The feature-specific licence is non-commercial, proprietary or not verified as an approved open licence. No Wikidata metadata or heraldry was reused."
        result["references"] = [url for url in (result.get("ohm_url"), result.get("source_reference_url")) if isinstance(url, str) and url.startswith("https://")]
        stored = dict(result)
        stored["_cached_at"] = time.time()
        _atomic_json(cache_path, stored)
        return result
    provider_warnings: list[str] = []
    if qid:
        try:
            entity_payload = entity_fetcher(qid)
            entity = _entity_item(entity_payload, qid)
        except Exception as exc:
            stale = stale_cache(f"Wikidata temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
            if stale is not None:
                return stale
            entity = {}
            provider_warnings.append(f"Wikidata entity unavailable ({type(exc).__name__}); OpenHistoricalMap fields are shown without inferred metadata.")
        if not entity:
            provider_warnings.append("Wikidata did not return an entity for this boundary.")
        claims = entity.get("claims") or {}
        related_ids = []
        for prop in ("P36", "P35", "P122"):
            related_ids.extend(_qid_values(claims, prop, year, 4, require_date=True))
        subordinate_ids = _qid_values(claims, "P150", year, 20, require_date=True)
        emblem_values = _text_values(claims, "P94", year, require_date=True)
        try:
            emblem_check = commons_verifier(emblem_values[0]) if emblem_values and commons_verifier else ({"status": "verification_not_run", "license_eligible": False} if emblem_values else {"status": "not_date_qualified", "license_eligible": False})
        except Exception as exc:
            stale = stale_cache(f"Wikimedia Commons verification temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
            if stale is not None:
                return stale
            emblem_check = {"status": "verification_failed", "license_eligible": False}
            provider_warnings.append("Commons licence verification unavailable; no unverified emblem was displayed.")
        undated = False
        if not emblem_values:
            for prop in ("P94", "P41"):
                emblem_values = [value for statement in claims.get(prop, []) or []
                                 if statement.get("rank") != "deprecated"
                                 and not {"P580", "P582"} & set(statement.get("qualifiers") or {})
                                 for value in [(statement.get("mainsnak") or {}).get("datavalue", {}).get("value")]
                                 if isinstance(value, str)]
                if emblem_values:
                    undated = True
                    if commons_verifier:
                        try:
                            emblem_check = commons_verifier(emblem_values[0])
                        except Exception as exc:
                            stale = stale_cache(f"Wikimedia Commons verification temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
                            if stale is not None:
                                return stale
                            emblem_check = {"status": "verification_failed", "license_eligible": False}
                            provider_warnings.append("Commons licence verification unavailable; no unverified emblem was displayed.")
                    break
        related_ids.extend(subordinate_ids)
        try:
            labels_payload = labels_fetcher(list(dict.fromkeys(related_ids)))
        except Exception as exc:
            stale = stale_cache(f"Wikidata labels temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
            if stale is not None:
                return stale
            labels_payload = {}
            provider_warnings.append("Wikidata labels unavailable; linked entity identifiers were not converted into names.")
        label_for = lambda value: _label(labels_payload.get(value, {}))
        capitals = _qid_values(claims, "P36", year, 4, require_date=True)
        rulers = _qid_values(claims, "P35", year, 4, require_date=True)
        governments = _qid_values(claims, "P122", year, 4, require_date=True)
        wiki_title = (entity.get("sitelinks") or {}).get("enwiki", {}).get("title")
        wiki_summary = None
        if wiki_title and wikipedia_fetcher:
            try:
                wiki_summary = wikipedia_fetcher(wiki_title)
            except Exception:
                wiki_summary = None
        result.update({
            "status": "ok",
            "name": _label(entity) or result["name"],
            "name_language": "en" if _label(entity) or result["name_language"] == "en" else "source",
            "historical_name": _label(entity) or result["historical_name"],
            "aliases": list(dict.fromkeys(result["aliases"] + [entry.get("value") for entry in (entity.get("aliases") or {}).get("en", []) if entry.get("value")]))[:30],
            "administrative_seat": label_for(capitals[0]) if capitals else result["administrative_seat"],
            "head_of_state": label_for(rulers[0]) if rulers else result["head_of_state"],
            "government": label_for(governments[0]) if governments else result["government"],
            "subordinate_territories": [label for value in subordinate_ids if (label := label_for(value))] or result["subordinate_territories"],
            "summary": (wiki_summary or {}).get("extract") or _description(entity) or result["summary"],
            "summary_note": "Wikipedia lead extract (CC BY-SA 4.0); it is a short overview, not a complete year-specific history." if (wiki_summary or {}).get("extract") else result["summary_note"],
            "summary_source_url": (wiki_summary or {}).get("url"),
            "summary_source_license": (wiki_summary or {}).get("license"),
            "summary_attribution": (wiki_summary or {}).get("attribution") or ("Wikipedia contributors" if (wiki_summary or {}).get("extract") else None),
            "emblem_url": emblem_check.get("emblem_url") if emblem_check.get("status") == "verified" else None,
            "emblem_license_eligible": bool(emblem_check.get("license_eligible")),
            "emblem_status": emblem_check.get("status"),
            "emblem_license": emblem_check.get("license"),
            "emblem_license_url": emblem_check.get("license_url"),
            "emblem_attribution": emblem_check.get("attribution"),
            "emblem_commons_url": emblem_check.get("commons_url"),
            "emblem_reason": emblem_check.get("reason"),
            "logo_url": None,
            "heraldry_date_qualified": bool(emblem_values) and not undated,
            "historical_claims_note": result["historical_claims_note"] + (" The emblem or flag shown has no date on Wikidata and may belong to a different period." if undated and emblem_check.get("status") == "verified" else ""),
            "wikipedia_url": (
                (wiki_summary or {}).get("url") or ("https://en.wikipedia.org/wiki/" + urllib.parse.quote(wiki_title.replace(" ", "_")))
                if wiki_title else None
            ),
        })
    if provider_warnings:
        result["status"] = "partial"
        result["provider_warnings"] = list(dict.fromkeys(provider_warnings))
    result["references"] = [url for url in (result.get("ohm_url"), result.get("wikidata_url"), result.get("wikipedia_url"), result.get("source_reference_url"), result.get("emblem_commons_url"), result.get("emblem_license_url"), result.get("summary_source_url")) if isinstance(url, str) and url.startswith("https://")]
    result["cache_schema_version"] = CACHE_SCHEMA_VERSION
    stored = dict(result)
    stored["_cached_at"] = time.time()
    _atomic_json(cache_path, stored)
    return result


def load_wikidata_polity_details(
    qid: str,
    year: int,
    data_dir: Path | None = None,
    entity_fetcher: Callable[[str], dict[str, Any]] = fetch_wikidata_entity,
    labels_fetcher: Callable[[list[str]], dict[str, Any]] = fetch_wikidata_labels,
    commons_verifier: Callable[[str], dict[str, Any]] | None = verify_commons_emblem,
    wikipedia_fetcher: Callable[[str], dict[str, Any]] | None = fetch_wikipedia_summary,
) -> dict[str, Any]:
    """Resolve English, date-qualified details and licensed heraldry for a Cliopatria Wikidata-linked polity."""
    normalized_qid = _qid(qid)
    if not normalized_qid:
        raise ValueError("A valid Wikidata QID is required")
    year = int(year)
    if not -3000 <= year <= 2026:
        raise ValueError("Historical year must be between 3000 BCE and 2026 CE")
    directory = Path(data_dir or DATA_DIR).resolve()
    cache_path = directory / "empire" / f"wikidata-{normalized_qid}-{year}.json"
    cached = None
    try:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached.get("cache_schema_version") == 1 and time.time() - float(cached.get("_cached_at", 0)) < 86400:
            return {key: value for key, value in cached.items() if key != "_cached_at"}
    except (OSError, ValueError, TypeError):
        cached = None

    def stale_cache(reason: str) -> dict[str, Any] | None:
        if isinstance(cached, dict) and cached.get("cache_schema_version") == 1:
            value = {key: item for key, item in cached.items() if key != "_cached_at"}
            value.update(status="stale", provider_warning=reason)
            return value
        try:
            import empire_package
            packaged = empire_package.polity_details(directory, normalized_qid, year)
            if packaged:
                packaged["provider_warning"] = reason.replace("previously cached details were retained.", "the acquired offline Empire package was used.")
                return packaged
        except Exception:
            pass
        return None

    try:
        entity_payload = entity_fetcher(normalized_qid)
    except Exception as exc:
        stale = stale_cache(f"Wikidata temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
        if stale is not None:
            return stale
        raise
    entity = _entity_item(entity_payload, normalized_qid)
    if not entity:
        stale = stale_cache("Wikidata returned no entity; previously cached details were retained.")
        if stale is not None:
            return stale
        raise LookupError(f"Wikidata entity {normalized_qid} was not found")
    provider_warnings: list[str] = []
    claims = entity.get("claims") or {}
    capitals = _qid_values(claims, "P36", year, 4, require_date=True)
    rulers = _qid_values(claims, "P35", year, 4, require_date=True)
    governments = _qid_values(claims, "P122", year, 4, require_date=True)
    subordinate_ids = _qid_values(claims, "P150", year, 20, require_date=True)
    related_ids = list(dict.fromkeys(capitals + rulers + governments + subordinate_ids))
    try:
        labels_payload = labels_fetcher(related_ids) if related_ids else {}
    except Exception as exc:
        stale = stale_cache(f"Wikidata labels temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
        if stale is not None:
            return stale
        labels_payload = {}
        provider_warnings.append("Wikidata labels unavailable; linked identifiers could not be resolved to names.")
    label_for = lambda value: _label(labels_payload.get(value, {}))
    wiki_title = (entity.get("sitelinks") or {}).get("enwiki", {}).get("title")
    wiki_summary = None
    if wiki_title and wikipedia_fetcher:
        try:
            wiki_summary = wikipedia_fetcher(wiki_title)
        except Exception:
            wiki_summary = None

    emblem_filename = None
    emblem_type = None
    emblem_date_qualified = False
    for prop, kind in (("P94", "coat of arms"), ("P41", "flag")):
        values = _text_values(claims, prop, year, require_date=True)
        if values:
            emblem_filename, emblem_type, emblem_date_qualified = values[0], kind, True
            break
    if not emblem_filename:
        for prop, kind in (("P94", "coat of arms"), ("P41", "flag")):
            values = [
                value for statement in claims.get(prop, []) or []
                if statement.get("rank") != "deprecated"
                and not {"P580", "P582"} & set(statement.get("qualifiers") or {})
                for value in [(statement.get("mainsnak") or {}).get("datavalue", {}).get("value")]
                if isinstance(value, str)
            ]
            if values:
                emblem_filename, emblem_type = values[0], kind
                break
    emblem_check = {"status": "not_date_qualified", "license_eligible": False}
    if emblem_filename and commons_verifier:
        try:
            emblem_check = commons_verifier(emblem_filename)
        except Exception as exc:
            stale = stale_cache(f"Commons verification temporarily unavailable ({type(exc).__name__}); previously cached details were retained.")
            if stale is not None:
                return stale
            emblem_check = {"status": "verification_failed", "license_eligible": False, "reason": f"Commons verification failed: {type(exc).__name__}"}
            provider_warnings.append("Commons licence verification unavailable; no unverified emblem was displayed.")

    english_name = _label(entity)
    aliases = [entry.get("value") for entry in (entity.get("aliases") or {}).get("en", []) if entry.get("value")]
    summary = (wiki_summary or {}).get("extract") or _description(entity) or "No verified English description is available for this polity."
    result = {
        "status": "ok" if english_name else "partial",
        "qid": normalized_qid,
        "year": year,
        "name": english_name or normalized_qid,
        "name_language": "en" if english_name else "unavailable",
        "description": _description(entity),
        "aliases": list(dict.fromkeys(aliases))[:30],
        "administrative_seat": label_for(capitals[0]) if capitals else None,
        "head_of_state": label_for(rulers[0]) if rulers else None,
        "government": label_for(governments[0]) if governments else None,
        "subordinate_territories": [label for value in subordinate_ids if (label := label_for(value))] or None,
        "summary": summary,
        "summary_note": "English Wikipedia lead extract (CC BY-SA 4.0) or Wikidata English description; not a complete year-specific history.",
        "summary_source_url": (wiki_summary or {}).get("url"),
        "summary_source_license": (wiki_summary or {}).get("license"),
        "summary_attribution": (wiki_summary or {}).get("attribution") or ("Wikipedia contributors" if (wiki_summary or {}).get("extract") else None),
        "emblem_url": emblem_check.get("emblem_url") if emblem_check.get("status") == "verified" else None,
        "emblem_license_eligible": bool(emblem_check.get("license_eligible")),
        "emblem_status": emblem_check.get("status"),
        "emblem_type": emblem_type,
        "emblem_date_qualified": emblem_date_qualified,
        "emblem_license": emblem_check.get("license"),
        "emblem_license_url": emblem_check.get("license_url"),
        "emblem_attribution": emblem_check.get("attribution"),
        "emblem_commons_url": emblem_check.get("commons_url"),
        "emblem_reason": emblem_check.get("reason"),
        "historical_claims_note": "Capital, ruler, government and subordinate-territory claims are shown only when Wikidata statements have date qualifiers matching the selected year." + (" The emblem or flag has no date qualifiers and may not represent this historical period." if emblem_filename and not emblem_date_qualified and emblem_check.get("status") == "verified" else ""),
        "wikidata_url": f"https://www.wikidata.org/wiki/{normalized_qid}",
        "wikipedia_url": (wiki_summary or {}).get("url") or ("https://en.wikipedia.org/wiki/" + urllib.parse.quote(wiki_title.replace(" ", "_")) if wiki_title else None),
        "emblem_commons_url": emblem_check.get("commons_url"),
        "source": "Wikidata (CC0); English Wikipedia (CC BY-SA 4.0); Wikimedia Commons (per-file licence verification)",
        "cache_schema_version": 1,
    }
    if provider_warnings:
        result["status"] = "partial"
        result["provider_warnings"] = list(dict.fromkeys(provider_warnings))
    result["references"] = [url for url in (result.get("wikidata_url"), result.get("wikipedia_url"), result.get("emblem_commons_url"), result.get("emblem_license_url"), result.get("summary_source_url")) if isinstance(url, str) and url.startswith("https://")]
    stored = dict(result)
    stored["_cached_at"] = time.time()
    _atomic_json(cache_path, stored)
    return result


CLIOPATRIA_MANIFEST_PATH = netutil.APP_DIR / "assets" / "cliopatria-manifest.json"
CLIOPATRIA_SERVICE_URL = "https://services2.arcgis.com/wx8u046p68e0iGuj/arcgis/rest/services/Aligned_Cliopatria_v1_2_WGS84/FeatureServer/0"
CLIOPATRIA_SOURCE_RELEASE = "https://github.com/ucmerced-giscenter/cliopatria/releases/tag/v1.2-dev"
CLIOPATRIA_LICENSE = "CC BY 4.0"
CLIOPATRIA_ATTRIBUTION = "Aligned Cliopatria v1.2, GIS Center, UC Merced Library; source dataset Bennett et al. (2025)."
CLIOPATRIA_ACCURACY_NOTE = "Indicative historical polity boundaries, approximately 7 km at best; not suitable for cadastral, legal or territorial claims."


def cliopatria_available_years(manifest_path: Path | None = None) -> list[int]:
    """Return exact published snapshot years; snapshots are not interpolated."""
    path = Path(manifest_path or CLIOPATRIA_MANIFEST_PATH)
    payload = json.loads(path.read_text(encoding="utf-8"))
    years = sorted({
        int(item["year"]) for item in payload.get("years", [])
        if isinstance(item, dict) and isinstance(item.get("year"), int) and int(item["year"]) != 0
    })
    if not years:
        raise RuntimeError("Cliopatria manifest contains no usable historical snapshots.")
    return years


def nearest_cliopatria_year(year: int, manifest_path: Path | None = None) -> int:
    """Choose the nearest published snapshot without implying year-by-year geometry."""
    requested = int(year)
    if requested == 0 or not -3400 <= requested <= 2026:
        raise ValueError("The historical map timeline supports 3400 BCE through 2026 CE; the latest published Cliopatria snapshot is 2024 and year zero is not defined.")
    years = cliopatria_available_years(manifest_path)
    return min(years, key=lambda candidate: (abs(candidate - requested), abs(candidate), candidate))


def _normalise_cached_colours(result: dict[str, Any]) -> dict[str, Any]:
    """Caches written by 1.2.3.2 hold raw 0xRRGGBB values; fix on read, keep the file."""
    for feature in result.get("geojson", {}).get("features", []):
        properties = feature.get("properties") or {}
        properties["Color"] = normalise_colour(properties.get("Color"))
    return result


def _packaged_polities(requested_year: int, snapshot_year: int, bbox: tuple[float, ...],
                       data_dir: Path) -> dict[str, Any] | None:
    """Serve the viewport from the downloaded Empire package, if it holds this snapshot."""
    import empire_package  # imported here because empire_package imports this module
    stored = empire_package.read_year(data_dir, snapshot_year)
    if stored is None:
        return None

    def points(node: Any):
        if node and isinstance(node[0], (int, float)):
            yield node
        else:
            for child in node:
                yield from points(child)

    features = []
    for feature in stored:
        coordinates = list(points((feature.get("geometry") or {}).get("coordinates") or []))
        if not coordinates:
            continue
        xs, ys = [c[0] for c in coordinates], [c[1] for c in coordinates]
        if max(xs) < bbox[0] or min(xs) > bbox[2] or max(ys) < bbox[1] or min(ys) > bbox[3]:
            continue
        properties = dict(feature.get("properties") or {})
        properties.update({"Color": normalise_colour(properties.get("Color")), "snapshot_year": snapshot_year,
                           "requested_year": requested_year, "snapshot_offset_years": snapshot_year - requested_year,
                           "data_source": "Aligned Cliopatria v1.2", "data_license": CLIOPATRIA_LICENSE,
                           "data_release": CLIOPATRIA_SOURCE_RELEASE, "data_accuracy_note": CLIOPATRIA_ACCURACY_NOTE})
        features.append({**feature, "properties": properties})
    return {"status": "cached", "source": "Aligned Cliopatria v1.2", "source_version": "1.2",
            "source_release": CLIOPATRIA_SOURCE_RELEASE, "license": CLIOPATRIA_LICENSE,
            "attribution": CLIOPATRIA_ATTRIBUTION, "accuracy_note": CLIOPATRIA_ACCURACY_NOTE,
            "requested_year": requested_year, "snapshot_year": snapshot_year,
            "snapshot_offset_years": snapshot_year - requested_year, "bbox": list(bbox),
            "count": len(features), "geojson": {"type": "FeatureCollection", "features": features}}


def load_cliopatria_polities(
    year: int,
    bbox: tuple[float, float, float, float],
    data_dir: Path | None = None,
    requester: Callable[[str], dict[str, Any]] = _request_json,
    manifest_path: Path | None = None,
) -> dict[str, Any]:
    """Load a viewport from the nearest published CC BY 4.0 polity snapshot.

    A version-pinned local cache makes previously acquired viewport snapshots
    available offline. No geometry is interpolated between published snapshots.
    """
    requested_year = int(year)
    snapshot_year = nearest_cliopatria_year(requested_year, manifest_path)
    if not isinstance(bbox, (tuple, list)) or len(bbox) != 4:
        raise ValueError("A west, south, east, north viewport is required.")
    west, south, east, north = (float(value) for value in bbox)
    if not all(math.isfinite(value) for value in (west, south, east, north)):
        raise ValueError("Viewport coordinates must be finite numbers.")
    west, east = max(-180.0, west), min(180.0, east)
    south, north = max(-90.0, south), min(90.0, north)
    if east <= west or north <= south:
        raise ValueError("Viewport bounds are empty or reversed.")
    rounded_bbox = tuple(round(value, 3) for value in (west, south, east, north))
    offline = _packaged_polities(requested_year, snapshot_year, rounded_bbox, Path(data_dir or DATA_DIR).resolve())
    if offline:
        return offline
    cache_key = hashlib.sha256((str(snapshot_year) + "|" + ",".join(map(str, rounded_bbox))).encode()).hexdigest()[:24]
    directory = Path(data_dir or DATA_DIR).resolve() / "empire" / "cliopatria"
    cache_path = directory / f"{snapshot_year}-{cache_key}.json"
    cached = None
    try:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached.get("source_version") == "1.2" and isinstance(cached.get("geojson", {}).get("features"), list):
            if time.time() - cache_path.stat().st_mtime < 30 * 86400:
                cached["status"] = "cached"
                return _normalise_cached_colours(cached)
    except (OSError, ValueError, TypeError):
        cached = None

    params = urllib.parse.urlencode({
        "where": f"Year = {snapshot_year} AND Type = 'POLITY'",
        "geometry": ",".join(f"{value:.3f}" for value in rounded_bbox),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "OBJECTID,Year,Name,AreaSqKM,Color,Type,Wikipedia,Wikidata,SeshatID",
        "returnGeometry": "true",
        "outSR": "4326",
        "resultRecordCount": "1000",
        "maxAllowableOffset": "0.05",
        "f": "geojson",
    })
    url = CLIOPATRIA_SERVICE_URL + "/query?" + params
    try:
        payload = requester(url)
        features = payload.get("features") if isinstance(payload, dict) else None
        if not isinstance(features, list):
            raise RuntimeError(str((payload or {}).get("error") or "Cliopatria returned no GeoJSON feature list.")[:300])
        normalized = []
        for feature in features:
            if not isinstance(feature, dict) or not isinstance(feature.get("geometry"), dict):
                continue
            properties = dict(feature.get("properties") or {})
            if str(properties.get("Type") or "").upper() != "POLITY":
                continue
            properties.update({
                "Color": normalise_colour(properties.get("Color")),
                "snapshot_year": snapshot_year,
                "requested_year": requested_year,
                "snapshot_offset_years": snapshot_year - requested_year,
                "data_source": "Aligned Cliopatria v1.2",
                "data_license": CLIOPATRIA_LICENSE,
                "data_release": CLIOPATRIA_SOURCE_RELEASE,
                "data_accuracy_note": CLIOPATRIA_ACCURACY_NOTE,
            })
            normalized.append({**feature, "properties": properties})
        if not normalized and cached and isinstance(cached.get("geojson", {}).get("features"), list) and cached["geojson"]["features"]:
            cached["status"] = "stale"
            cached["warning"] = "The provider returned an empty viewport result; previously cached boundary features were preserved."
            return _normalise_cached_colours(cached)
        result = {
            "status": "live",
            "source": "Aligned Cliopatria v1.2",
            "source_version": "1.2",
            "source_release": CLIOPATRIA_SOURCE_RELEASE,
            "license": CLIOPATRIA_LICENSE,
            "attribution": CLIOPATRIA_ATTRIBUTION,
            "accuracy_note": CLIOPATRIA_ACCURACY_NOTE,
            "requested_year": requested_year,
            "snapshot_year": snapshot_year,
            "snapshot_offset_years": snapshot_year - requested_year,
            "bbox": list(rounded_bbox),
            "count": len(normalized),
            "geojson": {"type": "FeatureCollection", "features": normalized},
        }
        directory.mkdir(parents=True, exist_ok=True)
        _atomic_json(cache_path, result)
        return result
    except Exception:
        if isinstance(cached, dict):
            cached["status"] = "stale"
            cached["warning"] = "The live Cliopatria query was unavailable; a previously cached snapshot is being used."
            return _normalise_cached_colours(cached)
        raise


# --- 1.2.3.3: colour normalisation, dominant-polity timeline and polity styles ---

FALLBACK_POLITY_COLOUR = "#9da984"  # documented neutral fallback; never black


def normalise_colour(value: Any, fallback: str = FALLBACK_POLITY_COLOUR) -> str:
    """Return a CSS colour MapLibre accepts. Invalid or missing input gives the fallback."""
    if not isinstance(value, str):
        return fallback
    text = value.strip()
    match = re.fullmatch(r"(?:#|0[xX])([0-9a-fA-F]{6}|[0-9a-fA-F]{8})", text)
    if match:
        return "#" + match.group(1).lower()
    if re.fullmatch(r"#(?:[0-9a-fA-F]{3,4})", text):
        return text.lower()
    if re.fullmatch(r"(?:rgb|hsl)a?\([0-9.,%\s/+-]+\)", text):
        return text
    return fallback


def dominant_segments(rows: list[dict[str, Any]], first: int = -3000, last: int = 2026) -> list[dict[str, Any]]:
    """Largest documented area per published snapshot year (a dataset comparison only)."""
    best: dict[int, dict[str, Any]] = {}
    for row in rows:
        try:
            year, area = int(row["Year"]), float(row["AreaSqKM"])
        except (KeyError, TypeError, ValueError):
            continue
        if year and (year not in best or area > float(best[year]["AreaSqKM"])):
            best[year] = row
    years = sorted(best)
    segments = []
    for index, year in enumerate(years):
        following = years[index + 1] if index + 1 < len(years) else year + 1  # Never extrapolate the final snapshot into undocumented years.
        start, end = max(year, first), min(following - 1, last)
        if end < start:
            continue
        row = best[year]
        segments.append({
            "start": start, "end": end, "snapshot_year": year,
            "name": str(row.get("Name") or "Unnamed polity"),
            "area_sqkm": float(row["AreaSqKM"]),
            "colour": normalise_colour(row.get("Color")),
            # A long gap between published snapshots makes the interval approximate.
            "approximate": following - year > 50,
        })
    return segments


def load_cliopatria_timeline(data_dir: Path | None = None,
                             requester: Callable[[str], dict[str, Any]] = _request_json) -> dict[str, Any]:
    path = Path(data_dir or DATA_DIR).resolve() / "empire" / "cliopatria-timeline.json"
    cached = None
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        if time.time() - path.stat().st_mtime < 30 * 86400:
            return {**cached, "status": "cached"}
    except (OSError, ValueError):
        cached = None
    # 1.3: after a failure, do not ask the provider again until the delay has passed.
    failure = _TIMELINE_FAILURES.get(path)
    if failure and time.monotonic() < failure[0]:
        return _timeline_fallback(cached, failure[1], failure[0] - time.monotonic())

    def query(extra: dict[str, str]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for _page in range(20):
            params = urllib.parse.urlencode({**extra, "returnGeometry": "false",
                                             "resultOffset": str(len(rows)), "f": "json"})
            payload = requester(CLIOPATRIA_SERVICE_URL + "/query?" + params)
            features = payload.get("features")
            if not isinstance(features, list):
                raise RuntimeError(str(payload.get("error") or "Cliopatria returned no feature list.")[:300])
            rows += [item.get("attributes") or {} for item in features]
            if not features or not payload.get("exceededTransferLimit"):
                return rows
        raise RuntimeError("Cliopatria timeline query exceeded its page limit; refusing a partial timeline.")

    try:
        # The layer has far too many rows to page through: ask for the largest area
        # per snapshot year, then fetch only those polities.
        maxima = query({"where": "Type = 'POLITY'", "groupByFieldsForStatistics": "Year",
                        "orderByFields": "Year",
                        "outStatistics": json.dumps([{"statisticType": "max", "onStatisticField": "AreaSqKM",
                                                      "outStatisticFieldName": "MaxArea"}])})
        wanted = [(int(r["Year"]), float(r["MaxArea"])) for r in maxima
                  if r.get("Year") is not None and r.get("MaxArea") is not None]
        # ArcGIS Online answers an over-long GET URL with HTTP 404, so batch by URL length.
        def detail_params(clauses: list[str]) -> dict[str, str]:
            return {"where": f"Type = 'POLITY' AND ({' OR '.join(clauses)})", "outFields": "Year,Name,AreaSqKM,Color"}

        rows, batch = [], []
        for year, area in wanted:
            clause = f"(Year = {year} AND AreaSqKM >= {area - 1:.3f})"
            if batch and len(urllib.parse.urlencode(detail_params(batch + [clause]))) > 1600:
                rows += query(detail_params(batch))
                batch = []
            batch.append(clause)
        if batch:
            rows += query(detail_params(batch))
        result = {"status": "live", "source": "Aligned Cliopatria v1.2", "license": CLIOPATRIA_LICENSE,
                  "basis": "Largest documented polity area in each published snapshot.",
                  "segments": dominant_segments(rows)}
        if not result["segments"]:
            raise RuntimeError("Cliopatria returned no usable polity areas.")
        _atomic_json(path, result)
        _TIMELINE_FAILURES.pop(path, None)
        return result
    except Exception as exc:
        # A missing resource (404) is not a passing outage, so wait much longer.
        delay = 3600.0 if "HTTP 404" in str(exc) else 60.0
        reason = f"{type(exc).__name__}: {str(exc)[:240]}"
        _TIMELINE_FAILURES[path] = (time.monotonic() + delay, reason)
        return _timeline_fallback(cached, reason, delay)


_TIMELINE_FAILURES: dict[Path, tuple[float, str]] = {}


def _timeline_fallback(cached: dict[str, Any] | None, reason: str, delay: float) -> dict[str, Any]:
    if cached:
        return {**cached, "status": "stale", "reason": reason}
    return {"status": "unavailable", "segments": [], "reason": reason,
            "retry_after_seconds": max(1, int(delay)),
            "message": "Dominant-polity timeline unavailable from the Cliopatria service. "
                       "The year slider and historical map still work."}


def claim_at_year(claims: dict[str, Any], prop: str, year: int) -> Any:
    """Value of the statement whose recorded start (and any end) covers the year.

    A start date is required: an end-date-only or undated statement is not
    treated as evidence for an earlier period.
    """
    best: tuple[int, int, Any] | None = None
    for statement in claims.get(prop, []) or []:
        if statement.get("rank") == "deprecated":
            continue
        qualifiers = statement.get("qualifiers") or {}
        starts = [_year_from_time(q.get("datavalue", {}).get("value")) for q in qualifiers.get("P580") or []]
        ends = [_year_from_time(q.get("datavalue", {}).get("value")) for q in qualifiers.get("P582") or []]
        starts = [value for value in starts if value is not None]
        ends = [value for value in ends if value is not None]
        if not starts or min(starts) > year or (ends and max(ends) < year):
            continue
        value = (statement.get("mainsnak") or {}).get("datavalue", {}).get("value")
        candidate = (1 if statement.get("rank") == "preferred" else 0, min(starts), value)
        if value is not None and (best is None or candidate[:2] > best[:2]):
            best = candidate
    return best[2] if best else None


def fetch_wikidata_claims(qids: list[str], requester: Callable[[str], dict[str, Any]] = _request_json) -> dict[str, Any]:
    params = urllib.parse.urlencode({"action": "wbgetentities", "ids": "|".join(qids),
                                     "props": "labels|claims|sitelinks", "languages": "en", "format": "json"})
    entities = requester(WIKIDATA_API + "?" + params).get("entities")
    if not isinstance(entities, dict):
        raise RuntimeError("Wikidata returned no entity list.")
    return entities


def load_polity_styles(qids: list[str], year: int, data_dir: Path | None = None,
                       claims_fetcher: Callable[[list[str]], dict[str, Any]] = fetch_wikidata_claims,
                       commons_verifier: Callable[[str], dict[str, Any]] = verify_commons_emblem) -> dict[str, Any]:
    """Date-qualified flag, emblem and capital for up to 40 polities in one view."""
    wanted = list(dict.fromkeys(q for q in (_qid(item) for item in qids) if q))[:40]
    year = int(year)
    directory = Path(data_dir or DATA_DIR).resolve() / "empire" / "styles"

    warnings: list[str] = []

    def read(name: str, ttl: int, allow_stale: bool = False) -> Any:
        target = directory / name
        try:
            value = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(value, dict) and (allow_stale or time.time() - target.stat().st_mtime < ttl):
                return value
        except (OSError, ValueError, TypeError):
            pass
        return None

    def entities(ids: list[str]) -> dict[str, Any]:
        found = {q: read(f"entity-{q}.json", 30 * 86400) for q in ids}
        missing = [q for q, value in found.items() if value is None]
        for index in range(0, len(missing), 20):
            batch_ids = missing[index:index + 20]
            try:
                batch = claims_fetcher(batch_ids)
            except Exception as exc:
                warnings.append(f"Wikidata batch unavailable ({type(exc).__name__}); cached entity records were retained where available.")
                for q in batch_ids:
                    stale = read(f"entity-{q}.json", 30 * 86400, allow_stale=True)
                    if stale is not None:
                        found[q] = stale
                continue
            for q in batch_ids:
                item = batch.get(q)
                if item is None:
                    stale = read(f"entity-{q}.json", 30 * 86400, allow_stale=True)
                    if stale is not None:
                        found[q] = stale
                        warnings.append(f"Wikidata returned no entity for {q}; a previously cached record was retained.")
                    continue
                slim = {"labels": item.get("labels") or {},
                        "claims": {p: (item.get("claims") or {}).get(p, []) for p in ("P41", "P94", "P36", "P625")}}
                _atomic_json(directory / f"entity-{q}.json", slim)
                found[q] = slim
        return {q: value or {} for q, value in found.items()}

    def image(filename: Any) -> dict[str, Any] | None:
        if not isinstance(filename, str) or not filename:
            return None
        name = "commons-" + hashlib.sha256(filename.encode()).hexdigest()[:24] + ".json"
        checked = read(name, 30 * 86400)
        if checked is None:
            try:
                checked = commons_verifier(filename)
                if isinstance(checked, dict):
                    _atomic_json(directory / name, checked)
            except Exception as exc:
                checked = read(name, 30 * 86400, allow_stale=True)
                if checked is None:
                    warnings.append(f"Commons verification unavailable for one emblem ({type(exc).__name__}); no unverified image was used.")
                    return None
                warnings.append("A previously licence-verified Commons emblem was reused after a temporary provider failure.")
        if not checked.get("license_eligible"):
            return None
        return {key: checked.get(key) for key in ("emblem_url", "commons_url", "license", "license_url", "attribution")}

    polities = entities(wanted)
    capital_ids = {q: _qid(claim_at_year(polities[q].get("claims") or {}, "P36", year)) for q in wanted}
    capitals = entities(list(dict.fromkeys(value for value in capital_ids.values() if value)))
    result: dict[str, Any] = {}
    for q in wanted:
        claims = polities[q].get("claims") or {}
        capital = None
        capital_item = capitals.get(capital_ids[q]) if capital_ids[q] else None
        if capital_item:
            coordinate_claims = (capital_item.get("claims") or {}).get("P625", [])
            point = claim_at_year(capital_item.get("claims") or {}, "P625", year)
            coordinate_date_qualified = isinstance(point, dict) and "longitude" in point and "latitude" in point
            if not coordinate_date_qualified:
                # Keep a useful city marker where Wikidata has only a current point,
                # but disclose that the coordinate itself is not historically dated.
                point = next(((statement.get("mainsnak") or {}).get("datavalue", {}).get("value") or {}
                              for statement in coordinate_claims
                              if statement.get("rank") != "deprecated"
                              and isinstance((statement.get("mainsnak") or {}).get("datavalue", {}).get("value"), dict)
                              and "longitude" in (statement.get("mainsnak") or {}).get("datavalue", {}).get("value", {})
                              and "latitude" in (statement.get("mainsnak") or {}).get("datavalue", {}).get("value", {})), None)
            if isinstance(point, dict) and "longitude" in point and "latitude" in point:
                capital = {"qid": capital_ids[q], "name": _label(capital_item) or capital_ids[q],
                           "lon": point["longitude"], "lat": point["latitude"],
                           "coordinate_date_qualified": coordinate_date_qualified,
                           "coordinate_basis": "date-qualified Wikidata coordinate" if coordinate_date_qualified
                                               else "current Wikidata city coordinate; historical position not independently dated"}
        result[q] = {"name": _label(polities[q]), "flag": image(claim_at_year(claims, "P41", year)),
                     "emblem": image(claim_at_year(claims, "P94", year)), "capital": capital}
    return {"status": "partial" if warnings else "ok", "year": year, "polities": result,
            "warnings": list(dict.fromkeys(warnings))}
