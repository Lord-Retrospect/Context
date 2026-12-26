import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "playwright";

const port = 8792, base = `http://127.0.0.1:${port}`;
const server = spawn("python", ["Source/App/server.py"], { cwd: process.cwd(), env: { ...process.env, CONTEXT_HOST: "127.0.0.1", CONTEXT_PORT: String(port) }, stdio: "ignore" });
let browser;
try {
  let health;
  for (let i=0;i<80;i++) { try { const r=await fetch(base+"/api/health"); if(r.ok)health=await r.json(); if(health?.version==="0.8.6")break; } catch {} await delay(250); }
  assert.equal(health?.version,"0.8.6","Server must identify as 0.8.6");
  const channel=process.env.CONTEXT_BROWSER_CHANNEL;
  browser=await chromium.launch(channel?{headless:true,channel,args:["--use-angle=swiftshader","--enable-unsafe-swiftshader"]}:{headless:true,args:["--no-sandbox","--use-gl=swiftshader","--enable-unsafe-swiftshader"]});
  const page=await browser.newPage({viewport:{width:1440,height:960}});
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto(base,{waitUntil:"domcontentloaded"});await page.waitForSelector("#dashboard-workspace [data-widget-id=map]",{timeout:20000});
  await page.waitForFunction(()=>window.__contextMap&&window.__contextMap.isStyleLoaded(),{timeout:45000});
  assert.equal(await page.title(),"Context 0.8.6 — OSINT");
  assert.equal(await page.locator("#global-activity-panel h2").innerText(),"Global Activity");
  const mapBox=await page.locator("#dashboard-workspace [data-widget-id=map]").boundingBox();
  const controlsBox=await page.locator("#dashboard-workspace [data-widget-id=map-controls]").boundingBox();
  const workspace=await page.locator("#dashboard-workspace").boundingBox();
  assert.ok(mapBox.width/workspace.width>=0.8,"Default map panel must occupy at least 80% of dashboard width");
  assert.ok(mapBox.height>=page.viewportSize().height*0.8,"Default map panel must occupy at least 80% of viewport height");
  assert.ok(controlsBox.width>0);
  assert.equal(await page.locator("#radius-address").count(),1);
  assert.equal(await page.locator("#add-radius-address").count(),1);
  assert.equal(await page.locator("#clear-radii").count(),1);
  for(const id of ["#export-coordinates","#clear-export-coordinates","#export-format","#export-selected"])assert.equal(await page.locator(id).count(),0);
  await page.route("https://nominatim.openstreetmap.org/search?**",async route=>{const u=new URL(route.request().url());const q=u.searchParams.get("q")||"";const n=q.includes("second")?2:1;await route.fulfill({status:200,contentType:"application/json",body:JSON.stringify([{lat:String(0+n),lon:String(30+n)}])});});
  await page.locator("#radius-address").fill("first address");await page.locator("#add-radius-address").click();
  await page.locator("#radius-address").fill("second address");await page.locator("#add-radius-address").click();
  await page.waitForFunction(()=>window.__contextMap?.getSource("context-circles")?._data?.features?.length===2);
  await page.evaluate(()=>{const s=window.__contextMap.getSource("context-event-points");s.setData({type:"FeatureCollection",features:[{type:"Feature",properties:{kind:"test"},geometry:{type:"Point",coordinates:[0,0]}}]});});
  await page.locator("#clear-radii").click();
  await page.waitForFunction(()=>window.__contextMap?.getSource("context-circles")?._data?.features?.length===0);
  assert.equal(await page.evaluate(()=>window.__contextMap.getSource("context-event-points")._data.features.length),1,"Clear must not remove unrelated map records");
  await page.setViewportSize({width:390,height:844});await page.waitForTimeout(300);
  const mobileMap=await page.locator("#dashboard-workspace [data-widget-id=map]").boundingBox();
  const mobileWorkspace=await page.locator("#dashboard-workspace").boundingBox();
  assert.ok(mobileMap.width>=mobileWorkspace.width*.95,"Map must remain full-width on mobile");
  assert.deepEqual(errors,[],"Browser must not raise uncaught page errors");
  console.log("Context 0.8.6 dashboard/radius browser acceptance passed ("+(channel||"Chromium")+")");
} finally { if(browser)await browser.close();server.kill(); }
