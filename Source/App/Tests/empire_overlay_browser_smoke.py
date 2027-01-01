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
                        # The live OHM viewport is source-dependent. Test its real 1500/1510
                        # rendering separately from the deterministic date-filter regression.
                        live_year_counts = {}
                        for year in ["-1162", "-666", "-91", "1066", "1342", "1500", "1510", "1800", "1914", "1980", "1991", "2000", "2010", "2020", "2026"]:
                            page.locator("#empire-year").evaluate("(el, value) => { el.value=value; el.dispatchEvent(new Event('input',{bubbles:true})); }", year)
                            page.wait_for_timeout(1100)
                            live_year_counts[year] = page.evaluate("""() => {
                                const map=window.__contextEmpireMap;
                                const features=map.queryRenderedFeatures({layers:['empire-boundary-fill']});
                                const ids=new Set(features.map(feature=>feature.properties?.osm_id??feature.id??JSON.stringify(feature.geometry)));
                                return {count:ids.size,raw_rendered_feature_count:features.length,year:document.querySelector('#empire-year')?.value,
                                  status:document.querySelector('#empire-map-status')?.textContent||''};
                            }""")
                        page.locator("#empire-year").evaluate("(el) => { el.value='-666'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
                        try:
                            page.wait_for_function("""() => {
                                const map=window.__contextEmpireMap;
                                return map && map.queryRenderedFeatures({layers:['empire-cliopatria-fill']}).length > 0
                                    && window.__contextCliopatriaFallback?.status && window.__contextCliopatriaFallback.status !== 'unavailable';
                            }""", timeout=25000)
                        except Exception as error:
                            diagnostics = page.evaluate("""() => {
                                const map=window.__contextEmpireMap;
                                let sourceFeatures=[],rendered=[];
                                try{sourceFeatures=map?.querySourceFeatures('empire-cliopatria-boundaries')||[];}catch(e){}
                                try{rendered=map?.queryRenderedFeatures({layers:['empire-cliopatria-fill']})||[];}catch(e){}
                                return {year:document.querySelector('#empire-year')?.value,
                                  fallback:window.__contextCliopatriaFallback||null,
                                  sourceLoaded:map?.isSourceLoaded('empire-cliopatria-boundaries')||false,
                                  sourceFeatureCount:sourceFeatures.length,renderedFeatureCount:rendered.length,
                                  layerPresent:!!map?.getLayer('empire-cliopatria-fill'),
                                  status:document.querySelector('#empire-map-status')?.textContent||''};
                            }""")
                            raise AssertionError(f"Cliopatria fallback did not render after the BCE date request: {diagnostics}; failed_requests={failed_requests[-10:]}; console_errors={console_errors[-10:]}") from error
                        cliopatria_fallback = page.evaluate("""() => {
                            const map=window.__contextEmpireMap;
                            const features=map.queryRenderedFeatures({layers:['empire-cliopatria-fill']});
                            const names=[...new Set(features.map(feature=>feature.properties?.Name).filter(Boolean))];
                            return {...(window.__contextCliopatriaFallback||{}),rendered_feature_count:features.length,names:names.slice(0,12)};
                        }""")
                        if cliopatria_fallback.get("rendered_feature_count",0) <= 0 or cliopatria_fallback.get("snapshot_year") != -675:
                            raise AssertionError(f"666 BCE should use the nearest published -675 BCE Cliopatria snapshot when OHM has no boundary polygons: {cliopatria_fallback}")
                        first = live_year_counts["1500"]
                        final = live_year_counts["1510"]

                        # A small deterministic fixture exercises the same live application
                        # filter expression at every requested BCE/CE checkpoint. It does not
                        # claim that OHM has complete real-world coverage for every period.
                        fixture_features = []
                        fixture_ranges = {
                            "-1162": (-1200, -1100), "-666": (-900, -600), "-91": (-300, 100), "1066": (1000, 1100),
                            "1342": (1300, 1400), "1500": (1450, 1505), "1510": (1506, 1600), "1800": (1750, 1850),
                            "1914": (1900, 1950), "1980": (1950, 1989), "1991": (1990, 1999),
                            "2000": (2000, 2005), "2010": (2006, 2015), "2020": (2016, 2020), "2026": (2026, 2026)
                        }
                        for index, (year, (start_year, end_year)) in enumerate(fixture_ranges.items()):
                            fixture_features.append({
                                "type": "Feature",
                                "properties": {
                                    "osm_id": -(900000 + index), "name": "Dated filter test fixture",
                                    "admin_level": "1", "border_type": "empire",
                                    "start_decdate": start_year, "end_decdate": end_year
                                },
                                "geometry": {"type": "Polygon", "coordinates": [[
                                    [45, 35], [55, 35], [55, 45], [45, 45], [45, 35]
                                ]]}
                            })
                        fixture_setup = page.evaluate("""features => {
                            const map=window.__contextEmpireMap;
                            if(!map.getSource('empire-date-regression-fixtures'))
                                map.addSource('empire-date-regression-fixtures',{type:'geojson',data:{type:'FeatureCollection',features}});
                            else map.getSource('empire-date-regression-fixtures').setData({type:'FeatureCollection',features});
                            const filter=map.getFilter('empire-boundary-fill');
                            if(!map.getLayer('empire-date-regression-fixture-fill'))
                                map.addLayer({id:'empire-date-regression-fixture-fill',type:'fill',source:'empire-date-regression-fixtures',
                                    filter,paint:{'fill-color':'#f1c75b','fill-opacity':0.35,'fill-outline-color':'#fff0a0'}});
                            return {filter:map.getFilter('empire-boundary-fill'),sourceLoaded:map.isSourceLoaded('empire-date-regression-fixtures')};
                        }""", fixture_features)
                        year_counts = {}
                        for year in fixture_ranges:
                            page.locator("#empire-year").evaluate("(el, value) => { el.value=value; el.dispatchEvent(new Event('input',{bubbles:true})); }", year)
                            page.wait_for_timeout(650)
                            year_result = page.evaluate("""async () => {
                                const map=window.__contextEmpireMap;
                                const filter=map.getFilter('empire-boundary-fill');
                                map.setFilter('empire-date-regression-fixture-fill',filter);
                                await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                                const features=map.queryRenderedFeatures({layers:['empire-date-regression-fixture-fill']});
                                const ids=new Set(features.map(feature=>feature.properties?.osm_id??feature.id??JSON.stringify(feature.geometry)));
                                return {count:ids.size,raw_rendered_feature_count:features.length,year:document.querySelector('#empire-year')?.value,
                                  filter:filter,status:document.querySelector('#empire-map-status')?.textContent||''};
                            }""")
                            year_counts[year] = year_result
                        missing_years = {year: year_counts[year] for year in fixture_ranges if year_counts[year]["count"] != 1}
                        if missing_years:
                            raise AssertionError(f"Application date filter did not select exactly one dated fixture at each BCE/CE checkpoint: {missing_years}")
                        # Restore a real-source year for the rest of the live smoke assertions.
                        page.locator("#empire-year").evaluate("(el) => { el.value='1500'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
                        page.wait_for_timeout(900)
                        page.evaluate("""() => {
                            const map=window.__contextEmpireMap;
                            if(map.getLayer('empire-date-regression-fixture-fill'))map.removeLayer('empire-date-regression-fixture-fill');
                            if(map.getSource('empire-date-regression-fixtures'))map.removeSource('empire-date-regression-fixtures');
                        }""")
                        first = live_year_counts["1500"]
                        final = live_year_counts["1510"]
                        live_coverage_gaps = {
                            year: live_year_counts[year]
                            for year in ["-91", "1066", "1500", "1510", "1800", "1914", "1980", "1991"]
                            if live_year_counts[year]["count"] <= 0
                        }
                        register_state = page.evaluate("window.__contextEmpireRegister || null")
                        register_loaded = bool(register_state and register_state.get("status") == "loaded" and register_state.get("count", 0) > 0)
                        if not register_loaded:
                            raise AssertionError(f"The sourced Empire relation register was not loaded by the application: {first['status']}")
                        if first["count"] <= 0:
                            raise AssertionError(f"No date-qualified Empire boundaries rendered for the known 1500 historical sample: {first}")
                        if final["count"] <= 0:
                            raise AssertionError(f"No date-qualified Empire boundaries rendered after timeline scrubbing to 1510: {final}")
                        if first["count"] <= 0:
                            raise AssertionError(f"No live date-qualified OHM boundaries rendered for the known 1500 historical sample: {first}")
                        if final["count"] <= 0:
                            raise AssertionError(f"No live date-qualified OHM boundaries rendered after timeline scrubbing to 1510: {final}")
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
                        result.update({"status": "passed", "year_counts": year_counts, "fixture_year_counts": year_counts,
                                       "live_year_counts": live_year_counts, "live_coverage_gaps": live_coverage_gaps, "cliopatria_fallback": cliopatria_fallback,
                                       "initial_render": first, "after_timeline_scrub": final,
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
