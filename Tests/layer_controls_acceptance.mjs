import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "playwright";

const port = 8790;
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
  assert.equal(health?.version, "0.8.7", "Local server must report 0.8.7.");

  browser = await chromium.launch(process.env.CONTEXT_BROWSER_CHANNEL
    ? { headless: true, channel: process.env.CONTEXT_BROWSER_CHANNEL, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }
    : { headless: true, args: ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  page.setDefaultTimeout(15000);
  const pageErrors = [];
  page.on("pageerror", error => pageErrors.push(error.message));

  const categories = [
    "Snow", "Floods", "Drought", "Manmade", "Tsunamis", "Volcanoes", "Wildfires",
    "Landslides", "Earthquakes", "Water Color", "Dust and Haze", "Severe Storms",
    "Sea and Lake Ice", "Temperature Extremes"
  ];
  const naturalItems = categories.map((category, index) => ({
    id: "layer-fixture-" + index, kind: "natural-event", category,
    title: category + " fixture event", source: "NASA EONET",
    lat: -55 + index * 8, lon: -160 + index * 22, time: new Date().toISOString()
  }));
  const floodAlert = {
    id: "weather-flood-fixture", kind: "weather-alert", category: "Flood Warning",
    title: "Flood Warning — browser acceptance fixture", headline: "Flood Warning",
    description: "Fixture alert used to verify event-type grouping and source attribution.",
    severity: "Severe", area: "Fixture area", time: new Date().toISOString(),
    effective: new Date().toISOString(), expires: new Date(Date.now() + 3600000).toISOString(),
    source: "Test National Meteorological Service", url: "https://example.invalid/flood-warning",
    lat: 5.3, lon: 18.3
  };

  await page.route("**/api/**", async route => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    let body = { status: "live", count: 0, items: [], sources: [], metrics: [], data: {} };
    if (path === "/api/health") body = { status: "ok", version: "0.8.7" };
    else if (path === "/api/natural-events") body = { status: "live", count: naturalItems.length, items: naturalItems, source: "NASA EONET" };
    else if (path === "/api/weather-alerts") body = { status: "live", count: 1, items: [floodAlert], source: "Test alert providers" };
    else if (path === "/api/earthquakes") body = { status: "live", count: 0, items: [] };
    else if (path === "/api/conflicts") body = { status: "live", count: 0, items: [] };
    else if (path === "/api/aircraft") body = { status: "live", count: 0, items: [] };
    else if (path === "/api/satellites") body = { status: "live", count: 0, items: [], group: url.searchParams.get("group") || "stations" };
    else if (path === "/api/news-rss") body = { status: "live", count: 0, items: [], source: "Fixture publisher search" };
    else if (path === "/api/countries") body = { status: "live", count: 1, items: [{ code: "UGA", name: "Uganda", region: "Sub-Saharan Africa", income: "Low income", capital: "Kampala" }] };
    else if (path === "/api/indicators") body = { status: "live", country_code: "UGA", metrics: [] };
    else if (path === "/api/fx-currencies") body = { status: "live", count: 2, items: [{ iso_code: "USD", name: "US Dollar" }, { iso_code: "UGX", name: "Ugandan Shilling" }] };
    else if (path === "/api/commodities/progress") body = { status: "ok", progress: 0, total: 0, complete: true };
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });

  await page.route("https://tiles.openfreemap.org/styles/**", route => route.fulfill({
    status: 200, contentType: "application/json",
    body: JSON.stringify({
      version: 8, name: "Context 0.8.7 layer acceptance style", sources: {},
      layers: [{ id: "background", type: "background", paint: { "background-color": "#10140f" } }]
    })
  }));
  const geocoderUrls = [];
  await page.route("https://nominatim.openstreetmap.org/**", route => {
    geocoderUrls.push(route.request().url());
    return route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify([{ lat: "0.3476", lon: "32.5825", display_name: "Kampala, Uganda" }])
    });
  });
  await page.route("https://gibs.earthdata.nasa.gov/**", route => route.abort());

  await page.goto(base, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.locator("#maplibre-map canvas").first().waitFor({ state: "visible", timeout: 45000 });
  await page.waitForFunction(() => document.querySelector("#map-loading")?.classList.contains("hidden"), null, { timeout: 45000 });
  await page.waitForFunction(() => !!window.__contextMap, null, { timeout: 15000 });
  await page.waitForFunction(() => document.querySelectorAll("#map-layer-groups > .layer-group").length === 6, null, { timeout: 15000 });

  const radiusAddress = page.locator("#radius-address");
  assert.equal(await radiusAddress.count(), 1, "Exactly one radius address input must exist.");
  assert.equal(await page.locator('input[placeholder="Paste address"]').count(), 1,
    "The single address input must use the concise Paste address placeholder.");
  await radiusAddress.fill("Kampala, Uganda");
  await page.locator("#add-radius-address").click();
  await page.waitForFunction(() => document.querySelector("#add-radius-address")?.disabled === false);
  const addressRequests = geocoderUrls.filter(url => new URL(url).searchParams.get("q") === "Kampala, Uganda");
  assert.equal(addressRequests.length, 1, "The single address input must issue exactly one geocoding request for the entered address.");
  assert.equal(await page.locator("#radius-address").inputValue(), "Kampala, Uganda");

  const groupNames = await page.locator("#map-layer-groups > .layer-group").evaluateAll(nodes =>
    nodes.map(node => node.querySelector("summary")?.textContent.trim() || node.querySelector(".layer-setting-label")?.textContent.trim())
  );
  assert.deepEqual(groupNames, ["Conflict Records", "Terrestrial Events", "Aerospace", "Ports", "Energy Infrastructure", "Comms Infrastructure"]);
  assert.equal(await page.locator("#map-layer-groups button").count(), 0, "Separate Select All / Deselect All buttons must not exist.");
  const controlScroll = await page.locator("#map-control-popover").evaluate(el => ({ overflowY: getComputedStyle(el).overflowY, scrollHeight: el.scrollHeight, clientHeight: el.clientHeight }));
  assert.equal(controlScroll.overflowY, "auto", "The expanded layer hierarchy should scroll inside the controls panel.");
  assert.ok(controlScroll.scrollHeight >= controlScroll.clientHeight, "Map controls should retain all nested categories in the scroll area.");
  assert.equal(await page.locator("#map-layer-groups details summary .layer-approved-icon").count(), 0,
    "Group headings must not display icons.");

  const terrestrialParent = page.locator('#map-layer-groups input[data-layer-key="terrestrial-events"]');
  await terrestrialParent.uncheck();
  for (const key of ["snow","floods","drought","manmade","tsunamis","volcanoes","wildfires","landslides","earthquakes","water-color","dust-haze","severe-storms","sea-lake-ice","temperature-extremes"]) {
    assert.equal(await page.locator(`#map-layer-groups input[data-layer-key="${key}"]`).isChecked(), false, key + " should follow Terrestrial Events.");
  }
  await terrestrialParent.check();
  await page.locator('#map-layer-groups input[data-layer-key="snow"]').uncheck();
  assert.equal(await terrestrialParent.evaluate(el => el.indeterminate), true, "Terrestrial Events should show partial selection.");
  await terrestrialParent.check();
  assert.equal(await page.locator('#map-layer-groups input[data-layer-key="snow"]').isChecked(), true);

  const aerospaceParent = page.locator('#map-layer-groups input[data-layer-key="aerospace"]');
  await aerospaceParent.uncheck();
  assert.equal(await page.locator('#map-layer-groups input[data-layer-key="aircraft"]').isChecked(), false);
  assert.equal(await page.locator('#map-layer-groups input[data-layer-key="satellite"]').isChecked(), false);
  await aerospaceParent.check();

  const aircraftParent = page.locator('#map-layer-groups input[data-layer-key="aircraft"]');
  await aircraftParent.uncheck();
  for (const key of ["aircraft-commercial","aircraft-private","aircraft-military","aircraft-unknown"]) {
    assert.equal(await page.locator(`#map-layer-groups input[data-layer-key="${key}"]`).isChecked(), false, key + " should follow Aircraft.");
  }
  await aircraftParent.check();
  const militaryParent = page.locator('#map-layer-groups input[data-layer-key="aircraft-military"]');
  await page.locator('#map-layer-groups input[data-layer-key="aircraft-military-bomber"]').uncheck();
  assert.equal(await militaryParent.evaluate(el => el.indeterminate), true, "Military should show partial subtype selection.");
  await militaryParent.check();

  const satelliteLabels = await page.locator("#map-layer-groups label[data-layer-key^='orbital-']").evaluateAll(labels => {
    const order = ["orbital-navigation","orbital-communications","orbital-military","orbital-other","orbital-science","orbital-weather"];
    return order.map(key => labels.find(label => label.dataset.layerKey === key)?.querySelector(".layer-setting-label")?.textContent.trim());
  });
  assert.deepEqual(satelliteLabels, [
    "Navigation","Communications","Military / Defence","Other / Unclassified",
    "Science / Technology","Weather / Earth Observation"
  ]);

  await page.waitForFunction(() => {
    const map = window.__contextMap;
    return ["ctx-terrestrial-snow","ctx-terrestrial-drought","ctx-terrestrial-manmade",
      "ctx-terrestrial-tsunami","ctx-terrestrial-landslide","ctx-terrestrial-water-color",
      "ctx-terrestrial-dust-haze","ctx-terrestrial-sea-lake-ice",
      "ctx-terrestrial-temperature-extremes","ctx-approved-flood","ctx-approved-volcano",
      "ctx-approved-wildfire","ctx-approved-earthquake","ctx-approved-weather"]
      .every(id => map.hasImage(id));
  }, null, { timeout: 20000 });

  await page.evaluate(() => {
    window.__contextMap.setCenter([18.3, 5.3]);
    window.__contextMap.setZoom(8);
  });
  await page.waitForTimeout(1200);
  const point = await page.evaluate(() => {
    const map = window.__contextMap;
    const p = map.project([18.3, 5.3]);
    const rect = document.querySelector("#maplibre-map canvas").getBoundingClientRect();
    return { x: rect.left + p.x, y: rect.top + p.y };
  });
  await page.mouse.click(point.x, point.y);
  await page.waitForFunction(() => document.querySelector("#conflict-report-dialog")?.open === true, null, { timeout: 10000 });
  const report = await page.locator("#conflict-report-body").innerText();
  assert.match(report, /Floods/);
  assert.match(report, /Test National Meteorological Service/);

  assert.deepEqual(pageErrors, [], "The map controls and event classification must not raise uncaught browser errors.");
  console.log(JSON.stringify({
    status: "passed",
    topLevelGroups: groupNames,
    terrestrialCategories: categories.length,
    parentCheckboxes: "select, deselect and indeterminate states passed",
    militarySubgroups: "partial-selection state passed",
    satelliteCategoryOrder: satelliteLabels,
    terrestrialIcons: "all requested marker icons registered",
    weatherAlertDetails: "event type and issuing source displayed",
    pageErrors
  }, null, 2));
} finally {
  if (browser) await Promise.race([browser.close(), delay(5000)]);
  if (server.exitCode === null) {
    server.kill("SIGTERM");
    await Promise.race([new Promise(resolve => server.once("exit", resolve)), delay(2000)]);
  }
}
