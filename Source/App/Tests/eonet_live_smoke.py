from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server

result = {"checked_at": server.utc_now(), "provider": "NASA EONET", "url": "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=1"}
try:
    payload = server.load_natural_events()
    result.update({"status": "live", "returned_events": payload.get("count", 0), "point_count": payload.get("point_count", 0), "polygon_count": payload.get("polygon_count", 0)})
except Exception as exc:
    result.update({"status": "unavailable", "error": str(exc), "tls_verification_enabled": True})
validation = ROOT / "Validation"
validation.mkdir(parents=True, exist_ok=True)
(validation / "eonet-live-smoke.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
if result["status"] != "live":
    raise SystemExit(1)
