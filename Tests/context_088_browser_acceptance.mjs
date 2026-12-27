import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {setTimeout as delay} from "node:timers/promises";
import {chromium} from "playwright";
const port=8791,base="http://127.0.0.1:"+port;
const server=spawn("python",["Source/App/server.py"],{cwd:process.cwd(),env:{...process.env,CONTEXT_HOST:"127.0.0.1",CONTEXT_PORT:String(port)},stdio:"ignore"});
let browser;
try {
 let health=null; for(let i=0;i<80;i++){try{const r=await fetch(base+"/api/health");if(r.ok)health=await r.json();if(health&&health.version==="0.8.8")break;}catch{} await delay(250);}
 assert.equal(health&&health.version,"0.8.8");
 browser=await chromium.launch(process.env.CONTEXT_BROWSER_CHANNEL?{headless:true,channel:process.env.CONTEXT_BROWSER_CHANNEL,args:["--use-angle=swiftshader","--enable-unsafe-swiftshader"]}:{headless:true,args:["--no-sandbox","--use-gl=swiftshader","--enable-unsafe-swiftshader"]});
 const page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[];page.on("pageerror",e=>errors.push(e.message));
 const now=Date.now(),events=[{id:"e1",kind:"earthquake",title:"Recent quake · M—",time:new Date(now-2*86400000).toISOString(),lat:0,lon:0},{id:"e2",kind:"earthquake",title:"Old quake",time:new Date(now-200*86400000).toISOString(),lat:1,lon:1}],conflicts=[{id:"c-old",country:"Uganda",date:"2026-01-01",title:"Older conflict"},{id:"c-new",country:"Kenya",date:"2026-12-20",title:"Newest conflict"}];
 await page.route("**/api/**",async route=>{const p=new URL(route.request().url()).pathname;let body={status:"live",count:0,items:[]};if(p==="/api/health")body={status:"ok",version:"0.8.8"};if(p==="/api/earthquakes")body={status:"live",count:events.length,items:events};if(p==="/api/conflicts")body={status:"live",count:conflicts.length,items:conflicts};if(p==="/api/natural-events"||p==="/api/weather-alerts")body={status:"live",count:0,items:[]};await route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(body)});});
 await page.route("https://tiles.openfreemap.org/styles/**",route=>route.fulfill({status:200,contentType:"application/json",body:JSON.stringify({version:8,name:"fixture",sources:{},layers:[{id:"background",type:"background",paint:{"background-color":"#10140f"}}]})}));
 await page.goto(base,{waitUntil:"domcontentloaded",timeout:60000}); await page.waitForSelector("#events-unified-stream",{state:"attached",timeout:30000}); await page.locator('[data-view="events"]').click(); await page.waitForSelector("#events-unified-stream",{state:"visible",timeout:30000}); await page.waitForFunction(()=>document.querySelector("#events-unified-stream .event-record b")?.textContent==="Recent quake · M—",{timeout:30000});
 assert.equal(await page.locator("#map-language").inputValue(),"en");
 await page.locator("#events-time-filter").selectOption("7");
 let visible=await page.locator("#events-unified-stream .event-record b").allTextContents(); assert.deepEqual(visible,["Recent quake · M—"]);
 await page.locator("#events-time-filter").selectOption("365"); visible=await page.locator("#events-unified-stream .event-record b").allTextContents(); assert.deepEqual(visible,["Recent quake · M—","Old quake"]);
 await page.locator('[data-view="overview"]').click(); await page.waitForFunction(()=>document.querySelector("#stream-conflicts .event-record b")?.textContent==="Newest conflict",{timeout:30000}); await page.locator("#conflict-group-mode").selectOption("location");
 const groups=await page.locator("#stream-conflicts .conflict-location-heading").allTextContents(); assert.deepEqual(groups,["Kenya · 1","Uganda · 1"]);
 const order=await page.locator("#stream-conflicts .event-record b").allTextContents(); assert.deepEqual(order,["Newest conflict","Older conflict"]);
 assert.deepEqual(errors,[]); console.log(JSON.stringify({status:"passed",events:"time-window filter",conflicts:"newest-first and location grouping",errors}));
} finally { if(browser)await browser.close(); if(server.exitCode===null){server.kill("SIGTERM");await Promise.race([new Promise(r=>server.once("exit",r)),delay(2000)]);} }