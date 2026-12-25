import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "playwright";

const port = 8788;
const base = `http://127.0.0.1:${port}`;
const server = spawn("python", ["Source/App/server.py"], {
  cwd: process.cwd(),
  env: { ...process.env, CONTEXT_HOST: "127.0.0.1", CONTEXT_PORT: String(port) },
  stdio: "ignore",
});

const stationOmm = {
  OBJECT_NAME: "ISS (ZARYA)",
  OBJECT_ID: "1998-067A",
  EPOCH: new Date().toISOString(),
  MEAN_MOTION: 15.00555103,
  ECCENTRICITY: 0.000583,
  INCLINATION: 51.6432,
  RA_OF_ASC_NODE: 351.4697,
  ARG_OF_PERICENTER: 130.5364,
  MEAN_ANOMALY: 329.6482,
  EPHEMERIS_TYPE: 0,
  CLASSIFICATION_TYPE: "U",
  NORAD_CAT_ID: 25544,
  ELEMENT_SET_NO: 900,
  REV_AT_EPOCH: 29935,
  BSTAR: 0.0001027,
  MEAN_MOTION_DOT: 0.000016717,
  MEAN_MOTION_DDOT: 0,
};

const metricsFor = (country) => {
  const name = country === "UGA" ? "Uganda" : "World";
  const population = country === "UGA" ? 51_384_894 : 8_216_360_214;
  const co2 = country === "UGA" ? 0.13686897 : 4.737237;
  const energy = country === "UGA" ? 25_169.2462 : 15_403_805.891;
  return {
    status: "live",
    country_code: country,
    retrieved_at: "2026-12-24T00:00:00Z",
    published_count: 4,
    failed_count: 0,
    metrics: [
      {
        id: "SP.POP.TOTL", label: "Population", unit: "people", category: "Demographics",
        latest: { year: 2025, value: population },
        series: [{ year: 2024, value: population * 0.99 }, { year: 2025, value: population }],
        source: "World Bank World Development Indicators",
        source_url: "https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries",
        source_note: "World Bank population source note.", source_status: "live",
      },
      {
        id: "EN.ATM.CO2E.PC", label: "CO₂ emissions per capita", unit: "t/person", category: "Environment",
        latest: { year: 2025, value: co2 },
        series: [{ year: 2024, value: co2 * 0.98 }, { year: 2025, value: co2 }],
        source: "Global Carbon Project / Our World in Data",
        source_url: "https://ourworldindata.org/grapher/co2",
        source_note: "OWID source note; Global Carbon Budget 2026.", source_status: "persistent",
      },
      {
        id: "EG.USE.PCAP.KG.OE", label: "Energy use per capita", unit: "kg oil equivalent/person", category: "Energy",
        latest: { year: 2024, value: country === "UGA" ? 503.233028 : 1891.87569 },
        series: [{ year: 2023, value: 450 }, { year: 2024, value: country === "UGA" ? 503.233028 : 1891.87569 }],
        source: "World Bank World Development Indicators (source 2)",
        source_url: "https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries",
        source_note: "IEA-sourced energy use per capita.", source_status: "live",
      },
      {
        id: "EG.USE.COMM.KT.OE", label: "Energy use (derived total)", unit: "kt oil equivalent", category: "Energy",
        latest: { year: 2024, value: energy },
        series: [{ year: 2023, value: energy * 0.97 }, { year: 2024, value: energy }],
        source: "IEA Energy Statistics Data Browser + World Bank population (derived)",
        source_url: "https://www.iea.org/data-and-statistics/data-tools/energy-statistics-data-browser",
        source_note: "Derived from same-year energy use per capita × population.", source_status: "derived",
      },
    ],
  };
};

async function waitForServer() {
  for (let i = 0; i < 80; i++) {
    try {
      const response = await fetch(`${base}/api/health`);
      if (response.ok) {
        const health = await response.json();
        if (health.version === "0.6.4") return;
        throw new Error(`Local server version mismatch: expected 0.6.4, received ${health.version || "unknown"}.`);
      }
    } catch {}
    await delay(250);
  }
  throw new Error("Local Context test server did not become ready.");
}

