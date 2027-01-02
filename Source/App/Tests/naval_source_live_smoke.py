from __future__ import annotations

import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Validation" / "naval-source-live-smoke.json"
SOURCES = [
    {"id": "us_naval_vessel_register", "url": "https://www.nvr.navy.mil/nvr/",
     "purpose": "Official public vessel-register page availability; no undocumented bulk endpoint is assumed."},
    {"id": "noaa_accessais", "url": "https://coast.noaa.gov/accessais/",
     "purpose": "Historical U.S. AIS catalogue availability; this check does not order or download AIS files."},
    {"id": "dvids_csg9_historical", "url": "https://www.dvidshub.net/news/printable/181972",
     "purpose": "Historical public-affairs source used for the dated CSG 9 membership example."},
    {"id": "copernicus_future_research", "url": "https://dataspace.copernicus.eu/browser/",
     "purpose": "Future research reference only; not an application acquisition dependency."},
]


def check(source: dict) -> dict:
    started = time.monotonic()
    method = "HEAD"
    request = Request(source["url"], headers={"User-Agent": "Context/1.3.1 public-source availability check"}, method=method)
    try:
        try:
            response = urlopen(request, timeout=20)
        except HTTPError as exc:
            if exc.code not in (403, 405, 501):
                raise
            method = "GET-range"
            request = Request(source["url"], headers={"User-Agent": "Context/1.3.1 public-source availability check",
                                                      "Range": "bytes=0-0"})
            response = urlopen(request, timeout=20)
        with response:
            if method == "GET-range":
                response.read(1)
            status = int(response.status)
            return {"id": source["id"], "url": source["url"], "purpose": source["purpose"],
                    "method": method, "http_status": status, "available": 200 <= status < 400,
                    "final_url": response.geturl(), "content_type": response.headers.get("Content-Type"),
                    "content_length": response.headers.get("Content-Length"),
                    "elapsed_ms": round((time.monotonic() - started) * 1000)}
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        return {"id": source["id"], "url": source["url"], "purpose": source["purpose"],
                "method": method, "available": False, "error": str(exc),
                "elapsed_ms": round((time.monotonic() - started) * 1000)}


def main() -> int:
    results = [check(source) for source in SOURCES]
    report = {"version": "1.3.1", "status": "passed" if all(item["available"] for item in results) else "warning",
              "scope": "HTTP availability only; no dataset files downloaded; no accounts, keys or paid services used.",
              "sources": results}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
