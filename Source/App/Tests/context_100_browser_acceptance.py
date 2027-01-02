from pathlib import Path
import base64
import io
import mapbox_vector_tile
import json, os, subprocess, time, urllib.request, urllib.error, socket, shutil, sys, hashlib, tempfile
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TEST_DATA = tempfile.TemporaryDirectory(prefix="context-browser-acceptance-")
os.environ["CONTEXT_DATA_DIR"] = TEST_DATA.name
sys.path.insert(0, str(ROOT))
import global_data

# Seed deterministic local-cache fixtures so browser acceptance exercises the
# production viewport query, marker registration, clusters and category rings.
fixture_layers = {
    "ports-spaceports": (-80.650, 28.600),
    "comms-data-centres": (-80.600, 28.600),
    "energy-nuclear": (-80.200, 28.600),
}
for layer_index, (layer, (longitude, latitude)) in enumerate(fixture_layers.items()):
    features = []
    for index in range(3):
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [longitude + index * 0.0001, latitude + index * 0.0001]},
            "properties": {
                "osm_type": "node",
                "osm_id": 910000 + layer_index * 10 + index,
                "name": "Ленинградская АЭС" if layer == "energy-nuclear" else f"Browser fixture {layer} {index + 1}",
                **({"tags": {"name": "Ленинградская АЭС", "name:en": "English Test Nuclear Station", "operator": "Федеральная компания", "operator:en": "Florida Power & Light"}} if layer == "energy-nuclear" else {}),
            },
        })
    global_data.upsert_global_features(
        layer, {"type": "FeatureCollection", "features": features}, data_dir=Path(TEST_DATA.name)
    )