let browser;
try {
  await waitForServer();
  const channel = process.env.CONTEXT_BROWSER_CHANNEL;
  const launchOptions = channel
    ? { headless: true, channel, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }
    : { headless: true, args: ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader"] };
  browser = await chromium.launch(launchOptions);
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
  page.setDefaultTimeout(15_000);
  page.setDefaultNavigationTimeout(15_000);
  async function waitForResizeHeight(locator, label) {
    for (let attempt = 0; attempt < 30; attempt++) {
      const value = Number(await locator.getAttribute("data-subwidget-height"));
      if (value > 0) return value;
      await page.waitForTimeout(50);
    }
    throw new Error(`${label} did not record an independent resize height.`);
  }
  const pageErrors = [];
  const consoleErrors = [];
  const consoleWarnings = [];
  const failedRequests = [];
  const apiRequests = [];
  page.on("pageerror", error => pageErrors.push({ message: error.message, stack: error.stack || null }));
  page.on("console", message => {
    if (message.type() === "error") consoleErrors.push(message.text());
    if (message.type() === "warning") consoleWarnings.push(message.text());
  });
  page.on("requestfailed", request => failedRequests.push({ url: request.url(), error: request.failure()?.errorText }));
  const scriptResponses = [];
  page.on("response", response => { const request=response.request(); if (request.resourceType()==="script" || /\.mjs?(?:[?#]|$)/i.test(response.url())) scriptResponses.push({url:response.url(),status:response.status(),contentType:response.headers()["content-type"]||null}); });

  let worldIndicatorRequests = 0;
  await page.route("**/api/**", async route => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    apiRequests.push({ path, query: url.search });
    let body = { status: "live", count: 0, items: [], sources: [], metrics: [] };
    if (path === "/api/health") body = { status: "ok", version: "0.6.4" };
    else if (path === "/api/countries") body = {
      status: "live", count: 1,
      items: [
        { code: "UGA", name: "Uganda", region: "Sub-Saharan Africa", income: "Low income", capital: "Kampala" },
        { code: "PAK", name: "Pakistan", region: "South Asia", income: "Lower middle income", capital: "Islamabad" },
        { code: "TUR", name: "Türkiye", region: "Europe & Central Asia", income: "Upper middle income", capital: "Ankara" },
        { code: "SAU", name: "Saudi Arabia", region: "Middle East & North Africa", income: "High income", capital: "Riyadh" },
      ],
    };
    else if (path === "/api/indicators") {
      const code = url.searchParams.get("country") || "WLD";
      if (code === "WLD" && ++worldIndicatorRequests === 2) await delay(350);
      body = metricsFor(code);
    }
    else if (path === "/api/satellites") {
      const group = url.searchParams.get("group") || "stations";
      body = { status: "live", group, items: [{ ...stationOmm, OBJECT_NAME: group === "stations" ? "ISS (ZARYA)" : "TEST VISUAL SATELLITE", NORAD_CAT_ID: group === "stations" ? 25544 : 43210 }], source_bytes: 2814, cache: "provider response" };
    } else if (path === "/api/earthquakes") body = { status: "live", count: 1, items: [{ id: "eq-test-1", kind: "earthquake", title: "Test earthquake", lat: 5.2, lon: 18.2, magnitude: 4.2, time: "2026-12-24T06:00:00Z" }] };
    else if (path === "/api/natural-events") body = { status: "live", count: 1, items: [{ id: "nat-test-1", kind: "natural-event", title: "Test natural event", lat: 5.3, lon: 18.3, time: "2026-12-24T06:00:00Z" }] };
    else if (path === "/api/weather-alerts") body = { status: "live", count: 1, items: [{ id: "weather-test-1", kind: "weather-alert", title: "Test weather alert", lat: 5.4, lon: 18.4, time: "2026-12-24T06:00:00Z" }] };
    else if (path === "/api/conflicts") body = { status: "live", count: 1, items: [{ id: "conflict-test-1", kind: "conflict-event", title: "Test conflict record", country: "Uganda", lat: 5.5, lon: 18.5, date: "2026-12-24" }] };
    else if (path === "/api/aircraft") body = { status: "live", count: 1, items: [{ id: "aircraft-test-1", kind: "aircraft", callsign: "TEST01", lat: 5.6, lon: 18.6, heading: 90, track: 90, altitude: 12000 }] };
    else if (path === "/api/sources") body = { status: "live", count: 0, items: [] };
    else if (path === "/api/fx-currencies") body = {
      status: "live", count: 2,
      items: [{ iso_code: "USD", name: "US Dollar" }, { iso_code: "UGX", name: "Ugandan Shilling" }],
    };
    else if (path === "/api/weather") body = {
      status: "live", data: {
        current: { temperature_2m: 25, apparent_temperature: 26, relative_humidity_2m: 70, wind_speed_10m: 10, wind_gusts_10m: 14, weather_code: 1, time: "2026-12-24T06:00" },
        daily: { temperature_2m_max: [28], temperature_2m_min: [21], precipitation_probability_max: [20] },
      },
    };
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });

  let mapStyleNetworkRequests = 0;
  await page.route("https://tiles.openfreemap.org/styles/**", async route => {
    mapStyleNetworkRequests++;
    // Hold the style response pending to prove map creation does not depend on it.
    await delay(1800);
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        version: 8,
        name: "Context browser test style",
        sources: {
          "circle-11-fixture": {
            type: "geojson",
            data: { type: "FeatureCollection", features: [{ type: "Feature", geometry: { type: "Point", coordinates: [0, 0] }, properties: {} }] },
          },
        },
        layers: [
          { id: "background", type: "background", paint: { "background-color": "#10140f" } },
          { id: "circle-11-resolver-fixture", type: "symbol", source: "circle-11-fixture", layout: { "icon-image": "circle-11", "icon-size": 0.5, "icon-allow-overlap": true } },
        ],
      }),
    });
  });

  await page.addInitScript(() => {
    localStorage.setItem("context.layerEnabled", JSON.stringify({ "power-plants": true, "earthquake": false }));
    localStorage.setItem("context.cacheSyncFailedTasks", JSON.stringify(["power-plants:0_0_1_1", "earthquake:0_0_1_1"]));
    const seed = indexedDB.open("context-local-cache-v1", 1);
    seed.onupgradeneeded = () => seed.result.createObjectStore("datasets", { keyPath: "key" });
    seed.onsuccess = () => {
      const db = seed.result;
      const tx = db.transaction("datasets", "readwrite");
      tx.objectStore("datasets").put({
        key: "infra:power-plants:0_0_1_1",
        savedAt: Date.now(),
        value: {
          cache_bytes: 140,
          source_bytes: 80,
          geojson_bytes: 110,
          geojson: { type: "FeatureCollection", features: [{
            type: "Feature",
            properties: { osm_type: "node", osm_id: 987654, name: "Cached test power plant" },
            geometry: { type: "Point", coordinates: [18.1, 5.1] },
          }] },
        },
      });
      tx.objectStore("datasets").put({
        key: "maptile:https://gibs.earthdata.nasa.gov/test-core-tile",
        savedAt: Date.now(),
        value: { bytes: new Uint8Array([1, 2, 3]), provider: "nasa", version: "date-keyed GIBS product", expiresAt: Date.now() + 86400000 },
      });
      tx.oncomplete = () => db.close();
    };
    // Keep deterministic UI tests independent of external exchange WebSocket availability.
    class MockWebSocket {
      static CONNECTING = 0; static OPEN = 1; static CLOSING = 2; static CLOSED = 3;
      constructor(url) {
        this.url = url; this.readyState = MockWebSocket.CONNECTING;
        this.onopen = null; this.onmessage = null; this.onerror = null; this.onclose = null;
        setTimeout(() => { if (this.readyState === MockWebSocket.CONNECTING) { this.readyState = MockWebSocket.OPEN; this.onopen?.({ target: this }); } }, 0);
      }
      send() {}
      close() { if (this.readyState === MockWebSocket.CLOSED) return; this.readyState = MockWebSocket.CLOSED; this.onclose?.({ target: this }); }
      addEventListener(type, callback) { this["on" + type] = callback; }
      removeEventListener() {}
    }
    Object.defineProperty(window, "WebSocket", { value: MockWebSocket, configurable: true });
  });
  await page.addInitScript(() => { window.__contextWindowErrors = []; window.addEventListener("error", event => window.__contextWindowErrors.push({ message: event.message, filename: event.filename, lineno: event.lineno, colno: event.colno, stack: event.error?.stack || null })); });
  await page.goto(base, { waitUntil: "domcontentloaded", timeout: 60_000 });
  assert.equal(await page.evaluate(() => !!window.__contextMap), true, "MapLibre must be instantiated before the delayed style response returns.");
  assert.equal(await page.locator("#sync-now-progress-bar").count(), 1, "Sync Now must expose a real progress element.");
  try {
    await page.locator("#maplibre-map canvas").first().waitFor({ state: "visible", timeout: 45_000 });
  } catch (error) {
    console.error(JSON.stringify({ pageErrors, windowErrors: await page.evaluate(() => window.__contextWindowErrors || []), consoleErrors, consoleWarnings, failedRequests, scriptResponses, requests: await page.evaluate(() => performance.getEntriesByType("resource").map(x => ({name:x.name,initiatorType:x.initiatorType}))) }, null, 2));
    throw error;
  }
  await page.waitForFunction(() => document.querySelector("#map-loading")?.classList.contains("hidden"), null, { timeout: 45_000 });
  assert.ok(scriptResponses.some(x => x.url.includes("/vendor/maplibre-gl.mjs") && x.status === 200),
    "MapLibre must load from the packaged local vendor runtime.");
  assert.ok(scriptResponses.some(x => x.url.includes("/vendor/maplibre-gl-worker.mjs") && x.status === 200),
    "MapLibre's worker must load from the local vendor runtime.");
  assert.ok(!scriptResponses.some(x => x.url.includes("unpkg.com/maplibre-gl")),
    "MapLibre must not require a runtime CDN request.");
  await page.waitForFunction(async () => {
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
  }, null, { timeout: 20_000 });
  assert.ok(mapStyleNetworkRequests >= 1, "Initial map style should be fetched and cached once.");
  await page.waitForTimeout(450);
  await page.waitForFunction(() => document.querySelectorAll("#aircraft-list .data-row").length > 0, null, { timeout: 10_000 });
  await page.waitForFunction(() => document.querySelectorAll("#stream-earthquakes .event-record").length > 0, null, { timeout: 10_000 });
  const corePaths = ["/api/earthquakes", "/api/natural-events", "/api/weather-alerts", "/api/conflicts", "/api/aircraft"];
  for (let attempt = 0; attempt < 80 && !corePaths.every(path => apiRequests.some(x => x.path === path)); attempt++) await delay(100);
  for (const path of corePaths) assert.ok(apiRequests.some(x => x.path === path), `Core MVP feed must request ${path}.`);
  assert.ok(apiRequests.some(x => x.path === "/api/satellites" && x.query.includes("group=stations")),
    "The Space Station Finder station catalogue must load independently.");
  assert.ok(apiRequests.some(x => x.path === "/api/satellites" && x.query.includes("group=visual")),
    "The visual satellite catalogue must load when the tracked orbital-object layer is enabled.");
  assert.equal(apiRequests.filter(x => x.path === "/api/infrastructure").length, 0,
    "The core MVP must issue zero infrastructure requests, including when a saved infrastructure selection is enabled.");

  // The 0.6 map controls expose only the previously accepted core layers.
  const layerGroups = page.locator("#map-layer-groups .layer-group");
  await page.waitForFunction(() => document.querySelectorAll("#map-layer-groups .layer-group").length === 2, null, { timeout: 15_000 });
  assert.deepEqual(await layerGroups.evaluateAll(elements => elements.map(el => el.querySelector("summary")?.textContent.trim())),
    ["Events", "Aircraft & Space"]);
  assert.deepEqual(await layerGroups.evaluateAll(elements => elements.map(el => el.open)), [false, false]);
  const mapLayerText = await page.locator("#map-layer-groups").innerText();
  for (const hiddenLayer of ["Energy Infrastructure", "Comms Infrastructure", "Transport Infrastructure", "Fuel stations", "Power plants", "Submarine cables", "Airports & airfields"]) {
    assert.equal(mapLayerText.includes(hiddenLayer), false, `Deferred infrastructure control should not appear: ${hiddenLayer}`);
  }
  const migratedSelections = await page.evaluate(() => JSON.parse(localStorage.getItem("context.layerEnabled")));
  assert.equal(migratedSelections["power-plants"], false,
    "The one-time migration must deactivate saved infrastructure selections.");
  assert.equal(migratedSelections.earthquake, false,
    "The migration must preserve the user's existing core-layer selection.");
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem("context.cacheSyncFailedTasks"))),
    ["earthquake:0_0_1_1"], "The migration must remove infrastructure failure diagnostics but preserve unrelated entries.");
  await page.waitForFunction(() => localStorage.getItem("context.0.6.infrastructure-cache-cleanup") === "complete", null, { timeout: 15_000 });
  const cacheMigration = await page.evaluate(async () => {
    const db = await new Promise((resolve, reject) => { const request = indexedDB.open("context-local-cache-v1", 1); request.onsuccess = () => resolve(request.result); request.onerror = () => reject(request.error); });
    const read = db.transaction("datasets", "readonly");
    const [infra, raster] = await Promise.all([
      new Promise((resolve, reject) => { const request = read.objectStore("datasets").get("infra:power-plants:0_0_1_1"); request.onsuccess = () => resolve(request.result || null); request.onerror = () => reject(request.error); }),
      new Promise((resolve, reject) => { const request = read.objectStore("datasets").get("maptile:https://gibs.earthdata.nasa.gov/test-core-tile"); request.onsuccess = () => resolve(request.result || null); request.onerror = () => reject(request.error); })
    ]);
    db.close(); return { infra: !!infra, raster: !!raster };
  });
  assert.deepEqual(cacheMigration, { infra: false, raster: true },
    "The migration must delete infrastructure records while preserving unrelated NASA raster cache records.");
  assert.equal(apiRequests.filter(x => x.path === "/api/infrastructure").length, 0,
    "The 0.6 core MVP must issue zero infrastructure requests.");

  // Exercise the Space Station Finder with a valid OMM record and the satellite.js browser path.
  await page.locator("#find-space-station").click();
  await page.waitForFunction(() => [...(document.querySelector("#space-station-select")?.options || [])].some(option => option.value === "25544"), null, { timeout: 15_000 });
  assert.ok((await page.locator("#station-finder-status").innerText()).includes("1 stations"));
  await page.locator("#space-station-select").selectOption("25544");
  assert.ok((await page.locator("#station-finder-selected").innerText()).includes("ISS (ZARYA)"));
  await page.locator("#jump-space-station").click();
  await page.waitForTimeout(150);
  assert.ok((await page.locator("#station-finder-selected").innerText()).includes("ISS (ZARYA)"));

  // Point Weather must remain callable in the core MVP.
  await page.locator("#weather-at-centre").click({ noWaitAfter: true });
  await page.waitForFunction(() => document.querySelector("#weather-summary")?.textContent.includes("25°"), null, { timeout: 5000 });
  assert.ok(apiRequests.some(x => x.path === "/api/weather"), "Point Weather must request a forecast for the map centre.");

  // Cache migration assertions above cover selective cleanup and preservation of raster records.

  // Visibility controls must remain accessible when the synchronisation window is hidden.
  const visibilityFooter = page.locator("#map-panel, .map-panel").locator("#dashboard-layout-tools");
  await page.locator("#manage-dashboard-widgets").waitFor();
  assert.equal(await visibilityFooter.count(), 1, "Window visibility controls must live in the persistent map footer.");
  assert.equal(await page.locator("#sync-panel #dashboard-layout-tools").count(), 0, "Visibility controls must not be nested in the synchronisation window.");
  await page.locator("#manage-dashboard-widgets").click();
  const syncVisibility = page.locator('#dashboard-widget-manager [data-widget-visible="sync"]');
  await syncVisibility.waitFor();
  await syncVisibility.uncheck();
  await page.waitForFunction(() => document.querySelector("#sync-panel")?.hidden === true);
  assert.equal(await page.locator("#manage-dashboard-widgets").isVisible(), true, "The visibility control must remain available after hiding synchronisation.");
  assert.equal(await page.locator("#dashboard-widget-manager").isVisible(), true, "The widget manager must remain visible after hiding synchronisation.");
  await syncVisibility.check();
  await page.waitForFunction(() => document.querySelector("#sync-panel")?.hidden === false);
  await page.locator("#manage-dashboard-widgets").click();

  // The accepted default dashboard layout must expose independent widget controls.
  const counters = page.locator("#dashboard-metrics .metric-chip");
  assert.equal(await counters.count(), 4, "Expected four operational counters.");
  const counterIds = await counters.evaluateAll(elements => elements.map(el => el.dataset.metricId));
  assert.deepEqual(counterIds, ["earthquakes", "natural", "conflicts", "alerts"], "Operational counters must appear in the specified order.");
  for (let i = 0; i < await counters.count(); i++) {
    const chip = counters.nth(i);
    await chip.locator(".metric-drag-handle").waitFor();
    await chip.locator(".subwidget-resize-handle").waitFor();
  }
  const operationalOrder = await page.locator(".operational-tools-widget > .dashboard-subwidget").evaluateAll(elements => elements.map(el => el.dataset.subwidgetId));
  assert.deepEqual(operationalOrder, ["station-finder", "operational-counters", "point-weather"], "Station Finder and Weather Search must bracket the counters.");
  const counterResizeResults = [];
  for (let i = 0; i < await counters.count(); i++) {
    const chip = counters.nth(i);
    const beforeHeight = await chip.evaluate(el => el.getBoundingClientRect().height);
    const grip = chip.locator(".subwidget-resize-handle");
    await grip.scrollIntoViewIfNeeded();
    const gripBox = await grip.boundingBox();
    assert.ok(gripBox, `Counter ${counterIds[i]} resize handle must be visible.`);
    await page.mouse.move(gripBox.x + gripBox.width / 2, gripBox.y + gripBox.height / 2);
    await page.mouse.down();
    await page.mouse.move(gripBox.x + gripBox.width / 2, gripBox.y + gripBox.height / 2 + 30, { steps: 4 });
    await page.mouse.up();
    await waitForResizeHeight(chip, `Counter ${counterIds[i]}`);
    const afterHeight = await chip.evaluate(el => el.getBoundingClientRect().height);
    assert.ok(afterHeight > beforeHeight + 8, `Counter ${counterIds[i]} resize interaction did not change its height.`);
    counterResizeResults.push({ counter: counterIds[i], beforeHeight, afterHeight });
  }
  assert.equal(await page.locator("#dashboard-metrics > .subwidget-resize-handle").count(), 0,
    "The parent counters group must not overlap the individual counter resize handles.");
  await page.waitForFunction(ids => {
    const saved = JSON.parse(localStorage.getItem("context.dashboardSubLayout") || "{}");
    return ids.every(id => Number(saved[id]?.height) > 0);
  }, counterIds, { timeout: 5000 });
  const savedCounterLayout = await page.evaluate(() => JSON.parse(localStorage.getItem("context.dashboardSubLayout") || "{}"));
  for (const id of counterIds) assert.ok(Number(savedCounterLayout[id]?.height) > 0, `Counter ${id} resize must be saved independently.`);
  const reportPanels = page.locator(".event-reports-widget .dashboard-subwidget");
  assert.equal(await reportPanels.count(), 4, "Expected four independent event report panels.");
  const reportIds = await reportPanels.evaluateAll(elements => elements.map(el => el.dataset.subwidgetId));
  assert.deepEqual(reportIds, ["earthquakesPanel", "natural-events", "weather-alerts", "conflict-events"]);
  for (let i = 0; i < await reportPanels.count(); i++) {
    await reportPanels.nth(i).locator(".subwidget-drag-handle").waitFor();
    await reportPanels.nth(i).locator(".subwidget-resize-handle").waitFor();
  }
  const operationalPanels = page.locator('.operational-tools-widget > .dashboard-subwidget[data-subwidget-id="station-finder"], .operational-tools-widget > .dashboard-subwidget[data-subwidget-id="point-weather"]');
  assert.equal(await operationalPanels.count(), 2, "Station Finder and Weather Search must be independent operational sub-windows.");
  const operationalResizeResults = [];
  for (let i = 0; i < await operationalPanels.count(); i++) {
    const panel = operationalPanels.nth(i);
    const id = await panel.getAttribute("data-subwidget-id");
    await panel.locator(".subwidget-drag-handle").waitFor();
    const beforeHeight = await panel.evaluate(el => el.getBoundingClientRect().height);
    const grip = panel.locator(".subwidget-resize-handle");
    await grip.waitFor();
    await grip.scrollIntoViewIfNeeded();
    const gripBox = await grip.boundingBox();
    assert.ok(gripBox, `Operational panel ${id} resize handle must be visible.`);
    await page.mouse.move(gripBox.x + gripBox.width / 2, gripBox.y + gripBox.height / 2);
    await page.mouse.down();
    await page.mouse.move(gripBox.x + gripBox.width / 2, gripBox.y + gripBox.height / 2 + 45, { steps: 5 });
    await page.mouse.up();
    try {
      await waitForResizeHeight(panel, `Operational panel ${id}`);
    } catch (error) {
      const diagnostics = await panel.evaluate(el => ({
        rect: (() => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; })(),
        inlineHeight: el.style.height,
        savedHeight: el.dataset.subwidgetHeight,
        grip: (() => { const r = el.querySelector(".subwidget-resize-handle")?.getBoundingClientRect(); return r ? { x: r.x, y: r.y, width: r.width, height: r.height } : null; })(),
        dragHandle: !!el.querySelector(".subwidget-drag-handle"),
      }));
      console.error(JSON.stringify({ operationalResizeFailure: id, diagnostics }));
      throw error;
    }
    const afterHeight = await panel.evaluate(el => el.getBoundingClientRect().height);
    assert.ok(afterHeight > beforeHeight + 10, `Operational panel ${id} resize interaction did not change its height.`);
    operationalResizeResults.push({ panel: id, beforeHeight, afterHeight });
  }
  await page.waitForFunction(() => {
    const saved = JSON.parse(localStorage.getItem("context.dashboardSubLayout") || "{}");
    return Number(saved["station-finder"]?.height) > 0 && Number(saved["point-weather"]?.height) > 0;
  }, null, { timeout: 5000 });

  // Exercise independent resize interactions on all four report panels.
  const reportResizeResults = [];
  for (let i = 0; i < await reportPanels.count(); i++) {
    const report = reportPanels.nth(i);
    const beforeHeight = await report.evaluate(el => el.getBoundingClientRect().height);
    const grip = report.locator(".subwidget-resize-handle");
    await grip.scrollIntoViewIfNeeded();
    const gripBox = await grip.boundingBox();
    assert.ok(gripBox, `Report panel ${i} resize handle must be visible.`);
    await page.mouse.move(gripBox.x + gripBox.width / 2, gripBox.y + gripBox.height / 2);
    await page.mouse.down();
    await page.mouse.move(gripBox.x + gripBox.width / 2, gripBox.y + gripBox.height / 2 + 45, { steps: 5 });
    await page.mouse.up();
    await waitForResizeHeight(report, `Report panel ${reportIds[i]}`);
    const afterHeight = await report.evaluate(el => el.getBoundingClientRect().height);
    assert.ok(afterHeight > beforeHeight + 10, `Report panel ${i} resize interaction did not change its height.`);
    reportResizeResults.push({ panel: reportIds[i], beforeHeight, afterHeight });
  }

  await page.waitForFunction(ids => {
    const saved = JSON.parse(localStorage.getItem("context.dashboardSubLayout") || "{}");
    return ids.every(id => Number(saved[id]?.height) > 0);
  }, reportIds, { timeout: 5000 });
  const savedReportLayout = await page.evaluate(() => JSON.parse(localStorage.getItem("context.dashboardSubLayout") || "{}"));
  for (const id of reportIds) assert.ok(Number(savedReportLayout[id]?.height) > 0, `Report ${id} resize must be saved independently.`);

  // Exercise real pointer sorting for one counter and one report panel.
  const firstCounterHandle = counters.first().locator(".metric-drag-handle");
  const lastCounter = counters.last();
  const lastCounterBox = await lastCounter.boundingBox();
  const firstCounterBox = await firstCounterHandle.boundingBox();
  assert.ok(lastCounterBox && firstCounterBox);
  await page.mouse.move(firstCounterBox.x + firstCounterBox.width / 2, firstCounterBox.y + firstCounterBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(lastCounterBox.x + lastCounterBox.width * 0.8, lastCounterBox.y + lastCounterBox.height / 2, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(100);
  const counterOrderAfterMove = await counters.evaluateAll(elements => elements.map(el => el.dataset.metricId));
  assert.notDeepEqual(counterOrderAfterMove, counterIds, "Counter drag handle must reorder its own counter.");

  const firstReportHandle = reportPanels.first().locator(".subwidget-drag-handle");
  const secondReport = reportPanels.nth(1);
  const secondReportBox = await secondReport.boundingBox();
  const firstReportBox = await firstReportHandle.boundingBox();
  assert.ok(secondReportBox && firstReportBox);
  await page.mouse.move(firstReportBox.x + firstReportBox.width / 2, firstReportBox.y + firstReportBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(secondReportBox.x + secondReportBox.width * 0.8, secondReportBox.y + secondReportBox.height * 0.8, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(100);
  const reportOrderAfterMove = await reportPanels.evaluateAll(elements => elements.map(el => el.dataset.subwidgetId));
  assert.notDeepEqual(reportOrderAfterMove, reportIds, "Report drag handle must reorder its own panel.");

  // Group controls must preserve child choices while allowing a mixed group to be hidden and restored.
  await page.locator("#manage-dashboard-widgets").click();
  const groupLayout = await page.locator("#dashboard-widget-manager .dashboard-subvisibility-group").first().evaluate(el => ({display:getComputedStyle(el).display,flexDirection:getComputedStyle(el).flexDirection}));
  assert.equal(groupLayout.display, "flex", "Visibility groups must lay out horizontally.");
  assert.equal(groupLayout.flexDirection, "row", "Visibility group controls must flow left-to-right.");
  const operationalGroup = page.locator('#dashboard-widget-manager [data-subwidget-group="operational-tools"]');
  const pointWeatherToggle = page.locator('#dashboard-widget-manager [data-subwidget-visible="point-weather"]');
  await pointWeatherToggle.uncheck();
  assert.equal(await operationalGroup.evaluate(el => el.indeterminate), true, "Operational group must show a mixed state.");
  await operationalGroup.click();
  await page.waitForFunction(() => JSON.parse(localStorage.getItem("context.dashboardGroupHidden") || "{}")["operational-tools"] === true);
  await page.waitForFunction(() => Array.from(document.querySelectorAll(".operational-tools-widget > .dashboard-subwidget")).every(el => el.hidden));
  await operationalGroup.click();
  await page.waitForFunction(() => {
    const groups = JSON.parse(localStorage.getItem("context.dashboardGroupHidden") || "{}");
    const point = document.querySelector('.operational-tools-widget [data-subwidget-id="point-weather"]');
    const station = document.querySelector('.operational-tools-widget [data-subwidget-id="station-finder"]');
    return groups["operational-tools"] === false && point?.hidden === true && station?.hidden === false;
  });
  assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem("context.dashboardSubHidden") || "[]").includes("point-weather")), true,
    "Group hide/show must retain the individual point-weather preference.");
  await pointWeatherToggle.check();

  const eventGroup = page.locator('#dashboard-widget-manager [data-subwidget-group="event-reports"]');
  const conflictToggle = page.locator('#dashboard-widget-manager [data-subwidget-visible="conflict-events"]');
  await conflictToggle.uncheck();
  assert.equal(await eventGroup.evaluate(el => el.indeterminate), true, "Event reports group must show a mixed state.");
  await eventGroup.click();
  await page.waitForFunction(() => JSON.parse(localStorage.getItem("context.dashboardGroupHidden") || "{}")["event-reports"] === true);
  await eventGroup.click();
  await page.waitForFunction(() => {
    const groups = JSON.parse(localStorage.getItem("context.dashboardGroupHidden") || "{}");
    const conflict = document.querySelector('.event-reports-widget [data-subwidget-id="conflict-events"]');
    const quake = document.querySelector('.event-reports-widget [data-subwidget-id="earthquakesPanel"]');
    return groups["event-reports"] === false && conflict?.hidden === true && quake?.hidden === false;
  });
  await conflictToggle.check();
  await page.locator("#manage-dashboard-widgets").click();

  // Rapid style changes must settle on the last selection without losing map camera position.
  await page.evaluate(() => window.__contextMap.jumpTo({ center: [18, 5], zoom: 3, bearing: 12, pitch: 10 }));
  const cameraBeforeStyleChange = await page.evaluate(() => {
    const map = window.__contextMap, center = map.getCenter();
    return { lng: center.lng, lat: center.lat, zoom: map.getZoom(), bearing: map.getBearing() };
  });
  await page.locator("#map-style").selectOption("3d");
  await page.waitForFunction(() => { const d = window.__contextMapDebug?.(); return d?.style === "3d" && d.styleLoaded === true; }, null, { timeout: 15000 });
  await page.locator("#map-style").selectOption("bright");
  await page.locator("#map-style").selectOption("dark");
  await page.waitForFunction(() => { const d = window.__contextMapDebug?.(); return d?.style === "dark" && d.styleLoaded === true; }, null, { timeout: 15000 });
  const cameraAfterStyleChange = await page.evaluate(() => {
    const map = window.__contextMap, center = map.getCenter();
    return { lng: center.lng, lat: center.lat, zoom: map.getZoom(), bearing: map.getBearing() };
  });
  for (const key of ["lng", "lat", "zoom", "bearing"]) {
    assert.ok(Math.abs(cameraAfterStyleChange[key] - cameraBeforeStyleChange[key]) < 0.05,
      "Style changes must preserve map camera " + key + ".");
  }

  // Statistics must default to Uganda's actual World Bank ISO3 code and update when the selector changes.
  await page.locator('.nav-item[data-view="statistics"]').click();
  await page.waitForFunction(() => document.querySelector("#stats-country")?.value === "UGA", null, { timeout: 15_000 });
  await page.locator("#stats-country").selectOption("UGA");
  await page.waitForFunction(() => document.querySelector("#chart-title")?.textContent.includes("Uganda"), null, { timeout: 15_000 });
  assert.match(await page.locator("#statistics-country-brief").innerText(), /East African Community/);
  assert.match(await page.locator("#statistics-country-brief").innerText(), /African Union/);
  assert.ok(await page.locator("#indicator-grid .indicator-card").count() >= 4);
  assert.ok((await page.locator("#indicator-grid").innerText()).includes("Global Carbon Project / Our World in Data"));
  await page.locator("#chart-indicator").selectOption("EN.ATM.CO2E.PC");
  assert.ok((await page.locator("#indicator-chart").locator("xpath=..").locator(".indicator-source-note").innerText()).includes("Global Carbon Budget 2026"));
  await page.locator("#chart-indicator").selectOption("SP.POP.TOTL");
  await page.locator("#stats-country").selectOption("WLD");
  await page.waitForFunction(() => document.querySelector("#chart-title")?.textContent.includes("World"), null, { timeout: 15_000 });
  assert.ok(apiRequests.some(x => x.path === "/api/indicators" && x.query.includes("country=WLD")));
  assert.match(await page.locator("#statistics-country-brief").innerText(), /Global aggregate/);
  assert.match(await page.locator("#statistics-country-brief").innerText(), /Global population/i);
  const chartInteraction = await page.locator("#indicator-chart svg").evaluate(svg => ({
    cursor: getComputedStyle(svg).cursor,
    pointCursor: svg.querySelector("circle[tabindex]") ? getComputedStyle(svg.querySelector("circle[tabindex]")).cursor : null,
    pointCount: svg.querySelectorAll("circle[tabindex]").length,
    axisLabels: [...svg.querySelectorAll("text")].map(x => x.textContent),
    viewBox: svg.getAttribute("viewBox"),
  }));
  assert.equal(chartInteraction.cursor, "default", "The empty plot area must not use a crosshair cursor.");
  assert.equal(chartInteraction.pointCursor, "crosshair", "Only selectable data points should use the crosshair cursor.");
  assert.ok(chartInteraction.pointCount > 0, "The statistics chart should expose numeric data points.");
  assert.ok(chartInteraction.axisLabels.includes("Year"), "Statistics chart must label its X axis.");
  assert.ok(chartInteraction.axisLabels.includes("people"), "Statistics chart must label its Y axis with the indicator unit.");
  assert.ok(chartInteraction.axisLabels.some(x => /[KMB]/.test(x)), "Large Y-axis values should use compact labels to avoid crowding the unit label.");
  await page.locator("#stats-country").selectOption("PAK");
  await page.waitForFunction(() => document.querySelector("#chart-title")?.textContent.includes("Pakistan"), null, { timeout: 15_000 });
  assert.match(await page.locator("#statistics-country-brief").innerText(), /Türkiye–Saudi Arabia–Pakistan Joint Defence Agreement/);
  await page.locator("#stats-country").selectOption("TUR");
  await page.waitForFunction(() => document.querySelector("#chart-title")?.textContent.includes("Türkiye"), null, { timeout: 15_000 });
  assert.match(await page.locator("#statistics-country-brief").innerText(), /North Atlantic Treaty Organization/);
  await page.locator("#stats-country").selectOption("WLD");
  await page.waitForTimeout(25);
  await page.locator("#stats-country").selectOption("UGA");
  await page.waitForFunction(() => document.querySelector("#chart-title")?.textContent.includes("Uganda"), null, { timeout: 15_000 });
  await page.waitForTimeout(450);
  assert.ok((await page.locator("#chart-title").textContent())?.includes("Uganda"),
    "A late World response must not overwrite the latest selected country's chart.");
  await page.locator("#stats-country").selectOption("WLD");
  await page.waitForFunction(() => document.querySelector("#chart-title")?.textContent.includes("World"), null, { timeout: 15_000 });

  // Exercise every remaining primary navigation view and its principal UI surface.
  const remainingViews = ["research", "commodities", "finances", "news", "sources"];
  const initialDocumentUrl = page.url();
  const mainFrameNavigations = [];
  page.on("framenavigated", frame => { if (frame === page.mainFrame()) mainFrameNavigations.push(frame.url()); });
  for (const view of remainingViews) {
    const navTarget = page.locator(`.nav-item[data-view="${view}"]`);
    const hitTest = await navTarget.evaluate(el => { const r = el.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2, hit = document.elementFromPoint(x, y); return { rect: { x: r.x, y: r.y, width: r.width, height: r.height }, hit: hit ? { tag: hit.tagName, id: hit.id, className: String(hit.className || ""), pointerEvents: getComputedStyle(hit).pointerEvents, zIndex: getComputedStyle(hit).zIndex } : null, target: { pointerEvents: getComputedStyle(el).pointerEvents, zIndex: getComputedStyle(el).zIndex }, activeElement: document.activeElement?.outerHTML?.slice(0, 240) }; });
    console.log(JSON.stringify({ navigationHitTest: { view, ...hitTest } }));
    // These are SPA view switches, not document navigations. Do not make Playwright wait for a full-page navigation.
    await navTarget.click({ noWaitAfter: true });
    await page.waitForFunction(viewName => document.querySelector("#view-" + viewName)?.classList.contains("active"), view, { timeout: 15_000 });
    assert.equal(page.url(), initialDocumentUrl, `Switching to ${view} must not navigate away from the local application document.`);
    assert.ok(await page.locator("#view-" + view).evaluate(el => el.classList.contains("active")),
      `Primary view ${view} must become active after its navigation control is clicked.`);
  }
  assert.deepEqual(mainFrameNavigations, [], "Primary navigation must remain within the single-page application.");
  assert.ok((await page.locator("#commodity-progress-eta").innerText()).length > 0,
    "Commodities must display its progress/ETA state.");
  await page.waitForFunction(() => document.querySelector("#fx-catalogue-status")?.textContent.includes("189") ||
    document.querySelector("#fx-catalogue-status")?.textContent.toLowerCase().includes("loaded") ||
    document.querySelector("#fx-base")?.options.length > 2, null, { timeout: 5000 });
  assert.ok(await page.locator("#fx-base option").count() >= 2, "Currency converter controls must be available.");
  assert.ok(await page.locator("#news-form").count() === 1, "News discovery form must be available.");
  assert.ok(await page.locator("#saved-domain-queries").count() === 1, "Domain Query local archive must be available.");
  await page.locator('.nav-item[data-view="overview"]').click();
  await page.waitForFunction(() => document.querySelector("#view-overview")?.classList.contains("active"), null, { timeout: 15_000 });

  // Return to the map and exercise camera movement; the previous infraMoveTimer failure must not recur.
  await page.locator('.nav-item[data-view="sources"]').click();
  await page.waitForFunction(() => document.querySelector("#cache-sync-layer-breakdown")?.textContent.includes("No infrastructure layer payloads are cached yet."), null, { timeout: 15_000 });
  assert.equal((await page.locator("#cache-sync-layer-breakdown").innerText()).includes("Power plants"), false,
    "The Data page must not report infrastructure payloads after the selective cleanup.");
  assert.ok(await page.locator("#cache-infra-status").innerText().then(value => value.includes("No cached infrastructure tiles yet")),
    "The Data page must continue to expose cache diagnostics after migration.");
  assert.equal(await page.locator("#view-overview #cache-sync-layer-breakdown").count(), 0,
    "Detailed cache payload and layer diagnostics must not appear on the Situation Map.");
  await page.locator('.nav-item[data-view="overview"]').click();
  try {
    await page.waitForFunction(() => Number((document.querySelector("#mapped-count")?.textContent || "0").replace(/,/g, "")) > 0,
      null, { timeout: 10_000 });
  } catch (error) {
    const diagnostics = await page.evaluate(() => ({
      mappedCount: document.querySelector("#mapped-count")?.textContent,
      mapLoadingHidden: document.querySelector("#map-loading")?.classList.contains("hidden"),
      mapCanvasCount: document.querySelectorAll("#maplibre-map canvas").length,
      eventCounts: ["metric-quakes", "metric-natural", "metric-alerts", "metric-conflicts"].map(id => [id, document.getElementById(id)?.textContent]),
      aircraftRows: document.querySelectorAll("#aircraft-list .data-row").length,
      earthquakeRows: document.querySelectorAll("#stream-earthquakes .event-record").length,
      enabledLayers: [...document.querySelectorAll("#map-layer-groups .layer-setting-name")].map(x => ({label:x.innerText, enabled:x.querySelector("input")?.checked})),
      mapDebug: window.__contextMapDebug?.(),
      sourceFeatureCounts: window.__contextMapDebug ? (() => { const m=window.__contextMap; return null; })() : null,
    }));
    console.error("Map marker diagnostics:", JSON.stringify({diagnostics, apiRequests:apiRequests.filter(x=>["/api/aircraft","/api/earthquakes","/api/natural-events","/api/weather-alerts","/api/conflicts","/api/satellites"].includes(x.path)),pageErrors,consoleErrors,consoleWarnings}));
    throw error;
  }
  const canvas = page.locator("#maplibre-map canvas").first();
  const box = await canvas.boundingBox();
  assert.ok(box, "Map canvas must remain present after view navigation.");
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.wheel(0, -250);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 90, box.y + box.height / 2 + 35, { steps: 5 });
  await page.mouse.up();
  await page.waitForTimeout(500);
  assert.ok(!pageErrors.some(message => message.includes("infraMoveTimer")), "Map camera movement raised the old infraMoveTimer error.");
  assert.ok(!pageErrors.some(message => /Uncaught ReferenceError/.test(message)), "Browser raised an uncaught ReferenceError.");
  assert.ok(!consoleWarnings.some(message => message.includes('circle-11')), "MapLibre should resolve circle-11 before emitting a missing-image warning.");

  const initialStyleRequestCount = mapStyleNetworkRequests;
  await page.reload({ waitUntil: "domcontentloaded", timeout: 60_000 });
  await page.locator("#maplibre-map canvas").first().waitFor({ state: "visible", timeout: 45_000 });
  await page.waitForFunction(() => document.querySelector("#map-loading")?.classList.contains("hidden"), null, { timeout: 45_000 });
  assert.equal(mapStyleNetworkRequests, initialStyleRequestCount,
    "A second load must reuse the cached base style without another style network request.");

  // A failed optional satellite CDN must not prevent the base map from starting.
  const isolatedPage = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const isolatedErrors = [];
  isolatedPage.on("pageerror", error => isolatedErrors.push(error.message));
  await isolatedPage.route("https://cdn.jsdelivr.net/npm/satellite.js@7.2.0/**", route => route.abort());
  await isolatedPage.route("**/api/**", route => route.fulfill({
    status: 200, contentType: "application/json",
    body: JSON.stringify({ status: "ok", count: 0, items: [], sources: [], metrics: [], data: {} }),
  }));
  await isolatedPage.route("https://tiles.openfreemap.org/styles/**", route => route.fulfill({
    status: 200, contentType: "application/json",
    body: JSON.stringify({
      version: 8, name: "CDN isolation fixture", sources: {},
      layers: [{ id: "background", type: "background", paint: { "background-color": "#10140f" } }],
    }),
  }));
  await isolatedPage.goto(base, { waitUntil: "domcontentloaded", timeout: 60_000 });
  await isolatedPage.locator("#maplibre-map canvas").first().waitFor({ state: "visible", timeout: 45_000 });
  await isolatedPage.waitForFunction(() => document.querySelector("#map-loading")?.classList.contains("hidden"), null, { timeout: 45_000 });
  await isolatedPage.waitForFunction(() => !!window.__contextSatelliteModuleError, null, { timeout: 10_000 });
  assert.ok(await isolatedPage.evaluate(() => !!window.__contextSatelliteModuleError),
    "The blocked optional satellite CDN should be recorded without aborting the app.");
  assert.equal(await isolatedPage.evaluate(() => !!window.__contextMap), true,
    "The base map must initialise when the satellite CDN is blocked.");
  assert.equal(isolatedErrors.length, 0, "Optional satellite CDN failure must not become an uncaught page error.");
  await isolatedPage.close();

  console.log(JSON.stringify({
    status: "passed",
    mapCanvas: true,
    operationalCounters: await counters.count(),
    counterResizeResults,
    operationalResizeResults,
    counterOrderAfterMove,
    independentReportPanels: await reportPanels.count(),
    reportResizeResults,
    reportOrderAfterMove,
    statisticsCountrySwitch: ["UGA", "WLD", "PAK"],
    statisticsChartCursor: chartInteraction.cursor,
    statisticsCountryBrief: true,
    mapCoreFeedsFixtureCount: await page.locator("#mapped-count").innerText(),
    stationFinder: await page.locator("#station-finder-selected").innerText(),
    mapCameraMovement: "passed",
    pageErrors,
    apiRequests: apiRequests.length,
  }, null, 2));
} finally {
  if (browser) await Promise.race([browser.close(), delay(5000)]);
  if (server.exitCode === null) {
    server.kill("SIGTERM");
    await Promise.race([new Promise(resolve => server.once("exit", resolve)), delay(2000)]);
  }
}
