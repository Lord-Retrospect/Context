"""Live Chromium check that Empire OHM boundaries render for a dated viewport.

This is an external-provider browser smoke test, not a mock. It downloads only
the vector tiles requested for one bounded viewport; it never starts global
or regional bulk dataset acquisition.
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
    result = {"status": "failed", "bulk_download_started": False, "viewport": {"center": [50, 40], "zoom": 3.5, "year": 1980}}
    with tempfile.TemporaryDirectory(prefix="context-empire-live-") as data_dir:
        env = dict(os.environ)
        env.update({"CONTEXT_DATA_DIR": data_dir, "CONTEXT_PORT": str(PORT), "CONTEXT_HOST": "127.0.0.1"})
        process = subprocess.Popen([sys.executable, "server.py"], cwd=APP, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            wait_health(process)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page_errors = []
                console_errors = []
                page.on("pageerror", lambda error: page_errors.append(str(error)))
                page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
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
                first = page.evaluate("""() => ({
                    count: window.__contextEmpireMap.queryRenderedFeatures({layers:['empire-boundary-fill']}).length,
                    status: document.querySelector('#empire-map-status')?.textContent || '',
                    year: document.querySelector('#empire-year')?.value
                })""")
                for year in ["1991", "1066", "1500", "1980"]:
                    page.locator("#empire-year").evaluate("(el, value) => { el.value=value; el.dispatchEvent(new Event('input',{bubbles:true})); }", year)
                    page.wait_for_timeout(180)
                page.wait_for_function("""() => {
                    const map = window.__contextEmpireMap;
                    return map && map.isSourceLoaded('empire-boundaries') && document.querySelector('#empire-year')?.value === '1980';
                }""", timeout=20000)
                final = page.evaluate("""() => ({
                    count: window.__contextEmpireMap.queryRenderedFeatures({layers:['empire-boundary-fill']}).length,
                    status: document.querySelector('#empire-map-status')?.textContent || '',
                    year: document.querySelector('#empire-year')?.value
                })""")
                if final["count"] < 1:
                    raise AssertionError(f"Empire boundaries disappeared after timeline movement: {final}")
                if page_errors:
                    raise AssertionError(f"Browser page errors: {page_errors[:5]}")
                result.update({"status": "passed", "initial_render": first, "after_timeline_scrub": final,
                               "console_errors": console_errors[:10], "page_errors": page_errors,
                               "browser": "Chromium", "bulk_download_started": False})
                browser.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
    output = APP / "Validation" / "empire-overlay-browser-smoke.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
