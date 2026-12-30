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
        "viewport": {"center": [50, 40], "zoom": 3.5, "year": 1500},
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
                        console_errors = []
                        style_warnings = []
                        failed_requests = []
                        tile_requests = []
                        direct_nominatim_requests = []
                        page.on("pageerror", lambda error: page_errors.append(str(error)))
                        page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
                        page.on("console", lambda message: style_warnings.append(message.text) if message.type == "warning" and "Expected value to be of type number, but found null instead" in message.text else None)
                        page.on("requestfailed", lambda request: failed_requests.append({"url":request.url,"error":request.failure}))
                        page.on("request", lambda request: tile_requests.append(request.url) if "vtiles.openhistoricalmap.org/maps/ohm_admin/" in request.url else None)
                        page.on("request", lambda request: direct_nominatim_requests.append(request.url) if "nominatim.openstreetmap.org" in request.url else None)
                        page.goto(BASE, wait_until="domcontentloaded", timeout=30000)
                        page.locator('[data-view="empire"]').click()
                        page.locator("#empire-map canvas").wait_for(state="attached", timeout=20000)
                        page.wait_for_function("window.__contextEmpireMap && window.__contextEmpireMap.isStyleLoaded()", timeout=20000)
                        page.evaluate("""() => {
                            const map = window.__contextEmpireMap;
                            map.jumpTo({center:[50,40], zoom:3.5});
                            const slider = document.querySelector('#empire-year');
                            slider.value = '1500';
                            slider.dispatchEvent(new Event('input', {bubbles:true}));
                        }""")
                        try:
                            page.wait_for_function("""() => {
                                const map = window.__contextEmpireMap;
                                if (!map || !map.isStyleLoaded() || !map.getLayer('empire-boundary-fill')) return false;
                                try { return map.isSourceLoaded('empire-boundaries') && map.queryRenderedFeatures({layers:['empire-boundary-fill']}).length > 0; }
                                catch (_) { return false; }
                            }""", timeout=45000)
                        except Exception as error:
                            diagnostics = page.evaluate("""() => {
                                const map=window.__contextEmpireMap;
                                if(!map)return {map:false,status:document.querySelector('#empire-map-status')?.textContent||''};
                                let sourceFeatures=[],rendered=[];
                                try{sourceFeatures=map.querySourceFeatures('empire-boundaries',{sourceLayer:'boundaries'});}catch(e){}
                                try{rendered=map.queryRenderedFeatures({layers:['empire-boundary-fill']});}catch(e){}
                                return {
                                  map:true,styleLoaded:map.isStyleLoaded(),sourceLoaded:map.isSourceLoaded('empire-boundaries'),
                                  sourceFeatureCount:sourceFeatures.length,renderedFeatureCount:rendered.length,
                                  sourceSamples:sourceFeatures.slice(0,12).map(f=>({id:f.id,osm_id:f.properties?.osm_id,name:f.properties?.name,start_decdate:f.properties?.start_decdate,end_decdate:f.properties?.end_decdate,border_type:f.properties?.border_type,admin_level:f.properties?.admin_level})),
                                  filter:map.getFilter('empire-boundary-fill'),
                                  registerStatus:document.querySelector('#empire-map-status')?.textContent||'',
                                  year:document.querySelector('#empire-year')?.value
                                };
                            }""")
                            raise AssertionError(f"Live Empire overlays did not render: {diagnostics}; tile_requests={tile_requests[:10]}; console_errors={console_errors[-10:]}; failed_requests={failed_requests[-10:]}; page_errors={page_errors[-10:]}") from error
                        selected_osm_id = page.evaluate("""() => {
                            const map=window.__contextEmpireMap;
                            const feature=map.queryRenderedFeatures({layers:['empire-boundary-fill']}).find(item=>Number.isFinite(Number(item.properties?.osm_id)));
                            return feature ? Math.abs(Number(feature.properties.osm_id)) : null;
                        }""")
                        if not selected_osm_id:
                            raise AssertionError("No selectable OHM relation ID was available for the BCE details check.")
                        bce_details = page.evaluate("""async osmId => {
                            const url='/api/empire/details?osm_id='+encodeURIComponent(osmId)+'&year=-91&name='+encodeURIComponent('BCE regression check');
                            const response=await fetch(url);
                            let body={};try{body=await response.json();}catch(_){}
                            return {http_status:response.status,status:body.status||null,year:body.year??null,error:body.error||null};
                        }""", selected_osm_id)
                        if bce_details["http_status"] == 400:
                            raise AssertionError(f"BCE details request was rejected as invalid: {bce_details}")
                        year_counts = {}
                        for year in ["-666", "-91", "1066", "1500", "1510", "1800", "1914", "1980", "1991"]:
                            page.locator("#empire-year").evaluate("(el, value) => { el.value=value; el.dispatchEvent(new Event('input',{bubbles:true})); }", year)
                            if year == "1500":
                                page.wait_for_function("""() => {
                                    const map=window.__contextEmpireMap;
                                    return map && map.isSourceLoaded('empire-boundaries') && map.queryRenderedFeatures({layers:['empire-boundary-fill']}).length > 0;
                                }""", timeout=45000)
                            else:
                                page.wait_for_timeout(900)
                            year_result = page.evaluate("""() => {
                                const map=window.__contextEmpireMap;
                                const features=map.queryRenderedFeatures({layers:['empire-boundary-fill']});
                                const ids=new Set(features.map(feature=>feature.properties?.osm_id??feature.id??JSON.stringify(feature.geometry)));
                                return {count:ids.size,raw_rendered_feature_count:features.length,year:document.querySelector('#empire-year')?.value,
                                  status:document.querySelector('#empire-map-status')?.textContent||''};
                            }""")
                            year_counts[year] = year_result
                        first = year_counts["1500"]
                        final = year_counts["1510"]
                        register_state = page.evaluate("window.__contextEmpireRegister || null")
                        register_loaded = bool(register_state and register_state.get("status") == "loaded" and register_state.get("count", 0) > 0)
                        if not register_loaded:
                            raise AssertionError(f"The sourced Empire relation register was not loaded by the application: {first['status']}")
                        if first["count"] <= 0:
                            raise AssertionError(f"No date-qualified Empire boundaries rendered for the known 1500 historical sample: {first}")
                        if final["count"] <= 0:
                            raise AssertionError(f"No date-qualified Empire boundaries rendered after timeline scrubbing to 1510: {final}")
                        required_years = ["-666", "-91", "1066", "1500", "1800", "1914", "1980", "1991"]
                        missing_years = {year: year_counts[year] for year in required_years if year_counts[year]["count"] <= 0}
                        if missing_years:
                            raise AssertionError(f"Expected dated OHM boundaries were not visible at one or more BCE/CE checkpoints: {missing_years}")
                        if style_warnings:
                            raise AssertionError(f"MapLibre style null-number warnings remain: {style_warnings[:5]}")
                        if direct_nominatim_requests:
                            raise AssertionError(f"Browser still calls Nominatim directly instead of the local proxy: {direct_nominatim_requests[:5]}")
                        if any("nominatim.openstreetmap.org" in error or "CORS policy" in error for error in console_errors):
                            raise AssertionError(f"Nominatim CORS errors remain in the browser: {console_errors[-10:]}")
                        page.locator("#empire-year").evaluate("(el) => { el.value='1500'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
                        page.wait_for_timeout(350)
                        if not tile_requests:
                            raise AssertionError("Empire map did not request a live OHM boundary vector tile.")
                        if page_errors:
                            raise AssertionError(f"Browser page errors: {page_errors[:5]}")
                        result.update({"status": "passed", "year_counts": year_counts, "initial_render": first, "after_timeline_scrub": final,
                                       "bce_details_api": bce_details, "tile_request_count": len(tile_requests), "page_errors": page_errors,
                                       "maplibre_null_filter_warnings": style_warnings, "direct_nominatim_requests": direct_nominatim_requests,
                                       "empire_register_loaded": register_loaded, "bulk_download_started": False})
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
