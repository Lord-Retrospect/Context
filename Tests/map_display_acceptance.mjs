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
      if (health?.version === "0.6.5") break;
    } catch {}
    await delay(250);
  }
  assert.equal(health?.version, "0.6.5", "Local server must report version 0.6.5.");

  const channel = process.env.CONTEXT_BROWSER_CHANNEL;
  browser = await chromium.launch(channel
    ? { headless: true, channel, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }
    : { headless: true, args: ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  page.setDefaultTimeout(15_000);
  const pageErrors = [];
  const failedRequests = [];
  const runtimeResponses = [];
  let styleRequests = 0;
  page.on("pageerror", error => pageErrors.push(error.message));
  page.on("requestfailed", request => failedRequests.push({ url: request.url(), error: request.failure()?.errorText }));
  page.on("response", response => {
    if (response.url().includes("/vendor/maplibre-gl") || response.url().endsWith(".mjs")) {
      runtimeResponses.push({ url: response.url(), status: response.status() });
    }
  });

  const availableGibsDate = new Date(Date.now() - 2 * 86400000).toISOString().slice(0, 10);
  const unavailableGibsDate = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
  const gibsRequests = [];
  const onePixelPng = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a7k0AAAAASUVORK5CYII=", "base64");
  await page.addInitScript(() => {
    localStorage.setItem("context.layerEnabled", JSON.stringify({
      earthquake: true, naturalEvents: false, conflicts: false, weatherAlerts: false,
      aircraft: false, satellites: false, stations: false
    }));
    localStorage.setItem("context.satelliteImagery", "false");
  });
  await page.route("https://cdn.jsdelivr.net/npm/satellite.js@7.2.0/**", route => route.abort());
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    let body = { status: "live", count: 0, items: [], sources: [], metrics: [], data: {} };
    if (path === "/api/health") body = { status: "ok", version: "0.6.5" };
    else if (path === "/api/earthquakes") body = {
      status: "live", count: 1,
      items: [{ id: "map-acceptance-earthquake", kind: "earthquake", title: "Map acceptance earthquake", lat: 5.2, lon: 18.2, magnitude: 4.6, time: new Date().toISOString() }]
    };
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });
  await page.route("https://gibs.earthdata.nasa.gov/**", async route => {
    const url = new URL(route.request().url());
    const day = url.searchParams.get("TIME");
    gibsRequests.push({ day, url: url.href });
    if (day === availableGibsDate) {
      await route.fulfill({ status: 200, contentType: "image/png", body: onePixelPng });
    } else {
      await route.fulfill({ status: 404, contentType: "text/plain", body: "No imagery for this date fixture." });
    }
  });
  await page.route("https://tiles.openfreemap.org/styles/**", async route => {
    styleRequests++;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        version: 8,
        name: "Context 0.6.5 map acceptance style",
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

  await page.goto(base, { waitUntil: "domcontentloaded", timeout: 60_000 });
  assert.equal(await page.evaluate(() => !!window.__contextMap), true, "MapLibre instance must be created.");
  await page.locator("#maplibre-map canvas").first().waitFor({ state: "visible", timeout: 45_000 });
  await page.waitForFunction(() => document.querySelector("#map-loading")?.classList.contains("hidden"), null, { timeout: 45_000 });
  await page.waitForFunction(() => Number((document.querySelector("#mapped-count")?.textContent || "0").replace(/,/g, "")) > 0, null, { timeout: 20_000 });
  await page.waitForFunction(() => (window.__contextMapDebug?.().feedCounts?.earthquake || 0) > 0, null, { timeout: 20_000 });

  assert.ok(runtimeResponses.some(x => x.url.includes("/vendor/maplibre-gl.mjs") && x.status === 200),
    "MapLibre main module must load locally.");
  assert.ok(runtimeResponses.some(x => x.url.includes("/vendor/maplibre-gl-worker.mjs") && x.status === 200),
    "MapLibre worker must load locally.");
  assert.ok(!runtimeResponses.some(x => x.url.includes("unpkg.com/maplibre-gl")),
    "No MapLibre runtime CDN request is permitted.");
  await page.waitForFunction(() => !!window.__contextSatelliteModuleError, null, { timeout: 10_000 });
  assert.ok(await page.evaluate(() => !!window.__contextSatelliteModuleError),
    "A blocked optional satellite dependency must be reported without aborting the map.");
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

  await page.locator("#toggle-satellite-imagery").click();
  await page.waitForFunction(date => window.__contextMapDebug?.().gibsDate === date, availableGibsDate, { timeout: 20_000 });
  assert.ok(gibsRequests.some(item => item.day === unavailableGibsDate), "NASA date resolver must detect the unavailable most-recent date.");
  assert.ok(gibsRequests.some(item => item.day === availableGibsDate), "NASA date resolver must select the next available imagery date.");
  const gibsTileCached = await page.evaluate(async () => {
    const url = window.__contextMapDebug?.().gibsProbeUrl;
    const db = await new Promise((resolve, reject) => {
      const request = indexedDB.open("context-local-cache-v1", 1);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    const record = await new Promise((resolve, reject) => {
      const request = db.transaction("datasets").objectStore("datasets").get("maptile:" + url);
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => reject(request.error);
    });
    db.close();
    return !!record?.value?.bytes?.byteLength;
  });
  assert.equal(gibsTileCached, true, "The selected NASA imagery tile must be persisted in IndexedDB.");
  const beforeReload = styleRequests;
  // Simulate a 0.6.4 poisoned persistent style-cache entry. 0.6.5 must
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

  const availableGibsRequestsBeforeReload = gibsRequests.filter(item => item.day === availableGibsDate).length;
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
  const satelliteToggle = page.locator("#toggle-satellite-imagery");
  if (!(await satelliteToggle.evaluate(element => element.classList.contains("active")))) {
    await satelliteToggle.click();
  }
  await page.waitForFunction(date => window.__contextMapDebug?.().gibsDate === date, availableGibsDate, { timeout: 20_000 });
  assert.equal(styleRequests, beforeReload, "Second load must reuse the cached style without another style fetch.");
  assert.equal(gibsRequests.filter(item => item.day === availableGibsDate).length, availableGibsRequestsBeforeReload,
    "The previously cached NASA probe tile must be reused after reload without a new provider request.");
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
    nasaTileCached: gibsTileCached,
    satelliteCdnFailureIsolated: true,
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
