from pathlib import Path
import json, os, subprocess, time, urllib.request, urllib.error, socket, shutil, sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = 18789
BASE = f"http://127.0.0.1:{PORT}"
env = os.environ.copy()
env["CONTEXT_HOST"] = "127.0.0.1"
env["CONTEXT_PORT"] = str(PORT)
server = subprocess.Popen([sys.executable, "-u", "server.py"], cwd=ROOT, env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
browser = None
try:
    health = None
    for _ in range(40):
        try:
            with urllib.request.urlopen(BASE + "/api/health", timeout=1) as response:
                health = json.loads(response.read())
            break
        except Exception:
            time.sleep(0.25)
    assert health and health.get("version") == "1.1.1", f"server health/version mismatch: {health}"

    with sync_playwright() as p:
        launch_options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=swiftshader", "--enable-unsafe-swiftshader"]}
        if os.environ.get("CONTEXT_BROWSER_CHANNEL", "").lower() == "msedge":
            launch_options["channel"] = "msedge"
        browser = p.chromium.launch(**launch_options)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.add_init_script("""(() => {
          window.__contextEarlyErrors = [];
          window.addEventListener('error', event => window.__contextEarlyErrors.push({
            message: event.message, filename: event.filename, line: event.lineno, column: event.colno,
            stack: event.error?.stack || null
          }));
          window.addEventListener('unhandledrejection', event => window.__contextEarlyErrors.push({
            message: String(event.reason?.message || event.reason),
            stack: event.reason?.stack || null
          }));
        })();""")
        errors = []
        console_messages = []
        failed_requests = []
        style_routes = []
        runtime_exceptions = []
        cdp = page.context.new_cdp_session(page)
        cdp.send("Runtime.enable")
        cdp.on("Runtime.exceptionThrown", lambda event: runtime_exceptions.append(event.get("exceptionDetails", {})))
        page.on("pageerror", lambda e: errors.append({"message": str(e), "stack": getattr(e, "stack", None)}))
        page.on("console", lambda msg: console_messages.append({"type": msg.type, "text": msg.text}))
        page.on("requestfailed", lambda req: failed_requests.append({"url": req.url, "failure": req.failure}))

        fixture_style = {
            "version": 8, "name": "Context 1.1.1 browser fixture",
            "sources": {"fixture": {"type": "geojson", "data": {
                "type": "FeatureCollection", "features": [{
                    "type": "Feature", "properties": {"name": "Fixture"},
                    "geometry": {"type": "Point", "coordinates": [25, 5]}
                }]
            }}},
            "layers": [
                {"id": "background", "type": "background", "paint": {"background-color": "#10140f"}},
                {"id": "fixture-label", "type": "symbol", "source": "fixture",
                 "layout": {"text-field": ["get", "name"], "text-size": 12}}
            ]
        }
        page.route("https://tiles.openfreemap.org/styles/**",
                   lambda route: (style_routes.append(route.request.url), route.fulfill(status=200, content_type="application/json", body=json.dumps(fixture_style))))
        page.goto(BASE, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_function("window.__contextMap && window.__contextMap.isStyleLoaded()", timeout=30000)
        except Exception:
            diagnostic = page.evaluate("""() => { const m=window.__contextMap; const el=document.querySelector('#map-stage'); return {mapExists:!!m,styleLoaded:m?.isStyleLoaded?.()||false,loaded:m?.loaded?.()||false,style:m?.getStyle?.()?.name||null,styleLayers:m?.getStyle?.()?.layers?.length||0,container:el?{width:el.clientWidth,height:el.clientHeight}:null,iconDiagnostics:window.__contextIconDiagnostics||null}; }""")
            early_errors = page.evaluate("window.__contextEarlyErrors || []")
            print(json.dumps({"map_startup_diagnostics":diagnostic,"page_errors":errors,"early_errors":early_errors,"runtime_exceptions":runtime_exceptions[-20:],"console":console_messages[-40:],"failed_requests":failed_requests[-40:],"intercepted_styles":style_routes},indent=2))
            Path("artifacts").mkdir(parents=True,exist_ok=True)
            page.screenshot(path="artifacts/context_1_1_map_startup_failure.png",full_page=True)
            raise
        page.wait_for_function("window.__contextIconDiagnostics && window.__contextIconDiagnostics.status==='complete'",
                               timeout=30000)

        assert page.title() == "Context 1.1.1 — OSINT"
        assert page.locator("#infrastructure-import-panel").count() == 0
        assert page.locator("#infrastructure-diagnostics-results").count() == 0
        for key in ["ports-airports", "ports-seaports", "ports-border-crossings", "energy-solar", "comms-data-centres"]:
            assert page.locator(f"#map-layer-groups [data-layer-key='{key}']").count() >= 1
        assert page.locator("#map-layer-groups label[data-layer-key='conflict-event'] .layer-approved-icon").count() == 1
        assert page.locator("#map-layer-groups .layer-setting:has([data-layer-key='temperature-extremes']) .layer-approved-icon").count() == 2

        # The aircraft planner must tile the visible bounds; no single centre-radius cutoff.
        viewport_plan = page.evaluate("""() => {
          const bounds={getNorthEast:()=>({lat:12,lng:42}),getSouthWest:()=>({lat:-8,lng:28})};
          const plan=window.__contextAircraftViewportPlan(bounds,{lat:2,lon:35},4);
          const rad=Math.PI/180;
          const distance=(a,b)=>{const dLat=(b.lat-a.lat)*rad,dLon=(b.lon-a.lon)*rad,h=Math.sin(dLat/2)**2+Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin(dLon/2)**2;return 6371.0088*2*Math.asin(Math.sqrt(h))/1.852;};
          const corners=[{lat:-8,lon:28},{lat:-8,lon:42},{lat:12,lon:28},{lat:12,lon:42}];
          return {count:plan.length,maxCornerDistanceNm:Math.max(...corners.map(c=>Math.min(...plan.map(p=>distance(c,p)))))};
        }""")
        assert viewport_plan["count"] > 1, viewport_plan
        assert viewport_plan["maxCornerDistanceNm"] <= 250, viewport_plan
        global_plan = page.evaluate("""() => window.__contextAircraftViewportPlan(
          {getNorthEast:()=>({lat:80,lng:180}),getSouthWest:()=>({lat:-80,lng:-180})},
          {lat:0,lon:0},1).length""")
        assert global_plan > 100, global_plan

        diagnostics = page.evaluate("window.__contextIconDiagnostics")
        assert diagnostics["status"] == "complete"
        assert len(diagnostics["added"]) == 56
        icon_meta = page.evaluate("""() => {
          const im = window.__contextMap.getImage('ctx-approved-commercial');
          return {width: im && im.data && im.data.width, height: im && im.data && im.data.height,
                  hasHot: window.__contextMap.hasImage('ctx-approved-event-temperature-hot'),
                  hasCold: window.__contextMap.hasImage('ctx-approved-event-temperature-cold')};
        }""")
        assert icon_meta["hasHot"] and icon_meta["hasCold"], icon_meta

        # Populate real MapLibre cluster sources with synthetic points using approved icon IDs.
        page.evaluate("""() => {
          const map=window.__contextMap;
          const put=(sourceId,icon,lon,lat)=>{
            const features=[];
            for(let i=0;i<12;i++){
              const a=i*Math.PI/6, r=.16;
              features.push({type:'Feature',properties:{key:sourceId+'-'+i,kind:'natural-event',
                icon:'ctx-approved-'+icon,heading:0,iconKind:icon},
                geometry:{type:'Point',coordinates:[lon+Math.cos(a)*r,lat+Math.sin(a)*r]}});
            }
            map.getSource(sourceId).setData({type:'FeatureCollection',features});
          };
          put('context-event-cluster-temperature-hot','event-temperature-hot',10,4);
          put('context-event-cluster-temperature-cold','event-temperature-cold',40,4);
          put('context-event-cluster-conflict','conflict',25,4);
          map.jumpTo({center:[25,4],zoom:2});
        }""")
        page.wait_for_timeout(1200)

        layers = {
            "hot": "context-event-cluster-temperature-hot",
            "cold": "context-event-cluster-temperature-cold",
            "conflict": "context-event-cluster-conflict"
        }
        for name, source in layers.items():
            assert page.evaluate(f"!!window.__contextMap.getLayer('{source}-circles')"), name
            assert page.evaluate(f"!!window.__contextMap.getLayer('{source}-icon')"), name
            assert page.evaluate(f"!!window.__contextMap.getLayer('{source}-count')"), name

        screenshots = Path(os.environ.get("CONTEXT_SCREENSHOT_DIR", "artifacts/screenshots"))
        screenshots.mkdir(parents=True, exist_ok=True)
        for zoom in [2, 6, 10, 14]:
            page.evaluate(f"window.__contextMap.jumpTo({{center:[25,4],zoom:{zoom}}})")
            page.wait_for_timeout(600)
            page.locator("#map-stage").screenshot(path=str(screenshots / f"context_1_1_zoom_{zoom}.png"))
        assert not errors, errors
        print(json.dumps({"status": "passed", "version": health["version"],
                          "atlas_icons_registered": len(diagnostics["added"]),
                          "hot_cold_cluster_sources": "present and distinct",
                          "zoom_screenshots": [2,6,10,14], "page_errors": errors}))
        browser.close()
        browser = None
finally:
    if browser:
        try:
            browser.close()
        except Exception:
            pass
    server.terminate()
    try:
        server.wait(timeout=5)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait(timeout=5)
    if server.stderr:
        server_errors = server.stderr.read()
        if server_errors:
            print("Context server stderr:\\n" + server_errors[-12000:])
