"""Browser checks for the 1.3.1 counters, Events groups, interface zoom and logo toggle."""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[1]
PORT = 18931
DEFAULTS = ["conflict-records", "naval-assets", "space-stations", "satellites", "renewable-generation-kwh",
            "nonrenewable-generation-kwh", "electricity-consumption-kwh", "oil-reserves-barrels"]
IDS = "() => [...document.querySelectorAll('#dashboard-metrics [data-counter-id]')].map(n => n.dataset.counterId)"

with tempfile.TemporaryDirectory() as data_dir:
    server = subprocess.Popen([sys.executable, str(APP / "server.py")], cwd=APP, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,
                              env={**os.environ, "CONTEXT_PORT": str(PORT), "CONTEXT_DATA_DIR": data_dir})
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=2)
                break
            except OSError:
                time.sleep(0.5)
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch()
            page = browser.new_page(viewport={"width": 1600, "height": 1000})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
            page.wait_for_function(f"({IDS})().length === 8", timeout=60000)
            assert page.evaluate(IDS) == DEFAULTS

            page.evaluate("() => document.querySelector('[data-counter-id=\"satellites\"] .counter-actions button:last-child').click()")
            assert "satellites" not in page.evaluate(IDS)
            page.evaluate("() => document.querySelector('#operational-counter-add').click()")
            page.fill("#operational-counter-search", "earthquakes")
            page.click("#operational-counter-options .counter-option")
            assert page.evaluate(IDS)[-1] == "earthquakes"
            page.reload(wait_until="domcontentloaded")
            page.wait_for_function(f"({IDS})().includes('earthquakes')", timeout=60000)
            assert "satellites" not in page.evaluate(IDS), "counter configuration did not persist"

            options = page.eval_on_selector_all("#events-group-filter option", "nodes => nodes.map(n => n.value)")
            assert options == ["all", "terrestrial", "conflicts", "weather"], options

            nav = "() => document.querySelector('.nav-text').getBoundingClientRect().height"
            zoom = "v => { const s = document.querySelector('#ui-zoom-slider'); s.value = v; s.dispatchEvent(new Event('input')); }"
            before = page.evaluate(nav)
            page.evaluate(zoom, "125")
            assert page.evaluate(nav) > before * 1.15, "interface zoom did not enlarge the interface"
            assert page.evaluate("""() => { let z = 1; for (let n = document.querySelector('#maplibre-map'); n; n = n.parentElement)
                z *= Number(getComputedStyle(n).zoom || 1); return z; }""") == 1, "the map canvas must stay unscaled"
            page.evaluate(zoom, "100")

            state = "() => document.querySelector('#map-controls-collapse').getAttribute('aria-expanded')"
            first = page.evaluate(state)
            page.evaluate("() => document.querySelector('#map-controls-collapse').click()")
            assert page.evaluate(state) != first, "logo toggle did not change state"
            assert not errors, errors
            browser.close()
            print("1.3.1 interface checks passed")
    finally:
        server.terminate()
        server.wait(timeout=10)
