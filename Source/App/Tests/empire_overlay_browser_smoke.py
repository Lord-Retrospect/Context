"""Live Chromium check that Empire OHM boundaries render for a dated viewport.

This is an external-provider browser smoke test, not a mock. It requests only
the vector tiles needed for one bounded viewport; it never starts bulk dataset
acquisition.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[1]
PORT = int(os.environ.get("CONTEXT_EMPIRE_BROWSER_PORT", "18787"))
BASE = f"http://127.0.0.1:{PORT}"


def wait_health(process: subprocess.Popen, timeout: float = 35) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Context server exited early with code {process.returncode}")
        try:
            with urllib.request.urlopen(BASE + "/api/health", timeout=2) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise TimeoutError("Context server health endpoint did not become ready")


def main() -> None:
    result = {
        "status": "failed",
        "bulk_download_started": False,
        "browser": "Chromium",
        "viewport": {"center": [50, 40], "zoom": 3.5, "year": 1980},
    }
    try:
        with tempfile.TemporaryDirectory(prefix="context-empire-live-") as data_dir:
            env = dict(os.environ)
            env.update({"CONTEXT_DATA_DIR": data_dir, "CONTEXT_PORT": str(PORT), "CONTEXT_HOST": "127.0.0.1"})
            process = subprocess.Popen([sys.executable, "server.py"], cwd=APP, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
            try:
                wait_health(process)
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
                    try:
                        page = browser.new_page(viewport={"width": 1440, "height": 1000})
                        page_errors = []
                        tile_requests = []
                        page.on("pageerror", lambda error: page_errors.append(str(error)))
                        page.on("request", lambda request: tile_requests.append(request.url) if "vtiles.openhistoricalmap.org/maps/ohm_admin/" in request.url else None)
                        page.goto(BASE, wait_until="domcontentloaded", timeout=30000)
                        page.locator('[data-view="empire"]').click()
                        page.locator("#empire-map canvas").wait_for(state="attached", timeout=20000)
                        page.wait_for_function("window.__contextEmpireMap && window.__contextEmpireMap.isStyleLoaded()", timeout=20000)
                        page.evaluate("""() => {
                            const map = window.__contextEmpireMap;
                            map.jumpTo({center:[50,40], zoom:3.5});
                            const slider = document.querySelector('#empire-year');
                            slider.value = '1980';
                            slider.dispatchEvent(new Event('input', {bubbles:true}));
                        }""")
                        page.wait_for_function("""() => {
                            const map = window.__contextEmpireMap;
                            if (!map || !map.isStyleLoaded() || !map.getLayer('empire-boundary-fill')) return false;
                            try { return map.isSourceLoaded('empire-boundaries') && map.queryRenderedFeatures({layers:['empire-boundary-fill']}).length > 0; }
                            catch (_) { return false; }
                        }""", timeout=45000)
                        first = page.evaluate("""() => {
                            const features = window.__contextEmpireMap.queryRenderedFeatures({layers:['empire-boundary-fill']});
                            const ids = new Set(features.map(feature => feature.properties?.osm_id ?? feature.id ?? JSON.stringify(feature.geometry)));
                            return {
                                count: ids.size,
                                raw_rendered_feature_count: features.length,
                                status: document.querySelector('#empire-map-status')?.textContent || '',
                                year: document.querySelector('#empire-year')?.value
                            };
                        }""")
                        for year in ["1991", "1066", "1500", "1980"]:
                            page.locator("#empire-year").evaluate("(el, value) => { el.value=value; el.dispatchEvent(new Event('input',{bubbles:true})); }", year)
                            page.wait_for_timeout(180)
                        page.wait_for_function("""() => {
                            const map = window.__contextEmpireMap;
                            if (!map || !map.isSourceLoaded('empire-boundaries') || document.querySelector('#empire-year')?.value !== '1980') return false;
                            try { return map.queryRenderedFeatures({layers:['empire-boundary-fill']}).length > 0; }
                            catch (_) { return false; }
                        }""", timeout=25000)
                        final = page.evaluate("""() => {
                            const features = window.__contextEmpireMap.queryRenderedFeatures({layers:['empire-boundary-fill']});
                            const ids = new Set(features.map(feature => feature.properties?.osm_id ?? feature.id ?? JSON.stringify(feature.geometry)));
                            return {
                                count: ids.size,
                                raw_rendered_feature_count: features.length,
                                status: document.querySelector('#empire-map-status')?.textContent || '',
                                year: document.querySelector('#empire-year')?.value
                            };
                        }""")
                        if not tile_requests:
                            raise AssertionError("Empire map did not request a live OHM boundary vector tile.")
                        if page_errors:
                            raise AssertionError(f"Browser page errors: {page_errors[:5]}")
                        result.update({"status": "passed", "initial_render": first, "after_timeline_scrub": final,
                                       "tile_request_count": len(tile_requests), "page_errors": page_errors,
                                       "bulk_download_started": False})
                        screenshot_dir = Path(os.environ.get("CONTEXT_SCREENSHOT_DIR", str(APP / "Validation")))
                        screenshot_dir.mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=str(screenshot_dir / "empire-overlay-browser-smoke.png"), full_page=True)
                    finally:
                        browser.close()
            finally:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    except Exception as exc:
        result.update({"status": "failed", "error": f"{type(exc).__name__}: {str(exc)[:800]}"})
    output = APP / "Validation" / "empire-overlay-browser-smoke.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if result["status"] != "passed":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
