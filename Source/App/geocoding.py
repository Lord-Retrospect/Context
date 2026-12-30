"""Policy-compliant, cached local proxy for user-triggered Nominatim lookups."""
from __future__ import annotations

import copy
import json
import os
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

DEFAULT_BASE_URL = "https://nominatim.openstreetmap.org"
BASE_URL = os.environ.get("CONTEXT_NOMINATIM_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
USER_AGENT = os.environ.get(
    "CONTEXT_NOMINATIM_USER_AGENT",
    "Context/1.2.3.1 (+https://github.com/Lord-Retrospect/Context)",
)
MIN_REQUEST_INTERVAL_SECONDS = 1.0
CACHE_TTL_SECONDS = 30 * 24 * 60 * 60
DATA_DIR = Path(os.environ.get("CONTEXT_DATA_DIR", Path(__file__).resolve().parent / "data")).resolve()
CACHE_PATH = DATA_DIR / "nominatim-cache.json"
_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_LOADED = False
_LOCK = threading.Lock()
_LAST_REQUEST_MONOTONIC: float | None = None


def clear_cache() -> None:
    """Reset in-memory state for tests; do not delete the user's persistent cache."""
    global _LAST_REQUEST_MONOTONIC, _CACHE_LOADED
    with _LOCK:
        _CACHE.clear()
        _CACHE_LOADED = False
        _LAST_REQUEST_MONOTONIC = None


def _ensure_cache_loaded() -> None:
    global _CACHE_LOADED
    if _CACHE_LOADED:
        return
    try:
        payload = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        for key, item in (payload.get("entries") or {}).items():
            if not isinstance(item, dict) or not isinstance(item.get("stored_at"), (int, float)):
                continue
            if time.time() - float(item["stored_at"]) >= CACHE_TTL_SECONDS:
                continue
            _CACHE[str(key)] = (float(item["stored_at"]), item.get("payload"))
    except (OSError, ValueError, TypeError):
        pass
    _CACHE_LOADED = True


def _persist_cache() -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "context-nominatim-cache",
        "version": 1,
        "entries": {
            key: {"stored_at": stored_at, "payload": value}
            for key, (stored_at, value) in _CACHE.items()
        },
    }
    temporary = CACHE_PATH.with_name(CACHE_PATH.name + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(temporary, CACHE_PATH)


def _request_json(
    endpoint: str,
    params: dict[str, str],
    *,
    opener: Callable[..., Any] | None = None,
    clock: Callable[[], float] | None = None,
    sleeper: Callable[[float], None] | None = None,
    wall_clock: Callable[[], float] | None = None,
) -> Any:
    global _LAST_REQUEST_MONOTONIC
    normalized = tuple(sorted((str(key), str(value)) for key, value in params.items()))
    cache_key = json.dumps([endpoint, normalized], ensure_ascii=False, separators=(",", ":"))
    now_wall = (wall_clock or time.time)()
    with _LOCK:
        _ensure_cache_loaded()
        cached = _CACHE.get(cache_key)
        if cached and now_wall - cached[0] < CACHE_TTL_SECONDS:
            return copy.deepcopy(cached[1])

        monotonic = clock or time.monotonic
        pause = sleeper or time.sleep
        current = monotonic()
        if _LAST_REQUEST_MONOTONIC is not None:
            delay = MIN_REQUEST_INTERVAL_SECONDS - (current - _LAST_REQUEST_MONOTONIC)
            if delay > 0:
                pause(delay)
        request_started = monotonic()
        _LAST_REQUEST_MONOTONIC = request_started

        url = BASE_URL + endpoint + "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            url,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        fetch = opener or urllib.request.urlopen
        with fetch(request, timeout=12) as response:
            raw = response.read()
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, (dict, list)):
            raise ValueError("Nominatim returned an unexpected JSON value.")
        _CACHE[cache_key] = (now_wall, payload)
        if len(_CACHE) > 4096:
            oldest = min(_CACHE, key=lambda key: _CACHE[key][0])
            _CACHE.pop(oldest, None)
        try:
            _persist_cache()
        except OSError:
            # A read-only or full data directory must not make geocoding unavailable.
            pass
        return copy.deepcopy(payload)


def reverse_lookup(
    latitude: float,
    longitude: float,
    zoom: int = 10,
    **test_options: Any,
) -> dict[str, Any]:
    lat, lon = float(latitude), float(longitude)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude or longitude is outside the valid geographic range.")
    zoom_value = max(3, min(18, int(zoom)))
    result = _request_json(
        "/reverse",
        {
            "format": "jsonv2",
            "lat": f"{lat:.5f}",
            "lon": f"{lon:.5f}",
            "zoom": str(zoom_value),
            "addressdetails": "1",
        },
        **test_options,
    )
    if not isinstance(result, dict):
        raise ValueError("Nominatim reverse lookup did not return an object.")
    result.setdefault("attribution", "© OpenStreetMap contributors")
    return result


def search_address(query: str, **test_options: Any) -> list[dict[str, Any]]:
    address = " ".join(str(query or "").split())
    if not address or len(address) > 200:
        raise ValueError("Enter an address between 1 and 200 characters.")
    result = _request_json(
        "/search",
        {
            "format": "jsonv2",
            "q": address,
            "limit": "1",
            "addressdetails": "1",
        },
        **test_options,
    )
    if not isinstance(result, list):
        raise ValueError("Nominatim address search did not return a result list.")
    return result[:1]