# The server supplements spaceports from live Wikidata, which puts real launch
# pads (e.g. SLC-40) on top of the Florida fixtures. Seed a fresh, empty cache.
Path(TEST_DATA.name, "spaceports-wikidata.json").write_text(
    json.dumps({"_cached_at": time.time(), "items": []}), encoding="utf-8")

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
    assert health and health.get("version") == "1.3.1", f"server health/version mismatch: {health}"
    served_app_js = urllib.request.urlopen(BASE + "/app.js", timeout=5).read()
    local_app_js = (ROOT / "app.js").read_bytes()
    assert served_app_js == local_app_js, f"Static app.js response differs from source: served={len(served_app_js)} bytes/{hashlib.sha256(served_app_js).hexdigest()}, local={len(local_app_js)} bytes/{hashlib.sha256(local_app_js).hexdigest()}"
    with urllib.request.urlopen(BASE + "/assets/context-map-icons.png", timeout=5) as atlas_response:
        atlas_bytes = atlas_response.read()
        assert atlas_response.status == 200 and len(atlas_bytes) > 1000, f"Approved icon atlas static response invalid: status={atlas_response.status}, bytes={len(atlas_bytes)}"
        print(f"Approved icon atlas served: HTTP {atlas_response.status}, {len(atlas_bytes)} bytes, Content-Type={atlas_response.headers.get_content_type()}")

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
        page.add_init_script("""(() => {
          const key='context.layerEnabled';
          let saved={};
          try { saved=JSON.parse(localStorage.getItem(key)||'{}'); } catch {}
          Object.assign(saved, {'ports-spaceports':true,'comms-data-centres':true,'energy-nuclear':true});
          localStorage.setItem(key,JSON.stringify(saved));
        })();""")
        errors = []
        console_messages = []
        failed_requests = []
        aircraft_requests = []
        bulk_acquisition_requests = []
        style_routes = []
        runtime_exceptions = []
        cdp = page.context.new_cdp_session(page)
        cdp.send("Runtime.enable")
        cdp.on("Runtime.exceptionThrown", lambda event: runtime_exceptions.append(event.get("exceptionDetails", {})))
        page.on("pageerror", lambda e: errors.append({"message": str(e), "stack": getattr(e, "stack", None)}))
        page.on("console", lambda msg: console_messages.append({"type": msg.type, "text": msg.text}))
        page.on("requestfailed", lambda req: failed_requests.append({"url": req.url, "failure": req.failure}))
        page.on("request", lambda req: aircraft_requests.append(req.url) if "/api/aircraft" in req.url else None)
        page.on("request", lambda req: bulk_acquisition_requests.append(req.url) if "/api/global-data/start" in req.url or "overpass-api." in req.url else None)

        fixture_style = {
            "version": 8, "name": "Context 1.2.3 browser fixture",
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
        # Browser acceptance uses the deterministic SQLite fixtures above; live Overpass endpoints are tested separately.
        page.route("**/api/infrastructure?**", lambda route: route.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"geojson":{"type":"FeatureCollection","features":[]},"cache":"fixture","provider":"browser fixture","source_bytes":0,"geojson_bytes":0})
        ))
        page.route("**/api/global-data/acquisition", lambda route: route.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"status":"not_started","download_started":False,"download_active":False})))
        page.route("**/api/global-data/catalog", lambda route: route.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"status":"measured","all_sizes_measured":True,"available_disk_bytes":20*1024**3,
              "extracts":[{"id":"africa","name":"Africa","path_name":"Africa","parent_id":None,"depth":0,"size_bytes":1000000,"source_version":"a"*32},
                          {"id":"europe","name":"Europe","path_name":"Europe","parent_id":None,"depth":0,"size_bytes":2000000,"source_version":"b"*32}]})))
        page.goto(BASE, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_function("window.__contextMap && window.__contextMap.isStyleLoaded()", timeout=60000)
            page.wait_for_function("document.querySelector('#map-data-indicator')?.dataset.state === 'complete'", timeout=60000)
            indicator = page.locator("#map-data-indicator")
            assert indicator.get_attribute("aria-valuenow") == "100", "Situation Map indicator must report complete after all map sources settle."
            assert indicator.locator(".map-data-ring").evaluate("(el)=>el.style.getPropertyValue('--progress')") == "100%", "Completed Situation Map must show a fully green progress ring."
            page.evaluate("window.__contextMap.jumpTo({center:[-80.604,28.600],zoom:5})")
            page.wait_for_function("""() => {
              const map=window.__contextMap;
              return map?.hasImage('ctx-spaceport-rocket') && ['ports-spaceports','comms-data-centres','energy-nuclear'].every(key => {
                const layer='infra-'+key+'-cluster-count';
                return map?.getLayer(layer) && map.queryRenderedFeatures({layers:[layer]}).length>0;
              });
            }""", timeout=25000)
            infrastructure_render=page.evaluate("""() => {
              const map=window.__contextMap,keys=['ports-spaceports','comms-data-centres','energy-nuclear'];
              const output={};
              for(const key of keys){
                const source='infra-'+key;
                output[key]={
                  clusterCount:map.queryRenderedFeatures({layers:[source+'-cluster-count']}).length,
                  clusterIcon:!!map.getLayer(source+'-cluster-icon'),
                  ring:map.getPaintProperty(source+'-clusters','circle-stroke-color')
                };
              }
              output.spaceportRocket=map.hasImage('ctx-spaceport-rocket');
              return output;
            }""")
            assert infrastructure_render["spaceportRocket"], infrastructure_render
            assert infrastructure_render["ports-spaceports"]["clusterCount"] > 0, infrastructure_render
            assert infrastructure_render["ports-spaceports"]["ring"] == "#009B68", infrastructure_render
            assert infrastructure_render["comms-data-centres"]["ring"] == "#1f9a9a", infrastructure_render
            assert infrastructure_render["energy-nuclear"]["ring"] == "#f0a808", infrastructure_render
            page.evaluate("window.__contextMap.jumpTo({center:[-80.200,28.600],zoom:9})")
            page.wait_for_function("""() => {
              const map=window.__contextMap;
              return map && map.queryRenderedFeatures({layers:['infra-ports-spaceports-symbol']}).length>0 &&
                map.queryRenderedFeatures({layers:['infra-energy-nuclear-symbol']}).length>0;
            }""", timeout=60000)
            popup_point=page.evaluate("""() => {
              const map=window.__contextMap,rect=map.getContainer().getBoundingClientRect(),point=map.project([-80.200,28.600]);
              return {x:rect.left+point.x,y:rect.top+point.y};
            }""")
            page.mouse.click(popup_point["x"],popup_point["y"])
            page.wait_for_selector(".infra-popup",timeout=60000)
            popup_text=page.locator(".infra-popup").inner_text()
            assert page.locator(".infra-popup > b").inner_text()=="English Test Nuclear Station", popup_text
            assert "Original source name: Ленинградская АЭС" in popup_text, popup_text
            assert "Florida Power & Light" in popup_text, popup_text
            assert not bulk_acquisition_requests, f"Startup/map rendering must not start bulk or viewport-based OSM acquisition: {bulk_acquisition_requests}"
            page.wait_for_function("document.querySelector('#map-controls-collapse') && document.querySelector('#dashboard-workspace')", timeout=60000)
            assert page.locator(".map-page-heading").count() == 0
            assert page.locator(".map-panel-head #updated-at").count() == 1
            map_panel_width = page.locator(".map-panel").evaluate("(el)=>el.getBoundingClientRect().width")
            workspace_width = page.locator("#dashboard-workspace").evaluate("(el)=>el.getBoundingClientRect().width")
            assert map_panel_width >= workspace_width * 0.95, {"map_panel_width":map_panel_width,"workspace_width":workspace_width}
            controls = page.locator(".map-controls-panel")
            collapse = page.locator("#map-controls-collapse")
            collapse.click()
            page.wait_for_function("document.querySelector('.map-controls-panel').classList.contains('is-collapsed')")
            collapsed_box = controls.bounding_box()
            assert collapsed_box and 38 <= collapsed_box["width"] <= 46 and 38 <= collapsed_box["height"] <= 46, collapsed_box
            assert collapse.get_attribute("aria-expanded") == "false"
            collapse.click()
            page.wait_for_function("!document.querySelector('.map-controls-panel').classList.contains('is-collapsed')")
            assert collapse.get_attribute("aria-expanded") == "true"
            sidebar = page.locator("#sidebar-collapse")
            shell = page.locator(".app-shell")
            sidebar.click()
            page.wait_for_function("document.querySelector('.app-shell').classList.contains('sidebar-collapsed')")
            sidebar.click()
            page.wait_for_function("!document.querySelector('.app-shell').classList.contains('sidebar-collapsed')")
            assert page.locator("#map-controls-collapse").count() == 1
            offline_inventory_response = page.request.get(BASE + "/api/offline-manager/status")
            assert offline_inventory_response.status == 200
            offline_inventory = offline_inventory_response.json()
            offline_keys = {item["key"] for item in offline_inventory.get("datasets", [])}
            assert {"osm-infrastructure", "osm-data-centres", "osm-energy-substations", "osm-ports-border-crossings", "ourairports", "commodities", "conflicts", "orbital", "empire", "spaceport-logos", "weather", "weather-alerts", "earthquakes", "aircraft", "news", "currency"}.issubset(offline_keys), offline_keys
            assert page.locator("#view-sources").evaluate("(el)=>el.parentElement===document.querySelector('#view-empire').parentElement"), "Application pages must remain sibling views; no page may be nested inside Empire."
            page.locator('[data-view="sources"]').click()
            page.wait_for_function("document.querySelector('#offline-manager-status')?.textContent.includes('Inventory updated')", timeout=60000)
            assert page.locator("#offline-manager-list .offline-manager-row").count() >= 8
            assert not page.locator("#offline-manager-refresh-selected").is_enabled(), "Snapshot refresh must remain disabled until a refreshable dataset is selected."
            page.locator('#offline-manager-list [data-offline-dataset="commodities"]').check()
            assert page.locator("#offline-manager-refresh-selected").is_enabled(), "Selecting an independent snapshot must enable snapshot refresh."
            assert page.locator("#gd-start").is_enabled(), "Download Data must include selected snapshot actions."
            page.locator('#offline-manager-list [data-offline-dataset="commodities"]').uncheck()
            assert not page.locator("#offline-manager-refresh-selected").is_enabled()
            page.locator('[data-view="overview"]').click()
            page.wait_for_selector("#page-datasets-overview", timeout=60000)
            page.locator("#page-datasets-overview summary").click()
            page.wait_for_function("document.querySelectorAll('#page-datasets-overview .page-dataset').length >= 25", timeout=60000)
            page_rows = page.locator("#page-datasets-overview .page-dataset")
            assert page_rows.filter(has_text="Conflict Records").locator("button", has_text="SELECT").count() == 1
            assert page_rows.filter(has_text="Weather forecasts").locator("button", has_text="STREAMED LIVE").is_disabled()
            assert page_rows.filter(has_text="Data Centres").locator("button", has_text="SELECT SHARED PACKAGE").count() == 1
            assert page_rows.filter(has_text="Land border crossings").count() == 1
            assert page_rows.filter(has_text="Browser basemap, vector, terrain and overlay tiles").count() == 1
            assert page_rows.filter(has_text="Browser persistent infrastructure cache").count() == 1
            page_rows.filter(has_text="Data Centres").locator("button", has_text="SELECT SHARED PACKAGE").click()
            assert "1 selected" in page.locator("#page-datasets-overview summary").inner_text()
            assert page_rows.filter(has_text="Energy transfer · Substations").locator("button", has_text="SELECTED").count() == 1
            page.locator("#page-datasets-overview").get_by_role("button", name="CLEAR SELECTION").click()
        except Exception:
            diagnostic = page.evaluate("""() => { const m=window.__contextMap; const el=document.querySelector('#map-stage'); return {mapExists:!!m,styleLoaded:m?.isStyleLoaded?.()||false,loaded:m?.loaded?.()||false,style:m?.getStyle?.()?.name||null,styleLayers:m?.getStyle?.()?.layers?.length||0,container:el?{width:el.clientWidth,height:el.clientHeight}:null,iconDiagnostics:window.__contextIconDiagnostics||null}; }""")
            early_errors = page.evaluate("window.__contextEarlyErrors || []")
            print(json.dumps({"map_startup_diagnostics":diagnostic,"page_errors":errors,"early_errors":early_errors,"runtime_exceptions":runtime_exceptions[-20:],"console":console_messages[-40:],"failed_requests":failed_requests[-40:],"intercepted_styles":style_routes},indent=2))
            Path("artifacts").mkdir(parents=True,exist_ok=True)
            page.screenshot(path="artifacts/context_1_1_map_startup_failure.png",full_page=True)
            raise
        try:
            page.wait_for_function("window.__contextIconDiagnostics && ['complete','image-error'].includes(window.__contextIconDiagnostics.status)", timeout=60000)
        except Exception as exc:
            diagnostics = page.evaluate("""() => ({icon:window.__contextIconDiagnostics||null,early:window.__contextEarlyErrors||[],readyState:document.readyState,map:!!window.map})""")
            raise AssertionError(f"Icon atlas initialisation did not reach a terminal state: {diagnostics}") from exc
        icon_diagnostics = page.evaluate("window.__contextIconDiagnostics")
        if icon_diagnostics.get("status") != "complete":
            atlas_response = page.request.get(BASE + "/assets/context-map-icons.png")
            raise AssertionError(f"Approved icon atlas failed in browser: diagnostics={icon_diagnostics}, HTTP={atlas_response.status}, content-type={atlas_response.headers.get('content-type')}")

        assert page.title() == "Context 1.3.1 — OSINT"
        assert page.locator("#infrastructure-import-panel").count() == 0
        assert page.locator("#infrastructure-diagnostics-results").count() == 0
        for key in ["ports-airports", "ports-seaports", "ports-border-crossings", "energy-solar", "comms-data-centres"]:
            assert page.locator(f"#map-layer-groups [data-layer-key='{key}']").count() >= 1
        assert page.locator("#map-layer-groups label[data-layer-key='conflict-event'] .layer-approved-icon").count() == 1
        assert page.locator("#map-layer-groups .layer-setting:has([data-layer-key='temperature-extremes']) .layer-approved-icon").count() == 2

        # Aircraft is a single user-initiated 250 NM query; hover only previews the circle.
        aircraft_button = page.locator("#aircraft-query")
        assert aircraft_button.count() == 1
        assert "250 nautical miles" in (aircraft_button.get_attribute("title") or "")
        aircraft_button.hover()
        preview = page.evaluate("window.__contextAircraftPreviewState()")
        assert preview and abs(preview["radiusKm"] - 463.0) < 0.01, preview
        page.mouse.move(5, 5)
        page.wait_for_timeout(120)
        assert page.evaluate("window.__contextAircraftPreviewState()") is None
        assert not aircraft_requests, aircraft_requests

        # Opening Asset Finder must not bulk-load civilian aircraft; lookup is registration-specific.
        page.route("**/api/aircraft/registration?**", lambda route: route.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"status":"live","source":"ADS-B.lol","registration":"N123AB","count":1,
              "coverage":"Exact registration lookup; not a global aircraft registry.","provider_errors":[],
              "items":[{"id":"a0b1c2","hex":"a0b1c2","registration":"N123AB","callsign":"TEST123","lat":4.5,"lon":-1.2,
                "aircraft_type":"B738","typecode":"B738","operator":"Example Airline","altitude_ft":30000,"ground_speed_kt":420,"track":90,
                "military_flag":False,"kind":"aircraft","source":"ADS-B.lol"}]})
        ))
        page.locator("#open-non-terrestrial-finder").click()
        page.locator('[data-asset-finder-mode="aircraft"]').click()
        assert not aircraft_requests, aircraft_requests
        page.locator("#aircraft-registration-search").fill("N123AB")
        page.locator("#lookup-aircraft-registration").click()
        page.wait_for_function("document.querySelector('#aircraft-finder-status').textContent.includes('Selected N123AB')", timeout=60000)
        assert len(aircraft_requests) == 1 and "/api/aircraft/registration?registration=N123AB" in aircraft_requests[0], aircraft_requests
        assert not any("/api/aircraft?lat=" in url for url in aircraft_requests), aircraft_requests

        diagnostics = page.evaluate("window.__contextIconDiagnostics")
        assert diagnostics["status"] == "complete"
        assert len(diagnostics["added"]) == 53
        icon_meta = page.evaluate("""() => {
          const im = window.__contextMap.getImage('ctx-approved-commercial');
          return {width: im && im.data && im.data.width, height: im && im.data && im.data.height,
                  hasHot: window.__contextMap.hasImage('ctx-approved-event-temperature-hot'),
                  hasCold: window.__contextMap.hasImage('ctx-approved-event-temperature-cold')};
        }""")
        assert icon_meta["hasHot"] and icon_meta["hasCold"], icon_meta

        # Context 1.2.3.4 exposes one whole-globe master acquisition action. The retired
        # regional selector remains in the DOM for compatibility but must not be visible.
        assert page.locator("#global-data-preflight-run").count() == 1
        assert page.locator("#empire-year").evaluate("(el)=>String(el.value)") == page.evaluate("String(new Date().getFullYear())"), "Empire timeline must open on the current calendar year"
        assert page.locator("#empire-year").get_attribute("min") == "-3000"
        page.locator('[data-view="sources"]').click()
        page.wait_for_function("""() => {
          const view=document.querySelector('#view-sources'), button=document.querySelector('#gd-start');
          if(!view?.classList.contains('active')||!button) return false;
          const rect=button.getBoundingClientRect(), style=getComputedStyle(button);
          return rect.width>0 && rect.height>0 && style.display!=='none' && style.visibility!=='hidden';
        }""", timeout=60000)
        gd_visibility = page.evaluate("""() => {
          const button=document.querySelector('#gd-start'), chain=[];let node=button;
          while(node){const style=getComputedStyle(node),rect=node.getBoundingClientRect();chain.push({
            tag:node.tagName,id:node.id,className:typeof node.className==='string'?node.className:'',
            hidden:node.hidden,display:style.display,visibility:style.visibility,
            width:Math.round(rect.width),height:Math.round(rect.height)
          });node=node.parentElement;}
          return {viewActive:document.querySelector('#view-sources')?.className,chain};
        }""")
        assert page.locator("#gd-start").is_visible(), gd_visibility
        assert page.locator("#gd-start").inner_text() == "DOWNLOAD DATA"
        assert page.locator("#global-data-preflight-panel").is_hidden()
        assert page.locator("#open-bulk-acquisition").is_hidden()
        assert not bulk_acquisition_requests, f"Context 1.2.3.4 must remain download-free during browser acceptance: {bulk_acquisition_requests}"

        # Natural events and orbital assets use separate composite cluster sources.
        page.evaluate("""() => {
          const map=window.__contextMap,approved=window.__contextIconTest.approvedIconId;
          const put=(sourceId,kind,categories,lon,lat)=>{
            const features=[];
            for(const category of categories)for(let i=0;i<12;i++){
              const angle=i*Math.PI/6,r=.025;
              features.push({type:'Feature',properties:{key:sourceId+'-'+category.id+'-'+i,kind,
                icon:approved(category.iconKind),iconKind:category.iconKind,clusterCategory:category.id,heading:0},
                geometry:{type:'Point',coordinates:[lon+Math.cos(angle)*r,lat+Math.sin(angle)*r]}});
            }
            const source=map.getSource(sourceId),fixtureData={type:'FeatureCollection',features};
            const nativeSetData=source.setData.bind(source);
            // Keep deterministic fixture points present while normal application refreshes run.
            // This tests the production cluster source/layers without allowing a live-data refresh
            // to erase the fixture between the readiness check and cluster-leaf assertions.
            source.setData=(incoming)=>{
              const live=Array.isArray(incoming?.features)?incoming.features:[];
              const fixtureKeys=new Set(features.map(feature=>feature.properties.key));
              const merged=live.filter(feature=>!fixtureKeys.has(feature?.properties?.key));
              return nativeSetData({type:'FeatureCollection',features:[...merged,...features]});
            };
            source.setData(fixtureData);
          };
          put('context-event-cluster-composite','natural-event',[
            {id:'temperature-hot',iconKind:'event-temperature-hot'},
            {id:'temperature-cold',iconKind:'event-temperature-cold'}],25,4);
          put('context-event-cluster-conflict','conflict-event',[
            {id:'conflict',iconKind:'conflict'}],60,4);
          put('context-asset-cluster-orbital-composite','satellite',[
            {id:'space-station',iconKind:'space-station'},
            {id:'spacecraft',iconKind:'spacecraft'}],80,4);
          map.jumpTo({center:[45,4],zoom:2});
        }""")
        page.wait_for_function("""() => {
          const map=window.__contextMap;
          if(!map)return false;
          const has=(id,predicate)=>{try{return map.querySourceFeatures(id).some(predicate);}catch{return false;}};
          return has('context-event-cluster-composite',f=>f.properties.point_count&&f.properties['temperature-hot']>0&&f.properties['temperature-cold']>0)
            &&has('context-asset-cluster-orbital-composite',f=>f.properties.point_count&&f.properties['space-station']>0&&f.properties.spacecraft>0)
            &&has('context-event-cluster-conflict',f=>f.properties.point_count);
        }""", timeout=20000)
        composite_clusters = page.evaluate("""async () => {
          const map=window.__contextMap;
          try {
            if(!map)return {error:"Context map instance is missing."};
            const readStableCluster=async(sourceId,predicate)=>{
              const source=map.getSource(sourceId);
              if(!source)throw new Error("Composite cluster source is missing: "+sourceId);
              let lastError=null;
              for(let attempt=0;attempt<8;attempt++){
                const feature=map.querySourceFeatures(sourceId).find(predicate);
                if(feature){
                  try{
                    const leaves=await source.getClusterLeaves(feature.properties.cluster_id,100,0);
                    if(leaves.length===Number(feature.properties.point_count))return{feature,leaves};
                    lastError=new Error("Cluster leaf count changed while reading "+sourceId);
                  }catch(error){lastError=error;}
                }else lastError=new Error("Cluster feature not present in current source tile: "+sourceId);
                await new Promise(resolve=>setTimeout(resolve,100));
              }
              throw lastError||new Error("Cluster source did not stabilise: "+sourceId);
            };
            const event=await readStableCluster('context-event-cluster-composite',f=>f.properties.point_count&&f.properties['temperature-hot']>0&&f.properties['temperature-cold']>0);
            const orbital=await readStableCluster('context-asset-cluster-orbital-composite',f=>f.properties.point_count&&f.properties['space-station']>0&&f.properties.spacecraft>0);
            const conflict=await readStableCluster('context-event-cluster-conflict',f=>f.properties.point_count);
            return {event:{count:event.feature.properties.point_count,hot:event.feature.properties['temperature-hot'],cold:event.feature.properties['temperature-cold'],leaves:event.leaves.length},
              orbital:{count:orbital.feature.properties.point_count,stations:orbital.feature.properties['space-station'],spacecraft:orbital.feature.properties.spacecraft,leaves:orbital.leaves.length},
              conflict:{count:conflict.feature.properties.point_count}};
          } catch(error) {
            return {error:String(error?.message||error),stack:error?.stack||null,sourceIds:Object.keys(map.getStyle()?.sources||{}),loaded:map.loaded(),zoom:map.getZoom()};
          }
        }""")
        assert "event" in composite_clusters, composite_clusters
        assert composite_clusters["event"] == {"count":24,"hot":12,"cold":12,"leaves":24}, composite_clusters
        assert composite_clusters["orbital"] == {"count":24,"stations":12,"spacecraft":12,"leaves":24}, composite_clusters
        assert composite_clusters["conflict"]["count"] == 12, composite_clusters
        for layer in ["context-event-cluster-composite-icon-temperature-hot","context-event-cluster-composite-icon-temperature-cold",
                      "context-asset-cluster-orbital-composite-icon-space-station","context-asset-cluster-orbital-composite-icon-spacecraft",
                      "context-event-cluster-conflict-circles","context-event-cluster-conflict-icon","context-event-cluster-conflict-count"]:
            assert page.evaluate(f"!!window.__contextMap.getLayer('{layer}')"), layer

        # The bulk-catalogue interaction above switches to the Data page.
        # Restore the Situation Map before capturing map-stage viewport evidence.
        page.locator('[data-view="overview"]').click()
        page.wait_for_function("window.__contextMap && window.__contextMap.isStyleLoaded() && document.querySelector('#map-stage')?.clientHeight > 0", timeout=60000)
        screenshots = Path(os.environ.get("CONTEXT_SCREENSHOT_DIR", "artifacts/screenshots"))
        screenshots.mkdir(parents=True, exist_ok=True)
        for zoom in [2, 6, 10, 14]:
            page.evaluate(f"window.__contextMap.jumpTo({{center:[25,4],zoom:{zoom}}})")
            page.wait_for_timeout(600)
            page.locator("#map-stage").screenshot(path=str(screenshots / f"context_1_2_zoom_{zoom}.png"))

        # Seed a legacy browser tile-cache record after the viewport tests. Wait
        # for the short cache snapshot TTL, then verify rehydration and pan/zoom retention.
        page.evaluate("""async () => {
          const db = await new Promise((resolve, reject) => {
            const request = indexedDB.open('context-local-cache-v1', 2);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
          });
          const feature = {
            type: 'Feature',
            properties: {osm_type: 'node', osm_id: 900001, kind: 'airport', name: 'Cache retention fixture', source: 'OpenStreetMap'},
            geometry: {type: 'Point', coordinates: [25, 5]}
          };
          const shape = (id, name, geometry, properties={}) => ({type: 'Feature', properties: {osm_type: 'way', osm_id: id, name, source: 'OpenStreetMap', ...properties}, geometry});
          const point = (id, name, lon, properties={}) => ({type: 'Feature', properties: {osm_type: 'node', osm_id: id, name, source: 'OpenStreetMap', ...properties}, geometry: {type:'Point',coordinates:[lon,5]}});
          const area = shape(900002, 'Area fixture', {type: 'Polygon', coordinates: [[[25.2, 5], [25.3, 5], [25.3, 5.1], [25.2, 5]]]});
          const line = shape(900003, 'Line fixture', {type: 'LineString', coordinates: [[24.8, 5], [24.7, 5.1]]});
          const fixtures = [
            {layer:'ports-airports',features:[feature,area,line],type:'airport'},
            {layer:'ports-seaports',features:[point(900004,'Seaport visibility fixture',25.03,{landuse:'port'} )],type:'seaport'},
            {layer:'ports-border-crossings',features:[point(900005,'Land crossing visibility fixture',25.06,{barrier:'border_control'})],type:'border_crossing'},
            {layer:'ports-spaceports',features:[point(900006,'Spaceport visibility fixture',25.09,{aeroway:'spaceport',wikidata:'Q123456'})],type:'spaceport'},
            {layer:'energy-solar',features:[point(900007,'Solar visibility fixture',25.12,{power:'plant',plant_source:'solar'})],type:'solar'},
            {layer:'energy-pipelines',features:[shape(900008,'Pipeline visibility fixture',{type:'LineString',coordinates:[[25.14,5],[25.18,5.04]]},{man_made:'pipeline',substance:'gas'})],type:'pipeline'}
          ];
          await new Promise((resolve, reject) => {
            const tx = db.transaction('datasets', 'readwrite');
            const store = tx.objectStore('datasets');
            for (const fixture of fixtures) store.put({
              key: 'infra:'+fixture.layer+':fixture-tile',
              value: {geojson: {type: 'FeatureCollection', features: fixture.features}, cache_bytes: 512, source_bytes: 256, geojson_bytes: 512},
              savedAt: Date.now(), layer: fixture.layer, type: fixture.type, types: [fixture.type],
              geoIndex: {minLat: 4.9, maxLat: 5.2, minLon: 24.7, maxLon: 25.2}
            });
            tx.oncomplete = resolve; tx.onerror = () => reject(tx.error);
          });
          db.close();
        }""")
        page.wait_for_timeout(5200)
        page.evaluate("""() => {
          const input = document.querySelector('#map-layer-groups input[data-layer-key="ports-airports"]');
          if (!input) throw new Error('Ports / Air checkbox not found');
          for (let node = input.parentElement; node; node = node.parentElement) if (node.tagName === 'DETAILS') node.open = true;
          input.checked = true;
          input.dispatchEvent(new Event('change', {bubbles: true}));
        }""")
        # The viewport loader queries the local server before it reads IndexedDB, so
        # wait for the rows instead of assuming a fixed delay.
        try:
            page.wait_for_function("(window.__contextMapDebug?.().browserCacheRows ?? 0) >= 6", timeout=60000)
        except Exception:
            pass
        toggle_debug = page.evaluate("""() => { const d=window.__contextMapDebug?.()||{}; return {
          layerEnabled:d.layerEnabled?.['ports-airports'], loaded:d.loaded, styleLoaded:d.styleLoaded,
          styleDefinitionReady:d.styleDefinitionReady, browserCacheRows:d.browserCacheRows,
          cacheDetail:document.querySelector('#cache-detail')?.textContent
        }; }""")
        print("IndexedDB cache state after enabling Ports / Air:", json.dumps(toggle_debug))
        assert toggle_debug["layerEnabled"] is True, toggle_debug
        assert (toggle_debug["browserCacheRows"] or 0) >= 6, toggle_debug
        page.wait_for_function("window.__contextMapDebug && window.__contextMapDebug().layerEnabled['ports-airports'] === true", timeout=60000)
        # querySourceFeatures only sees loaded viewport tiles. The screenshot loop above
        # leaves the camera at zoom 14, about 111 km from the fixture, so frame it first.
        # Zoom 9 is above clusterMaxZoom, so the fixtures are not merged into one cluster.
        page.evaluate("window.__contextMap.jumpTo({center:[25,5],zoom:9})")
        try:
            page.wait_for_function("""() => window.__contextMap &&
              window.__contextMap.getSource('infra-ports-airports') &&
              window.__contextMap.querySourceFeatures('infra-ports-airports').some(f => Number(f.properties.osm_id) === 900001)""", timeout=60000)
        except Exception:
            debug = page.evaluate("""() => { const d=window.__contextMapDebug?.()||{}; return {
              loaded:d.loaded, styleLoaded:d.styleLoaded, styleDefinitionReady:d.styleDefinitionReady,
              layerEnabled:d.layerEnabled?.['ports-airports'], infrastructureCounts:d.infrastructureCounts,
              infrastructureSources:d.infrastructureSources, browserCacheRows:d.browserCacheRows,
              cacheDetail:document.querySelector('#cache-detail')?.textContent,
              syncStatus:document.querySelector('#cache-sync-status')?.textContent
            }; }""")
            print("IndexedDB cache restoration diagnostics:", json.dumps(debug))
            raise
        # Lines and areas must survive: a clustered source on its own silently drops them.
        page.evaluate("window.__contextMap.jumpTo({center:[25,5],zoom:9})")
        page.wait_for_function("""() => { const m = window.__contextMap;
          const ids = s => new Set(m.querySourceFeatures(s).map(f => Number(f.properties.osm_id)));
          const shapes = ids('infra-ports-airports-shapes'), points = ids('infra-ports-airports');
          return shapes.has(900002) && shapes.has(900003) && points.has(900001) && points.has(900002); }""", timeout=60000)
        page.evaluate("window.__contextMap.jumpTo({center:[180,0],zoom:6})")
        page.wait_for_timeout(700)
        page.evaluate("window.__contextMap.jumpTo({center:[25,5],zoom:9})")
        page.wait_for_function("""() => window.__contextMap.querySourceFeatures('infra-ports-airports').some(f => Number(f.properties.osm_id) === 900001)""", timeout=60000)
        print("IndexedDB infrastructure cache rehydration and pan/zoom retention passed.")

        def wait_visibility(expression, key):
            try:
                page.wait_for_function(expression, arg=key, timeout=45000)
            except Exception:
                print("Layer visibility diagnostics:", key, json.dumps(page.evaluate("""(key) => {
                  const m=window.__contextMap, d=window.__contextMapDebug?.()||{};
                  return {enabled:d.layerEnabled?.[key], count:d.infrastructureCounts?.[key], styleLoaded:d.styleLoaded,
                    layers:(m.getStyle().layers||[]).filter(l=>l.id.startsWith('infra-'+key)).map(l=>[l.id,m.getLayoutProperty(l.id,'visibility')||'default'])};
                }""", key)), flush=True)
                raise
        # Repeatedly verify visibility after data is already cached and rendered.
        for layer_key in ["ports-airports", "ports-seaports", "ports-border-crossings", "ports-spaceports", "energy-solar", "energy-pipelines"]:
            page.evaluate("""(key) => {
              const input=document.querySelector('#map-layer-groups input[data-layer-key="'+key+'"]');
              if(!input)throw new Error('Layer checkbox missing: '+key);
              for(let node=input.parentElement;node;node=node.parentElement)if(node.tagName==='DETAILS')node.open=true;
              input.checked=true;input.dispatchEvent(new Event('change',{bubbles:true}));
            }""", layer_key)
            wait_visibility("""(key) => {
              const m=window.__contextMap, prefix='infra-'+key;
              const layers=(m.getStyle().layers||[]).filter(layer=>layer.id.startsWith(prefix));
              return layers.length>0 && layers.some(layer=>m.getLayoutProperty(layer.id,'visibility')==='visible');
            }""", layer_key)
            page.evaluate("""(key) => {
              const input=document.querySelector('#map-layer-groups input[data-layer-key="'+key+'"]');
              input.checked=false;input.dispatchEvent(new Event('change',{bubbles:true}));
            }""", layer_key)
            wait_visibility("""(key) => {
              const m=window.__contextMap, prefix='infra-'+key;
              const layers=(m.getStyle().layers||[]).filter(layer=>layer.id.startsWith(prefix));
              return layers.length>0 && layers.every(layer=>m.getLayoutProperty(layer.id,'visibility')==='none');
            }""", layer_key)
            page.evaluate("""(key) => {
              const input=document.querySelector('#map-layer-groups input[data-layer-key="'+key+'"]');
              input.checked=true;input.dispatchEvent(new Event('change',{bubbles:true}));
            }""", layer_key)
            wait_visibility("""(key) => {
              const m=window.__contextMap, prefix='infra-'+key;
              const layers=(m.getStyle().layers||[]).filter(layer=>layer.id.startsWith(prefix));
              return layers.length>0 && layers.some(layer=>m.getLayoutProperty(layer.id,'visibility')==='visible');
            }""", layer_key)
        page.evaluate("window.__contextMap.jumpTo({center:[25,5],zoom:9})")
        cursor_point = page.evaluate("""() => {const m=window.__contextMap,p=m.project([25,5]),r=m.getCanvas().getBoundingClientRect();return{x:r.left+p.x,y:r.top+p.y};}""")
        page.mouse.move(cursor_point["x"],cursor_point["y"])
        page.wait_for_function("document.querySelector('#maplibre-map canvas')?.style.cursor==='pointer'", timeout=60000)
        page.mouse.click(cursor_point["x"],cursor_point["y"])
        page.wait_for_selector(".maplibregl-popup", timeout=60000)
        print("Infrastructure deselect/reselect, pointer cursor and click-popup regression checks passed.")
        page.wait_for_function("""() => {
          const layers=window.__contextMap?.getStyle()?.layers||[];
          const ids=new Set(layers.map(layer=>layer.id));
          return ['infra-ports-airports-symbol','infra-ports-airports-cluster-icon',
                  'infra-ports-airports-clusters','infra-ports-airports-cluster-count'].every(id=>ids.has(id));
        }""", timeout=60000)
        icon_scales = page.evaluate("""() => {
          const m=window.__contextMap, layers=m.getStyle()?.layers||[];
          const layer=id=>layers.find(item=>item.id===id);
          const airportSymbol=layer('infra-ports-airports-symbol');
          const airportClusterIcon=layer('infra-ports-airports-cluster-icon');
          const airportRing=layer('infra-ports-airports-clusters');
          const airportCount=layer('infra-ports-airports-cluster-count');
          if(![airportSymbol,airportClusterIcon,airportRing,airportCount].every(Boolean))
            throw new Error('Required infrastructure cluster style layers are missing.');
          return {
            infrastructureIndividual:airportSymbol.layout['icon-size'],
            establishedIndividual:['interpolate',['linear'],['zoom'],1,.72,3,.88,6,1.08,10,1.32,15,1.55],
            infrastructureCluster:airportClusterIcon.layout['icon-size'],
            establishedCluster:['interpolate',['linear'],['zoom'],1,.74,8,.78,16,.82],
            infrastructureRingRadius:airportRing.paint['circle-radius'],
            establishedRingRadius:['step',['get','point_count'],32,10,36,50,40,200,44],
            clusterCountOffset:airportCount.layout['text-offset'],
            clusterFillOpacity:airportRing.paint['circle-opacity'],
            airportRing:airportRing.paint['circle-stroke-color']
          };
        }""")
        assert icon_scales["infrastructureIndividual"] == icon_scales["establishedIndividual"], icon_scales
        assert icon_scales["infrastructureCluster"][4] < icon_scales["establishedCluster"][4], icon_scales  # 1.2.3.4: keep clear of the count
        assert icon_scales["infrastructureRingRadius"] == icon_scales["establishedRingRadius"], icon_scales
        assert icon_scales["clusterCountOffset"] == [0, 1.12] and icon_scales["clusterFillOpacity"] == 0, icon_scales
        assert icon_scales["airportRing"] == "#189868", icon_scales
        print("Infrastructure cluster icon and ring scales match the established layout; count remains inside the transparent, category-coloured ring.")

        # Open the actual Empire workspace and exercise its map with bounded local tile fixtures.
        empire_vector_requests = []
        empire_terrain_requests = []
        # Valid flat sea-level Terrarium tile plus one deterministic OHM boundary feature.
        terrain_image = Image.new("RGBA", (256, 256), (128, 128, 128, 255))
        terrain_buffer = io.BytesIO()
        terrain_image.save(terrain_buffer, format="PNG")
        empty_png = terrain_buffer.getvalue()
        flag_image = Image.new("RGB", (64, 40), (200, 0, 0))
        flag_buffer = io.BytesIO()
        flag_image.save(flag_buffer, format="PNG")
        flag_png = flag_buffer.getvalue()
        empire_tile = mapbox_vector_tile.encode([{"name": "boundaries", "features": [{
            "id": 987654,
            "geometry": {"type": "Polygon", "coordinates": [[(0,0),(4096,0),(4096,4096),(0,4096),(0,0)]]},
            "properties": {"osm_id": 987654, "wikidata": "Q123", "border_type": "empire",
                           "start_decdate": -3000, "end_decdate": 3000, "name": "Fixture Empire"}
        }]}], default_options={"quantize_bounds": (0,0,4096,4096), "extents": 4096})
        # Keep the Empire test deterministic: supply a minimal valid
        # MapLibre style, then separately record its OHM boundary/terrain requests.
        page.route("https://tiles.openfreemap.org/styles/liberty",
                   lambda route: route.fulfill(status=200, content_type="application/json",
                       body='{"version":8,"sources":{},"layers":[{"id":"background","type":"background","paint":{"background-color":"#111111"}}]}'))
        page.route("https://vtiles.openhistoricalmap.org/maps/ohm_admin/**",
                   lambda route: (empire_vector_requests.append(route.request.url), route.fulfill(status=200, content_type="application/x-protobuf", body=empire_tile)))
        page.route("https://elevation-tiles-prod.s3.amazonaws.com/**",
                   lambda route: (empire_terrain_requests.append(route.request.url), route.fulfill(status=200, content_type="image/png", body=empty_png)))
        page.route("**/api/empire/cliopatria**", lambda route: route.fulfill(status=200, content_type="application/json",
                   body=json.dumps({"status":"ok","geojson":{"type":"FeatureCollection","features":[]},"snapshot_year":1991,"snapshot_offset_years":0})))
        page.route("**/api/empire/cliopatria-timeline", lambda route: route.fulfill(status=200, content_type="application/json",
                   body=json.dumps({"segments":[]})))
        polity_fixture = {"polities":{"Q123":{"name":"Fixture Empire",
            "flag":{"emblem_url":"https://context-test.local/flag.png"},
            "emblem":{"emblem_url":"https://context-test.local/flag.png","license":"CC BY 4.0","attribution":"Browser fixture"},
            "capital":{"name":"Test Capital","lon":0,"lat":0,"coordinate_date_qualified":True,"coordinate_basis":"date-qualified Wikidata coordinate"}}}}
        page.route("**/api/empire/polity-styles**", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(polity_fixture)))
        page.route("https://context-test.local/flag.png", lambda route: route.fulfill(status=200, content_type="image/png",
                   headers={"Access-Control-Allow-Origin":"*"}, body=flag_png))
        page.locator('[data-view="empire"]').click()
        try:
            page.wait_for_function("window.__contextEmpireMap && window.__contextEmpireMap.isStyleLoaded() && document.querySelector('#empire-map canvas')", timeout=12000)
        except Exception as error:
            diagnostics = page.evaluate("""() => ({
                activeView: document.querySelector('#view-empire')?.className,
                mapStatus: document.querySelector('#empire-map-status')?.textContent,
                mapSize: (() => { const e=document.querySelector('#empire-map'); return e ? {width:e.clientWidth,height:e.clientHeight,display:getComputedStyle(e).display} : null; })(),
                canvasCount: document.querySelectorAll('#empire-map canvas').length,
                empireMapAvailable: !!window.__contextEmpireMap?.getStyle,
                empireStyleLoaded: !!window.__contextEmpireMap?.isStyleLoaded?.(),
                tileProtocolInstalled: !!window.__contextTileProtocolInstalled
            })""")
            raise AssertionError(f"Empire map did not finish initialisation: {diagnostics}; console={console_messages[-15:]}; page_errors={errors[-10:]}; failed_requests={failed_requests[-10:]}") from error
        page.locator("#empire-map canvas").wait_for(state="attached", timeout=60000)
        page.wait_for_timeout(800)
        assert empire_vector_requests, "Empire map did not request the OHM boundary vector source."
        assert page.locator(".empire-map-panel .empire-timeline-panel").count() == 1
        assert page.locator(".empire-map-panel #empire-year").count() == 1
        empire_style = page.evaluate("""() => {
          const map=window.__contextEmpireMap, source=map.getStyle().sources['empire-boundaries'];
          return {promoteId:source?.promoteId, fill:map.getPaintProperty('empire-boundary-fill','fill-color')};
        }""")
        assert empire_style["promoteId"] == {"boundaries":"osm_id"}, empire_style
        assert "feature-state" in json.dumps(empire_style["fill"]), empire_style
        details_panel=page.locator(".empire-details-panel")
        collapse_button=page.locator("#empire-details-collapse")
        if not details_panel.evaluate("(el)=>el.classList.contains('is-collapsed')"):
            collapse_button.click()
        page.wait_for_function("document.querySelector('.empire-details-panel').classList.contains('is-collapsed')")
        details_box=details_panel.bounding_box()
        assert details_box and 36 <= details_box["width"] <= 52, details_box
        assert collapse_button.get_attribute("aria-expanded") == "false"
        page.wait_for_function("""() => {
          const map=window.__contextEmpireMap;
          return map?.getFeatureState({source:'empire-boundaries',sourceLayer:'boundaries',id:987654})?.display_color === '#c80000';
        }""", timeout=60000)
        assert page.locator(".empire-capital-marker img").count() >= 1
        terrain_integration = page.evaluate("""() => ({
          source:!!window.__contextEmpireMap?.getSource('empire-terrain-dem'),
          hillshade:!!window.__contextEmpireMap?.getLayer('empire-terrain-layer'),
          cacheProtocol:!!window.__contextTileProtocolInstalled
        })""")
        assert terrain_integration == {"source":True,"hillshade":True,"cacheProtocol":True}, terrain_integration
        # The same persistent IndexedDB tile cache is shared by the Situation Map
        # and Empire workspace. A cache hit correctly bypasses a second HTTP request.
        print("Empire terrain source/hillshade integration passed; remote requests observed:", len(empire_terrain_requests))
        assert page.locator("#empire-year").input_value() == page.evaluate("String(new Date().getFullYear())"), "Empire timeline must default to the current calendar year"
        page.locator("#empire-year").evaluate("(el)=>{el.value='1066';el.dispatchEvent(new Event('input',{bubbles:true}));}")
        assert page.locator("#empire-year").input_value() == "1066"
        assert page.locator("#empire-date-label").inner_text().strip() == "1066 CE"
        assert not bulk_acquisition_requests, f"Empire workspace must not start global infrastructure acquisition: {bulk_acquisition_requests}"
        empire_errors = [m["text"] for m in console_messages if "Empire map source error" in m["text"]]
        assert not empire_errors, ("Empty OHM tiles must not raise map errors", len(empire_errors), empire_errors[:3], empire_vector_requests[:2])
        assert not errors, errors
        print(json.dumps({"status": "passed", "version": health["version"],
                          "atlas_icons_registered": len(diagnostics["added"]),
                          "natural_event_and_orbital_composites": composite_clusters,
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
    TEST_DATA.cleanup()
    if server.stderr:
        server_errors = server.stderr.read()
        if server_errors:
            print("Context server stderr:\\n" + server_errors[-12000:])
