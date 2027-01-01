"""Download-size estimates from HEAD metadata. No dataset body is ever requested."""
from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

import netutil

_LOCK = threading.Lock()


def head_size(url: str) -> int | None:
    request = urllib.request.Request(url, method="HEAD", headers={
        "User-Agent": "Context/1.3 size-estimate", "Accept-Encoding": "identity"})
    with netutil.urlopen(request, timeout=15) as response:
        length = str(response.headers.get("Content-Length") or "").strip()
    # A missing or zero length says nothing about the dataset, so it is unknown.
    return int(length) if length.isdigit() and int(length) > 0 else None


def estimate(key: str, urls: list[str], data_dir: Path,
             head: Callable[[str], int | None] = head_size) -> dict[str, Any]:
    """Status is measured, unavailable or failed. A failure keeps the earlier measurement."""
    sources, errors = [], []
    for url in urls:
        try:
            sources.append({"url": url, "bytes": head(url)})
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {str(exc)[:120]}")
    if errors:
        result: dict[str, Any] = {"status": "failed", "reason": errors[0]}
    elif not sources or any(s["bytes"] is None for s in sources):
        result = {"status": "unavailable", "reason": "The source does not publish a size."}
    else:
        result = {"status": "measured", "bytes": sum(s["bytes"] for s in sources), "sources": sources,
                  "measured_at": time.time()}
    path = Path(data_dir) / "offline-size-estimates.json"
    with _LOCK:
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        if result["status"] == "measured":
            saved[key] = result
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(saved), encoding="utf-8")
        elif key in saved:
            result = {**saved[key], "stale": True, "reason": result["reason"]}
    return {"key": key, **result}


def load(data_dir: Path) -> dict[str, Any]:
    try:
        saved = json.loads((Path(data_dir) / "offline-size-estimates.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}
