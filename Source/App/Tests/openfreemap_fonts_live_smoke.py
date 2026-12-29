from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://tiles.openfreemap.org/fonts"
FONTS = ["Noto Sans Regular", "Noto Sans Bold"]
result = {"checked_at": datetime.now(timezone.utc).isoformat(), "provider": "OpenFreeMap glyphs", "checks": []}
for font in FONTS:
    url = f"{BASE}/{font.replace(' ', '%20')}/0-255.pbf"
    request = Request(url, headers={"User-Agent": "Context-1.2.1-live-font-smoke/1.0", "Accept": "application/x-protobuf,*/*"})
    try:
        with urlopen(request, timeout=20) as response:
            payload = response.read(1_000_001)
            if response.status != 200 or not payload or len(payload) > 1_000_000:
                raise RuntimeError(f"Unexpected glyph response: HTTP {response.status}, {len(payload)} bytes")
            result["checks"].append({"font": font, "url": url, "status": "passed", "http_status": response.status, "bytes": len(payload), "content_type": response.headers.get("Content-Type")})
    except Exception as exc:
        result["checks"].append({"font": font, "url": url, "status": "failed", "error": str(exc)})
result["status"] = "passed" if all(item["status"] == "passed" for item in result["checks"]) else "partial"
target = Path("Validation/openfreemap-fonts-live-smoke.json")
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
if result["status"] != "passed":
    raise SystemExit(1)
