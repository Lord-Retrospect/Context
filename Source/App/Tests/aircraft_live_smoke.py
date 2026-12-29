#!/usr/bin/env python3
"""Live, no-key ADS-B.lol API smoke test. A registration 404 means no current observation, not invalid registration."""
import json
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from pathlib import Path

BASE = "https://api.adsb.lol"
HEADERS = {"User-Agent": "Context-1.2.1-live-provider-smoke/1.0", "Accept": "application/json"}


def request_json(url):
    request = Request(url, headers=HEADERS)
    try:
        with urlopen(request, timeout=25) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(body) if body else {}
        except json.JSONDecodeError:
            payload = {"message": body[:300]}
        return exc.code, payload


def main():
    timestamp = datetime.now(timezone.utc).isoformat()
    point_url = f"{BASE}/v2/point/51.5/-0.1/250"
    status, point = request_json(point_url)
    if status != 200:
        raise SystemExit(f"ADS-B.lol point smoke failed: HTTP {status}; payload={point}")
    aircraft = point.get("ac") or []
    checks = [{"timestamp_utc": timestamp, "test": "general-point", "url": point_url,
               "http_status": status, "returned_aircraft": len(aircraft),
               "provider_timestamp": point.get("now"), "query_center": "51.5,-0.1", "radius_nm": 250, "result": "response received"}]

    florida_url = f"{BASE}/v2/point/28.5383/-81.3792/250"
    florida_status, florida = request_json(florida_url)
    if florida_status != 200:
        raise SystemExit(f"ADS-B.lol Florida point smoke failed: HTTP {florida_status}; payload={florida}")
    florida_aircraft = florida.get("ac") or []
    checks.append({"timestamp_utc": timestamp, "test": "Florida-point", "url": florida_url,
                   "http_status": florida_status, "returned_aircraft": len(florida_aircraft),
                   "provider_timestamp": florida.get("now"), "query_center": "28.5383,-81.3792",
                   "radius_nm": 250, "sample_registrations": [str(item.get("r") or "") for item in florida_aircraft[:5]],
                   "result": "response received; raw provider count is before Context military/unknown filtering"})

    registration = next((str(item.get("r") or "").strip().upper() for item in aircraft if str(item.get("r") or "").strip()), "G-KELS")
    registration_url = f"{BASE}/v2/reg/{registration}"
    reg_status, reg = request_json(registration_url)
    if reg_status not in (200, 404):
        raise SystemExit(f"ADS-B.lol registration smoke failed: HTTP {reg_status}; payload={reg}")
    reg_items = reg.get("ac") or []
    result = "live observation returned" if reg_status == 200 and reg_items else "no current live observation (not a registry validation)"
    checks.append({"timestamp_utc": timestamp, "test": "exact-registration", "url": registration_url,
                   "http_status": reg_status, "registration": registration,
                   "returned_aircraft": len(reg_items), "result": result})
    evidence = {"status": "passed", "provider": BASE, "checks": checks, "bulk_download_started": False}
    path = Path("Validation/aircraft-live-smoke.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
