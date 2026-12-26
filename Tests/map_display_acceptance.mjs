import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "playwright";

const port = 8789;
const base = `http://127.0.0.1:${port}`;
const server = spawn("python", ["Source/App/server.py"], {
  cwd: process.cwd(),
  env: { ...process.env, CONTEXT_HOST: "127.0.0.1", CONTEXT_PORT: String(port) },
  stdio: "ignore",
});
let browser;
try {
  let health = null;
  for (let i = 0; i < 80; i++) {
    try {
      const response = await fetch(`${base}/api/health`);
      if (response.ok) health = await response.json();
      if (health?.version === "0.8.7") break;
    } catch {}
    await delay(250);
  }
  assert.equal(health?.version, "0.8.7", "Local server must report version 0.8.7.");

  const channel = process.env.CONTEXT_BROWSER_CHANNEL;
  browser = await chromium.launch(channel
    ? { headless: true, channel, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }
    : { headless: true, args: ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  page.setDefaultTimeout(15_000);
  const pageErrors = [];
  const consoleErrors = [];
  const failedRequests = [];
  const runtimeResponses = [];
  let styleRequests = 0;
  page.on("pageerror", error => pageErrors.push(error.message));
  page.on("console", message => { if (message.type() === "error") consoleErrors.push(message.text()); });
  page.on("requestfailed", request => failedRequests.push({ url: request.url(), error: request.failure()?.errorText }));
  page.on("response", response => {
    if (response.url().includes("/vendor/maplibre-gl") || response.url().endsWith(".mjs")) {
      runtimeResponses.push({ url: response.url(), status: response.status() });
    }
  });

  const availableGibsDate = new Date(Date.now() - 2 * 86400000).toISOString().slice(0, 10);
  const unavailableGibsDate = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
  const gibsRequests = [];
  let aircraftFetches = 0;
  let aircraftMoved = false;
  let radiusLookupRequests = 0;
  let aircraftProviderFailure = false;
  const onePixelJpeg = Buffer.from("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////2wBDAf//////////////////////////////////////////////////////////////////////////////////////wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAb/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAH/AP/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAT8Af//EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQIBAT8Af//EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQMBAT8Af//Z", "base64");
  await page.addInitScript(() => {
    localStorage.setItem("context.layerEnabled", JSON.stringify({
      earthquake: true, naturalEvents: false, conflicts: false, weatherAlerts: false,
      aircraft: true, satellite: true, stations: true
    }));
    localStorage.setItem("context.satelliteImagery", "false");
    localStorage.setItem("context.trackedAssetKey", "fixture:tracked-target");
  });
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    let body = { status: "live", count: 0, items: [], sources: [], metrics: [], data: {} };
    if (path === "/api/health") body = { status: "ok", version: "0.8.7" };
    else if (path === "/api/earthquakes") body = {
      status: "live", count: 3,
      items: [
        { id: "map-acceptance-earthquake-1", kind: "earthquake", title: "Map acceptance earthquake one", lat: 5.2, lon: 18.2, magnitude: 4.6, time: new Date().toISOString() },
        { id: "map-acceptance-earthquake-2", kind: "earthquake", title: "Map acceptance earthquake two", lat: 5.201, lon: 18.201, magnitude: 3.8, time: new Date().toISOString() },
        { id: "map-acceptance-earthquake-3", kind: "earthquake", title: "Map acceptance earthquake three", lat: 5.202, lon: 18.202, magnitude: 5.1, time: new Date().toISOString() }
      ]
    };
    else if (path === "/api/aircraft") { aircraftFetches++; body = aircraftProviderFailure ? { status: "unavailable", count: 0, source: "fixture", items: [], provider_errors: ["fixture ADS-B provider unavailable"] } : { status: "live", count: 1, source: "fixture", items: [{ id: "map-acceptance-aircraft", kind: "aircraft", callsign: "CTX071", registration: "KN123AB", aircraft_type: "A320", lat: aircraftMoved?5.35:5.25, lon: 18.25, track: 90, altitude_ft: 12000 }] }; }
    else if (path === "/api/satellites") {
      const group = new URL(route.request().url()).searchParams.get("group") || "stations";
      const omm = { OBJECT_NAME: group === "stations" ? "ISS (ZARYA)" : "TEST VISUAL SATELLITE", OBJECT_ID: "1998-067A", EPOCH: new Date().toISOString(), MEAN_MOTION: 15.00555103, ECCENTRICITY: 0.000583, INCLINATION: 51.6432, RA_OF_ASC_NODE: 351.4697, ARG_OF_PERICENTER: 130.5364, MEAN_ANOMALY: 329.6482, EPHEMERIS_TYPE: 0, CLASSIFICATION_TYPE: "U", NORAD_CAT_ID: group === "stations" ? 25544 : 43210, ELEMENT_SET_NO: 900, REV_AT_EPOCH: 29935, BSTAR: 0.0001027, MEAN_MOTION_DOT: 0.000016717, MEAN_MOTION_DDOT: 0 };
      body = { status: "live", count: 1, group, items: [omm], source_bytes: 1800, cache: "fixture" };
    }
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });
  const gibsFallbackRequests = [];
  await page.route("https://gibs.earthdata.nasa.gov/**", async route => {
    const url = new URL(route.request().url());
    const day = url.pathname.match(/\/default\/(\d{4}-\d{2}-\d{2})\//)?.[1] || null;
    gibsRequests.push({ day, url: url.href });
    if (url.pathname.includes("/1.0.0/") && url.pathname.endsWith(".xml")) {
      const xml = `<?xml version="1.0" encoding="UTF-8"?><DescribeDomainsResponse><DimensionDomain><Identifier>time</Identifier><Domain>${unavailableGibsDate}/${unavailableGibsDate}/P1D,${availableGibsDate}/${availableGibsDate}/P1D</Domain></DimensionDomain></DescribeDomainsResponse>`;
      await route.fulfill({ status: 200, contentType: "application/xml", body: xml });
      return;
    }
    if (url.pathname.includes("BlueMarble_NextGeneration")) {
      gibsFallbackRequests.push(url.href);
      await route.fulfill({ status: 200, contentType: "image/jpeg", headers: { "cache-control": "public, max-age=86400" }, body: onePixelJpeg });
      return;
    }
    const tile = url.pathname.match(/\/(\d+)\/(\d+)\/(\d+)\.jpg$/);
    const isUnavailableTile = day === availableGibsDate && tile && Number(tile[1]) >= 2 && Number(tile[3]) === 1;
    if (day === availableGibsDate && !isUnavailableTile) {
      await route.fulfill({ status: 200, contentType: "image/jpeg", headers: { "cache-control": "public, max-age=86400" }, body: onePixelJpeg });
    } else {
      await route.fulfill({ status: 404, contentType: "text/plain", body: "No imagery for this date/tile fixture." });
    }
  });
  await page.route("**nominatim.openstreetmap.org/**", async route => { radiusLookupRequests++; const q=new URL(route.request().url()).searchParams.get("q")||""; const n=q.includes("second")?2:1; await route.fulfill({status:200,contentType:"application/json",headers:{"access-control-allow-origin":"*","access-control-allow-methods":"GET, OPTIONS","access-control-allow-headers":"Accept"},body:JSON.stringify([{lat:String(0+n),lon:String(30+n)}])}); });
  await page.route("https://tiles.openfreemap.org/styles/**", async route => {
    styleRequests++;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        version: 8,
        name: "Context 0.8.7 map acceptance style",
        sources: {
          fixture: {
            type: "geojson",
            data: { type: "FeatureCollection", features: [{
              type: "Feature", geometry: { type: "Point", coordinates: [18.2, 5.2] },
              properties: { title: "Fixture" }
            }] }
          }
        },
        layers: [
          { id: "background", type: "background", paint: { "background-color": "#10140f" } },
          { id: "fixture-point", type: "circle", source: "fixture", paint: { "circle-radius": 4, "circle-color": "#ffffff" } },
          { id: "fixture-label", type: "symbol", source: "fixture", layout: { "text-field": "Fixture", "text-font": ["Open Sans Regular", "Open Sans Bold"] } }
        ]
      })
    });
  });

  const iconAssetResponse = await fetch(`${base}/assets/context-map-icons.png`);
  assert.equal(iconAssetResponse.status, 200, "Approved icon atlas must be served from the local app.");
  await page.goto(base, { waitUntil: "domcontentloaded", timeout: 60_000 });
  await page.waitForFunction(() => !!window.__contextMap, null, { timeout: 15_000 }).catch(async error => { const diagnostics = await page.evaluate(() => ({ title: document.title, readyState: document.readyState, pageText: document.body.innerText.slice(0, 1200), mapInstance: !!window.__contextMap })); console.error("Map startup diagnostics", JSON.stringify({ diagnostics, pageErrors, consoleErrors, failedRequests: failedRequests.slice(-15) })); throw error; });
  await page.locator("#maplibre-map canvas").first().waitFor({ state: "visible", timeout: 45_000 });
  await page.waitForFunction(() => document.querySelector("#map-loading")?.classList.contains("hidden"), null, { timeout: 45_000 });
  const navigation = await page.locator(".nav-item .nav-text").allTextContents();
  assert.deepEqual(navigation, ["Situation Map", "Domain Query", "Commodities", "Currency", "Statistics", "Events", "News", "Data"], "Workspace order must include Events between Statistics and News.");
  assert.equal(await page.locator(".nav-item kbd").count(), 0, "Workspace page numbering must be removed.");
  assert.equal(await page.locator("#map-language").inputValue(), "en", "English must be the default map-label language.");
  await page.waitForFunction(() => document.querySelector("#events-report-panels")?.children.length === 3, null, { timeout: 10_000 });
  const pageStructure = await page.evaluate(() => ({
    eventPanels: [...document.querySelectorAll("#events-report-panels > .event-panel")].map(x => x.dataset.panelId),
    conflictInMap: !!document.querySelector("#view-overview #stream-conflicts"),
    eventReportsInMap: ["stream-earthquakes","stream-natural","stream-weather"].filter(id => document.querySelector("#view-overview #" + id)).length,
    summaryInteractiveDescendants: [...document.querySelectorAll("summary")].filter(summary => summary.querySelector("a,button,input,select,textarea,[tabindex]")).length,
    trackingVisible: !document.querySelector("#stop-active-tracking")?.hidden,
    importPanel: !!document.querySelector("#infra-import-submit")
  }));
  assert.deepEqual(pageStructure.eventPanels.sort(), ["earthquakesPanel","natural-events","weather-alerts"].sort(), "Events workspace must contain the three terrestrial report panels.");
  assert.equal(pageStructure.conflictInMap, true, "Conflict reports must remain in Situation Map.");
  assert.equal(pageStructure.eventReportsInMap, 0, "Terrestrial reports must not remain in Situation Map.");
  assert.equal(pageStructure.summaryInteractiveDescendants, 0, "Disclosure summaries must not contain interactive descendants.");
  assert.equal(pageStructure.trackingVisible, true, "Persisted tracking state must have a visible stop control.");
  assert.equal(pageStructure.importPanel, true, "Offline infrastructure import panel must be present.");
  await page.locator("#reset-map").click();
  await page.waitForFunction(() => localStorage.getItem("context.trackedAssetKey") === null, null, { timeout: 5_000 });

  try { await page.waitForFunction(() => Number((document.querySelector("#mapped-count")?.textContent || "0").replace(/,/g, "")) > 0, null, { timeout: 20_000 }); }
  catch (error) { const diagnostics = await page.evaluate(() => ({ mapped: document.querySelector("#mapped-count")?.textContent, iconPresent: window.__contextMap?.hasImage("ctx-approved-commercial"), render: window.__contextRenderDebug, iconRegistration: window.__contextIconDiagnostics, imagePresence:["commercial","private","military","unknown","satellite","space-station","conflict","earthquake","wildfire","volcano","flood","natural-event","weather","mixed-events","mixed-assets"].map(x=>[x,window.__contextMap?.hasImage("ctx-approved-"+x)]), feeds: window.__contextMapDebug?.().feedCounts, layers: window.__contextMap?.getStyle?.().layers?.map(x=>x.id).filter(x=>x.includes("context-")) })); console.error("Map render diagnostics", JSON.stringify(diagnostics)); console.error("Browser errors", JSON.stringify({pageErrors,consoleErrors,failedRequests:failedRequests.slice(-15)})); throw error; }
  const dashboardGeometry=await page.evaluate(()=>{const map=document.querySelector('[data-widget-id="map"]').getBoundingClientRect(),controls=document.querySelector('[data-widget-id="map-controls"]').getBoundingClientRect(),workspace=document.querySelector('#dashboard-workspace').getBoundingClientRect();return{map:{left:map.left,right:map.right,width:map.width,height:map.height},controls:{left:controls.left,right:controls.right,width:controls.width,height:controls.height},workspace:{right:workspace.right}};});
  console.log("Dashboard geometry", JSON.stringify(dashboardGeometry));
  assert.ok(dashboardGeometry.controls.right>=dashboardGeometry.workspace.right-3,"Map Configuration must sit at the right edge of the dashboard.");
  assert.ok(Math.abs(dashboardGeometry.map.right-dashboardGeometry.controls.left)<18,"Map and controls must occupy adjacent columns without a blank gap.");
  assert.ok(dashboardGeometry.map.width>dashboardGeometry.controls.width*2,"The map must receive the majority of the available width.");
  assert.ok(dashboardGeometry.map.width/(dashboardGeometry.workspace.right-dashboardGeometry.map.left)>=0.8,"Default Global Activity map must occupy at least 80% of the dashboard width.");
  assert.ok(dashboardGeometry.map.height>=page.viewportSize().height*0.8,"Default Global Activity panel must occupy at least 80% of the viewport height.");
  assert.ok(Math.abs(dashboardGeometry.map.height-dashboardGeometry.controls.height)<24,"Map and controls must stretch to the same row height without leaving a blank region below the map.");
  assert.equal(await page.locator('[data-widget-id="map"] .widget-drag-handle').count(),1,"Global Activity must retain a drag handle.");
  assert.equal(await page.locator('[data-widget-id="map"] .widget-resize-handle').count(),1,"Global Activity must retain a resize handle.");
  const controlsTarget=await page.locator('[data-widget-id="map-controls"]').boundingBox();
  const dragGrip=await page.locator('[data-widget-id="map"] .widget-drag-handle').boundingBox();
  await page.mouse.move(dragGrip.x+dragGrip.width/2,dragGrip.y+dragGrip.height/2);await page.mouse.down();await page.mouse.move(controlsTarget.x+controlsTarget.width/2,controlsTarget.y+controlsTarget.height*.8,{steps:8});await page.mouse.up();
  const draggedOrder=await page.evaluate(()=>JSON.parse(localStorage.getItem("context.dashboardLayout")).order);
  assert.ok(draggedOrder.indexOf("map")>draggedOrder.indexOf("map-controls"),"Global Activity must remain repositionable by dragging its header handle.");
  await page.locator("#reset-dashboard-layout").click();await page.evaluate(()=>{const el=document.querySelector('[data-widget-id="map"]');window.scrollTo(0,el.getBoundingClientRect().top+window.scrollY);});
  await page.waitForFunction(()=>document.querySelector('[data-widget-id="map"]')?.style.getPropertyValue("--widget-span")==="10");
  const resizeGrip=await page.locator('[data-widget-id="map"] .widget-resize-handle').boundingBox();
  await page.mouse.move(resizeGrip.x+resizeGrip.width/2,resizeGrip.y+resizeGrip.height/2);await page.mouse.down();await page.mouse.move(resizeGrip.x+resizeGrip.width/2+90,resizeGrip.y+resizeGrip.height/2+10,{steps:8});await page.mouse.up();
  const resized=await page.evaluate(()=>({mapSpan:document.querySelector('[data-widget-id="map"]').style.getPropertyValue("--widget-span"),controlsSpan:document.querySelector('[data-widget-id="map-controls"]').style.getPropertyValue("--widget-span"),height:parseFloat(document.querySelector('[data-widget-id="map"]').style.getPropertyValue("--widget-height"))}));
  console.log("Dashboard resize result",JSON.stringify({resized,resizeGrip}));
  assert.equal(resized.mapSpan,"11","Map width resize must remain available above the 80% minimum.");assert.equal(resized.controlsSpan,"1","Controls width must adjust when the map is resized.");assert.ok(resized.height>dashboardGeometry.map.height,"Map height resize must remain available.");
  await page.locator("#reset-dashboard-layout").click();await page.evaluate(()=>window.scrollTo(0,0));
  await page.evaluate(()=>{window.__contextMap.resize();window.__contextMap.jumpTo({center:[18,5],zoom:4});});
  assert.equal(await page.locator("#radius-address").count(),1,"Radius UI must contain one address input.");
  assert.equal(await page.locator("#add-radius-address").count(),1,"Radius UI must contain one address action.");
  assert.equal(await page.locator("#clear-radii").count(),1,"Radius UI must contain one Clear action.");
  for(const id of ["#export-coordinates","#clear-export-coordinates","#export-format","#export-selected"])assert.equal(await page.locator(id).count(),0,"Coordinate/GeoJSON/KML export controls must be absent from radius UI.");
  await page.locator("#radius-address").fill("first address");await page.locator("#add-radius-address").click();
  await page.locator("#radius-address").fill("second address");await page.locator("#add-radius-address").click();
  try { await page.waitForFunction(()=>window.__contextMapDebug?.().circleCount===2,null,{timeout:15000}); } catch(error) { const diag=await page.evaluate(()=>({debug:window.__contextMapDebug?.(),address:document.querySelector("#radius-address")?.value,button:{text:document.querySelector("#add-radius-address")?.textContent,disabled:document.querySelector("#add-radius-address")?.disabled},notifications:document.body.innerText.slice(-1200),mapErrors:window.__contextMapErrors?.slice(-5)})); console.error("Radius lookup diagnostics",JSON.stringify({radiusLookupRequests,diag})); throw error; }
  await page.evaluate(()=>window.__contextMap.addSource("context-test-preservation",{type:"geojson",data:{type:"FeatureCollection",features:[{type:"Feature",properties:{kind:"test-preserved-event"},geometry:{type:"Point",coordinates:[18.2,5.2]}}]}}));
  const retainedEventCount=await page.evaluate(()=>window.__contextMap.getSource("context-test-preservation").serialize().data.features.length);
  assert.equal(retainedEventCount,1,"A separate map event record must exist before clearing radius circles.");
  await page.locator("#clear-radii").click();
  await page.waitForFunction(()=>window.__contextMapDebug?.().circleCount===0,null,{timeout:10000});
  assert.equal(await page.evaluate(()=>window.__contextMap.getSource("context-test-preservation").serialize().data.features.length),retainedEventCount,"Clearing radius circles must preserve unrelated event map records.");
  await page.evaluate(()=>{window.__contextMap.jumpTo({center:[18,5],zoom:4});window.__contextMap.resize();});await page.waitForTimeout(300);
  assert.equal(await page.locator("#map-orientation option[value='default']").textContent(),"Flat","Orientation label must read Flat.");
  const clusterKeys=await page.evaluate(()=>[
    window.__contextClusterGroupKey({kind:"conflict-event"}),
    window.__contextClusterGroupKey({kind:"weather-alert",title:"Severe Storm Warning"}),
    window.__contextClusterGroupKey({kind:"natural-event",category:"Wildfire"}),
    window.__contextClusterGroupKey({kind:"natural-event",category:"Volcano"}),
    window.__contextClusterGroupKey({kind:"natural-event",category:"Flood"}),
    window.__contextClusterGroupKey({kind:"aircraft",operator:"Example Airlines",callsign:"EX123"}),
    window.__contextClusterGroupKey({kind:"aircraft",military_flag:true,aircraft_type:"F16"}),
    window.__contextClusterGroupKey({kind:"satellite",name:"ISS (ZARYA)",group:"stations"}),
    window.__contextClusterGroupKey({kind:"satellite",name:"TEST SATELLITE"})
  ]);
  assert.deepEqual(clusterKeys,["conflict","weather","wildfire","volcano","flood","aircraft-commercial","aircraft-military","space-station","satellite-other"],"Different event and asset categories must map to independent cluster sources.");
  const militaryKinds=["aircraftMilitaryCargo","aircraftMilitaryBomber","aircraftMilitaryFighter","aircraftMilitaryDrone","aircraftMilitaryOther"];
  const militaryMarkers=await page.evaluate(async kinds=>{const out=[];for(const kind of kinds){const id=window.__contextIconTest.approvedIconId(kind),registered=await window.__contextIconTest.ensureMapIcon(kind,"#ef625d");out.push({kind,id,registered,hasImage:window.__contextMap.hasImage(id),cluster:window.__contextClusterGroupKey({kind:"aircraft",military_flag:true,aircraft_type:({aircraftMilitaryCargo:"C17",aircraftMilitaryBomber:"B52",aircraftMilitaryFighter:"F16",aircraftMilitaryDrone:"MQ9",aircraftMilitaryOther:"E3"})[kind]})});}return out;},militaryKinds);
  assert.equal(new Set(militaryMarkers.map(x=>x.id)).size,5,"Each military subtype must have a unique marker ID.");
  assert.ok(militaryMarkers.every(x=>x.registered===x.id&&x.hasImage&&x.cluster==="aircraft-military"),"Military subtype markers must register individually and share the general military cluster group.");
  assert.equal(await page.evaluate(()=>window.__contextIconTest.markerKind({kind:"aircraft",military_flag:true,aircraft_type:"UNLISTED"})),"aircraftMilitaryOther","Unclassified military aircraft must use the Other / Special Mission subtype.");
  assert.ok(await page.evaluate(()=>window.__contextMap.hasImage("ctx-approved-military")),"Military clusters must retain the general military icon.");
  const eventClusters=await page.evaluate(()=>["Snow","Floods","Drought","Manmade","Tsunamis","Volcanoes","Wildfires","Landslides","Earthquakes","Water Colour anomalies","Dust and Haze","Severe Storms","Sea and Lake Ice","Temperature Extremes"].map(category=>[category,window.__contextClusterGroupKey({kind:"natural-event",category})]));
  assert.equal(new Set(eventClusters.map(x=>x[1])).size,14,"All fourteen event categories must use separate cluster sources.");
  const satelliteClusters=await page.evaluate(()=>["navigation","communications","military","other","science","weather"].map(group=>window.__contextClusterGroupKey({kind:"satellite",group,name:"TEST "+group.toUpperCase()})));
  assert.deepEqual(satelliteClusters,["satellite-navigation","satellite-communications","satellite-military","satellite-other","satellite-science","satellite-weather"],"Satellite subtype cluster identities must remain distinct.");
  const viewportPlan=await page.evaluate(()=>window.__contextAircraftViewportPlan(window.__contextMap.getBounds(),{lat:5,lon:18},2));
  assert.equal(viewportPlan.length,9,"Global aircraft view must sample a 3x3 set of bounded viewport areas.");
  assert.ok(viewportPlan.every(point=>point.radius===250),"Every ADS-B query area must remain within the 250 NM provider limit.");
  await page.setViewportSize({width:390,height:844});await page.waitForTimeout(300);
  const mobileMetrics=await page.evaluate(()=>{const map=document.querySelector('[data-widget-id="map"]'),controls=document.querySelector('[data-widget-id="map-controls"]'),ws=document.querySelector("#dashboard-workspace"),style=getComputedStyle(ws),inner=ws.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight);return{mapWidth:map.getBoundingClientRect().width,controlsWidth:controls.getBoundingClientRect().width,innerWidth:inner,mapGrid:getComputedStyle(map).gridColumn,controlsGrid:getComputedStyle(controls).gridColumn};});
  assert.equal(mobileMetrics.mapGrid,"1 / -1","Global Activity map must span the full mobile dashboard row.");
  assert.equal(mobileMetrics.controlsGrid,"1 / -1","Map controls must span the full mobile dashboard row.");

  await page.setViewportSize({width:1440,height:960});await page.waitForTimeout(200);
  await page.waitForFunction(() => (window.__contextMapDebug?.().feedCounts?.earthquake || 0) > 0, null, { timeout: 20_000 });
  await page.waitForFunction(() => (window.__contextMapDebug?.().feedCounts?.earthquake || 0) === 3, null, { timeout: 20_000 });
  await page.waitForFunction(() => document.querySelectorAll("#map-legend .map-legend-approved-icon").length > 0, null, {timeout:10000});
  await page.waitForFunction(() => window.__contextMap?.hasImage("ctx-approved-earthquake") && window.__contextMap?.hasImage("ctx-approved-conflict"), null, {timeout:10000});
  await page.waitForFunction(() => (window.__contextMapDebug?.().feedCounts?.aircraft || 0) === 1, null, { timeout: 20_000 });
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().aircraftPositions[0]?.lat),5.25,"Initial aircraft fixture position must render.");
  await page.waitForFunction(()=>document.querySelector("#aircraft-map-render-status")?.textContent.includes("1 plotted / 1 returned"),null,{timeout:10000});
  // 0.8.7 Non-Terrestrial Assets Finder: incremental registration-prefix filtering.
  await page.locator("#open-non-terrestrial-finder").click();
  await page.locator('[data-asset-finder-mode="aircraft"]').click();
  const registrationSearch=page.locator("#aircraft-registration-search");
  await registrationSearch.fill("K");
  await page.locator("#aircraft-finder-results .aircraft-finder-option").waitFor({state:"visible"});
  assert.equal(await page.locator("#aircraft-finder-results .aircraft-finder-option").count(),1,"Prefix K must show KN123AB.");
  await registrationSearch.fill("KN");assert.equal(await page.locator("#aircraft-finder-results .aircraft-finder-option").count(),1);
  await registrationSearch.fill("KN1");assert.equal(await page.locator("#aircraft-finder-results .aircraft-finder-option").count(),1);
  await registrationSearch.fill("KX");assert.match(await page.locator("#aircraft-finder-status").innerText(),/No aircraft registration begins with KX/);
  await registrationSearch.fill("KN1");await page.locator("#aircraft-finder-results .aircraft-finder-option").first().click();
  assert.equal(await registrationSearch.inputValue(),"KN123AB");
  assert.equal(await page.locator("#map-center-detail").getAttribute("data-selected-asset-key"),"aircraft:map-acceptance-aircraft");
  await page.locator("#map-fullscreen").click();await page.waitForFunction(()=>document.fullscreenElement?.id==="global-activity-panel",null,{timeout:5000});
  assert.ok(await page.locator("#maplibre-map canvas").isVisible());
  await page.keyboard.press("Escape");await page.waitForFunction(()=>document.fullscreenElement===null,null,{timeout:10000});await page.waitForFunction(()=>document.querySelector("#map-fullscreen")?.textContent.trim()==="FULL SCREEN",null,{timeout:10000});
  assert.equal(await page.locator("#map-fullscreen").innerText(),"FULL SCREEN");assert.ok(await page.locator("#maplibre-map canvas").isVisible());
  await page.evaluate(()=>window.__contextMap.jumpTo({center:[18,5],zoom:2,bearing:0,pitch:0}));await page.waitForTimeout(250);
  await page.waitForFunction(() => !!window.__contextSatelliteModuleLoaded, null, { timeout: 10_000 });
  await page.waitForFunction(() => (window.__contextMapDebug?.().feedCounts?.satellite || 0) > 0, null, {timeout:15000});
  // Three overlapping events form a cluster at world zoom; inspect and select a record.
  await page.waitForFunction(() => { const map=window.__contextMap; const p=map.project([18.201,5.201]); return map.queryRenderedFeatures(p,{layers:["context-event-cluster-earthquake-circles"]}).some(f=>f.properties.point_count===3); }, null, {timeout:10000});
  const clusterPoint = await page.evaluate(() => { const map=window.__contextMap; const p=map.project([18.201,5.201]); const f=map.queryRenderedFeatures(p,{layers:["context-event-cluster-earthquake-icon"]})[0]; const countLabel=map.queryRenderedFeatures({x:p.x,y:p.y+10},{layers:["context-event-cluster-earthquake-count"]})[0]; const icon=f; return f?{x:p.x,y:p.y,count:f.properties.point_count,countLabel:!!countLabel,icon:!!icon}:null; });
  assert.ok(clusterPoint && clusterPoint.count===3 && clusterPoint.countLabel && clusterPoint.icon, "The event cluster must contain its approved icon and count label at world zoom.");
  assert.equal(await page.evaluate(()=>window.__contextMap.getPaintProperty("context-event-cluster-earthquake-circles","circle-opacity")),0,"Cluster interiors must be transparent.");
  assert.equal(await page.evaluate(()=>window.__contextMap.getPaintProperty("context-event-cluster-earthquake-circles","circle-stroke-color")),"#e3a445","Cluster outlines must use their category colour.");
  await page.locator("#maplibre-map").click({position:{x:clusterPoint.x,y:clusterPoint.y}});
  await page.waitForFunction(() => (window.__contextClusterClickDebug?.clicks || 0) > 0, null, {timeout:5000});
  await page.waitForFunction(() => (window.__contextClusterClickDebug?.leafCount || 0) > 0 || !!window.__contextClusterClickDebug?.error, null, {timeout:5000});
  const clusterClickDebug=await page.evaluate(()=>window.__contextClusterClickDebug);
  assert.ok(clusterClickDebug.hits>0, "Cluster click did not hit a rendered cluster layer: "+JSON.stringify(clusterClickDebug));
  assert.equal(clusterClickDebug.leafCount,3,"Cluster query must return all three event records: "+JSON.stringify(clusterClickDebug));
  await page.locator(".cluster-inspector").waitFor({state:"visible",timeout:10000});
  assert.equal(await page.locator(".cluster-inspector").count(),1,"One cluster click must create exactly one inspector popup.");
  assert.equal(await page.locator(".cluster-record").count(),3,"Event cluster summary must list each individual event.");
  await page.locator(".cluster-record").first().click();
  await page.locator("#conflict-report-dialog[open]").waitFor({state:"visible",timeout:10000});
  await page.locator("#close-conflict-report").click();
  await page.evaluate(()=>window.__contextMap.easeTo({center:[18.201,5.201],zoom:8,duration:0}));
  await page.waitForTimeout(500);
  const individualEvents=await page.evaluate(()=>window.__contextMap.queryRenderedFeatures(undefined,{layers:["context-event-cluster-earthquake-individual"]}).length);
  assert.ok(individualEvents>=3,"Individual event markers must be visible beyond the event cluster zoom threshold.");
  // A meaningful map-area change should trigger a fresh aircraft query without waiting for the 30-second timer.
  aircraftMoved=true;
  await page.evaluate(()=>window.__contextMap.easeTo({center:[20,5],zoom:2,duration:0}));
  await page.waitForFunction(()=>window.__contextMapDebug?.().aircraftLastQuery?.lon>19,null,{timeout:10000});
  assert.ok(aircraftFetches>=10,"Moving and zooming the map must issue multiple bounded ADS-B area requests.");
  assert.ok(await page.evaluate(()=>window.__contextMapDebug().aircraftPositions.length)>=1,"Aircraft positions must remain present when zooming out.");
  await page.evaluate(()=>window.__contextMap.easeTo({center:[20,5],zoom:2,duration:0}));
  await page.waitForFunction(()=>window.__contextMapDebug?.().aircraftLastQuery?.areas?.length===9,null,{timeout:15000});
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().aircraftPositions.length),1,"Zooming out must retain the last successful aircraft positions.");
  assert.ok(await page.evaluate(()=>window.__contextMapDebug().aircraftLastQuery.radius)>=25 && await page.evaluate(()=>window.__contextMapDebug().aircraftLastQuery.radius)<=250,"Viewport-derived aircraft query radius must remain within provider limits.");
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().aircraftPositions[0]?.lat),5.35,"The refreshed aircraft position must replace the previous coordinates.");
  await page.evaluate(()=>window.__contextMap.easeTo({center:[20,5],zoom:9,duration:0}));
  await page.waitForFunction(()=>window.__contextMapDebug?.().aircraftLastQuery?.areas?.length>=1,null,{timeout:15000});
  assert.ok(aircraftFetches>=3,"Zooming the map must trigger a new viewport-sized ADS-B query.");
  await page.locator('[data-view="sources"]').click();
  aircraftProviderFailure=true;
  await page.locator("#refresh-aircraft-data").click();
  await page.waitForFunction(()=>document.querySelector("#aircraft-live-status")?.textContent.includes("Retaining 1 recent aircraft positions"),null,{timeout:10000});
  await page.waitForFunction(()=>/1 plotted \/ 0 returned/.test(document.querySelector("#aircraft-map-render-status")?.textContent||""),null,{timeout:10000});
  assert.equal(await page.locator("#aircraft-list .data-row").count(),1,"A provider failure must retain the last successful Data-page results.");
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().feedCounts.aircraft),1,"A provider failure must retain the last successful map positions.");
  assert.match(await page.locator("#aircraft-map-render-status").textContent(),/1 plotted \/ 0 returned/,"The Data page must distinguish retained map markers from fresh provider-returned positions.");
  aircraftProviderFailure=false;
  await page.locator("#refresh-aircraft-data").click();
  await page.waitForFunction(()=>!document.querySelector("#aircraft-live-status")?.textContent.includes("provider unavailable"),null,{timeout:10000});
  await page.locator('[data-view="overview"]').click();

  assert.deepEqual(await page.locator("#map-style option").evaluateAll(o=>o.map(x=>x.value)),["liberty","dark","positron","bright","fiord","satellite"]);
  assert.deepEqual(await page.locator("#map-orientation option").evaluateAll(o=>o.map(x=>x.value)),["default","globe"]);
  await page.locator("#map-orientation").selectOption("default");
  await page.waitForFunction(()=>window.__contextMapDebug?.().viewMode==="default"&&window.__contextMap.getPitch()<1);
  await page.locator("#map-orientation").selectOption("globe");
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().viewMode),"globe");
  await page.locator("#map-orientation").selectOption("default");
  await page.locator("#map-language").selectOption("local");
  assert.equal(await page.evaluate(()=>localStorage.getItem("context.mapLanguage")),"local","Local-name language selection must persist.");
  await page.locator("#map-language").selectOption("en");
  assert.equal(await page.evaluate(()=>localStorage.getItem("context.mapLanguage")),"en","English language selection must persist.");
  await page.locator("#map-overlay").selectOption("terrain");
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().overlay),"terrain");
  assert.equal(await page.evaluate(()=>!!window.__contextMap.getLayer("context-hillshade")),true);
  assert.equal(await page.evaluate(()=>window.__contextMap.getTerrain?.()||null),null,"Terrain shading must not also activate 3D terrain geometry.");
  await page.locator("#map-overlay").selectOption("bathymetry");
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().overlay),"bathymetry");
  assert.equal(await page.evaluate(()=>!!window.__contextMap.getLayer("context-hillshade")),false);
  assert.equal(await page.evaluate(()=>!!window.__contextMap.getLayer("context-gebco-layer")),true);
  await page.locator("#map-orientation").selectOption("globe");
  for (const style of ["liberty","bright","positron","fiord","dark"]) {
    await page.locator("#map-style").selectOption(style);
    await page.waitForFunction(styleName=>window.__contextMapDebug?.().style===styleName&&window.__contextMapDebug?.().styleDefinitionReady,style);
    assert.ok(await page.evaluate(()=>window.__contextStylePerformance.samples.length)>0,"Style changes must record transition timing.");
    assert.equal(await page.evaluate(()=>window.__contextMapDebug().viewMode),"globe","Basemap changes must retain Globe Projection.");
    assert.equal(await page.evaluate(()=>window.__contextMapDebug().overlay),"bathymetry","Basemap changes must retain the selected overlay.");
    assert.equal(await page.evaluate(()=>!!window.__contextMap.getLayer("context-gebco-layer")),true,"GEBCO overlay must be reinstalled after a style change.");
    const liveCounts=await page.evaluate(()=>window.__contextMapDebug().feedCounts);
    assert.equal(liveCounts.earthquake,3,"Earthquake feed must remain populated across basemap changes.");
    assert.equal(liveCounts.aircraft,1,"Aircraft feed must remain populated across basemap changes.");
    assert.ok(liveCounts.satellite>0,"Orbital feed must remain populated across basemap changes.");
  }
  await page.locator("#map-overlay").selectOption("none");
  assert.equal(await page.evaluate(()=>window.__contextMapDebug().overlay),"none");
  await page.locator("#map-orientation").selectOption("default");


  assert.ok(runtimeResponses.some(x => x.url.includes("/vendor/maplibre-gl.mjs") && x.status === 200),
    "MapLibre main module must load locally.");
  assert.ok(runtimeResponses.some(x => x.url.includes("/vendor/maplibre-gl-worker.mjs") && x.status === 200),
    "MapLibre worker must load locally.");
  assert.ok(!runtimeResponses.some(x => x.url.includes("unpkg.com/maplibre-gl")),
    "No MapLibre runtime CDN request is permitted.");
  await page.waitForFunction(() => !!window.__contextSatelliteModuleLoaded, null, { timeout: 10_000 });
  assert.ok(await page.evaluate(() => !!window.__contextSatelliteModuleLoaded),
    "Satellite.js must load from the packaged local vendor module.");
  assert.ok(!runtimeResponses.some(x => x.url.includes("cdn.jsdelivr.net/npm/satellite.js")),
    "Satellite propagation must not depend on a runtime CDN request.");
  assert.ok(styleRequests >= 1, "The initial base style must be requested.");
  const cached = await page.evaluate(async () => {
    const db = await new Promise((resolve, reject) => {
      const request = indexedDB.open("context-local-cache-v1", 1);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    const record = await new Promise((resolve, reject) => {
      const request = db.transaction("datasets").objectStore("datasets").get("maptile:https://tiles.openfreemap.org/styles/dark");
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => reject(request.error);
    });
    db.close();
    return !!record?.value?.bytes?.byteLength;
  });
  assert.equal(cached, true, "Base style bytes must be persisted in IndexedDB.");

  // Return to the app's initial viewport so the reload cache check compares identical tile coordinates.
  await page.evaluate(()=>window.__contextMap.jumpTo({center:[18,5],zoom:2,bearing:0,pitch:0}));
  await page.waitForTimeout(250);
  await page.locator("#map-style").selectOption("satellite");
  await page.waitForFunction(date => window.__contextMapDebug?.().gibsDate === date, availableGibsDate, { timeout: 20_000 });
  assert.ok(gibsRequests.some(item => item.day === unavailableGibsDate), "NASA date resolver must detect the unavailable most-recent date.");
  assert.ok(gibsRequests.some(item => item.day === availableGibsDate), "NASA date resolver must select the next available imagery date.");
  await page.waitForFunction(() => !!window.__contextMap?.getLayer("context-nasa-satellite-layer"), null, {timeout:10000});
  const probeUrl=await page.evaluate(()=>window.__contextMapDebug?.().gibsProbeUrl);
  for(let attempt=0;attempt<30&&!gibsRequests.some(item=>item.day===availableGibsDate&&item.url!==probeUrl);attempt++)await page.waitForTimeout(100);
  const actualGibsTileUrls=gibsRequests.filter(item=>item.day===availableGibsDate&&item.url!==probeUrl).map(item=>item.url);
  assert.ok(actualGibsTileUrls.length>0,"NASA imagery layer must request at least one viewport tile, not just its availability probe.");
  await page.waitForFunction(() => (window.__contextGibsTileFallbacks||[]).length>0, null, {timeout:10000});
  const cachedGibsTileUrl = await page.waitForFunction(async urls => {
    const db = await new Promise((resolve, reject) => {
      const request = indexedDB.open("context-local-cache-v1", 1);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    for (const url of urls) {
      const record = await new Promise((resolve, reject) => {
        const request = db.transaction("datasets").objectStore("datasets").get("maptile:" + url);
        request.onsuccess = () => resolve(request.result || null);
        request.onerror = () => reject(request.error);
      });
      if (record?.value?.bytes?.byteLength) { db.close(); return url; }
    }
    db.close();
    return null;
  },actualGibsTileUrls,{timeout:15000}).then(handle=>handle.jsonValue());
  assert.ok(cachedGibsTileUrl, "At least one visible NASA imagery tile must be persisted in IndexedDB. Requested tiles: "+actualGibsTileUrls.join(" | "));
  const beforeReload = styleRequests;
  // Simulate a 0.6.4 poisoned persistent style-cache entry. 0.7.0 must
  // repair it in memory and rewrite only this style record, without clearing IndexedDB.
  await page.evaluate(async () => {
    const db = await new Promise((resolve, reject) => {
      const request = indexedDB.open("context-local-cache-v1", 1);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    const tx = db.transaction("datasets", "readwrite");
    const store = tx.objectStore("datasets");
    const request = store.get("maptile:https://tiles.openfreemap.org/styles/dark");
    const record = await new Promise((resolve, reject) => {
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    const definition = JSON.parse(new TextDecoder().decode(record.value.bytes));
    const label = definition.layers.find(layer => layer.id === "fixture-label");
    label.layout["text-font"] = [true];
    record.value.bytes = new TextEncoder().encode(JSON.stringify(definition));
    record.value.byteLength = record.value.bytes.byteLength;
    store.put(record);
    await new Promise((resolve, reject) => {
      tx.oncomplete = resolve;
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error || new Error("Cache-poison fixture transaction aborted."));
    });
    db.close();
  });

  const availableGibsRequestsBeforeReload = gibsRequests.length;
  await page.reload({ waitUntil: "domcontentloaded", timeout: 60_000 });
  await page.locator("#maplibre-map canvas").first().waitFor({ state: "visible", timeout: 45_000 });
  await page.waitForFunction(() => document.querySelector("#map-loading")?.classList.contains("hidden"), null, { timeout: 45_000 });
  await page.waitForFunction(() =>
    Number((document.querySelector("#mapped-count")?.textContent || "0").replace(/,/g, "")) > 0 &&
    (window.__contextMapDebug?.().feedCounts?.earthquake || 0) > 0,
    null, { timeout: 20_000 });
  const repairedFonts = await page.evaluate(async () => {
    const db = await new Promise((resolve, reject) => {
      const request = indexedDB.open("context-local-cache-v1", 1);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    const record = await new Promise((resolve, reject) => {
      const request = db.transaction("datasets").objectStore("datasets").get("maptile:https://tiles.openfreemap.org/styles/dark");
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => reject(request.error);
    });
    db.close();
    const style = JSON.parse(new TextDecoder().decode(record.value.bytes));
    return style.layers.filter(layer => layer.layout?.["text-font"]).every(layer =>
      Array.isArray(layer.layout["text-font"]) && layer.layout["text-font"].every(font => typeof font === "string"));
  });
  assert.equal(repairedFonts, true, "A poisoned cached boolean text-font must be repaired to strings before MapLibre reads it.");
  assert.equal(await page.locator("#map-style").inputValue(), "satellite", "The selected satellite basemap must persist after reload.");
  await page.waitForFunction(date => window.__contextMapDebug?.().gibsDate === date, availableGibsDate, { timeout: 20_000 });
  assert.equal(styleRequests, beforeReload, "Second load must reuse the cached style without another style fetch.");
  assert.equal(gibsRequests.slice(availableGibsRequestsBeforeReload).some(item=>item.url===actualGibsTileUrls[0]),false,
    "The previously cached visible NASA tile must be reused after reload without a new provider request.");
  assert.ok(!pageErrors.some(x => /Uncaught ReferenceError|Cannot read properties of undefined/.test(x)),
    "Map startup must not produce an uncaught application error.");

  console.log(JSON.stringify({
    status: "passed",
    serverVersion: health.version,
    localMapLibre: true,
    localWorker: true,
    mapCanvas: true,
    mapDataLayerRecords: await page.locator("#mapped-count").innerText(),
    baseStyleCacheWritten: cached,
    baseStyleReusedOnReload: true,
    nasaAvailableDate: availableGibsDate,
    nasaTileCached: !!cachedGibsTileUrl, cachedGibsTileUrl,
    satelliteJsLocalBundle: true,
    pageErrors,
    failedRequests
  }, null, 2));
} finally {
  if (browser) await Promise.race([browser.close(), delay(5000)]);
  if (server.exitCode === null) {
    server.kill("SIGTERM");
    await Promise.race([new Promise(resolve => server.once("exit", resolve)), delay(2000)]);
  }
}
