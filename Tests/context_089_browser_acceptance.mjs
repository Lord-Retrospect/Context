import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {setTimeout as delay} from "node:timers/promises";
import {chromium} from "playwright";
const port=8791,base="http://127.0.0.1:"+port;
const server=spawn("python",["Source/App/server.py"],{cwd:process.cwd(),env:{...process.env,CONTEXT_HOST:"127.0.0.1",CONTEXT_PORT:String(port)},stdio:"ignore"});
let browser;
try {
 let health=null;for(let i=0;i<80;i++){try{const r=await fetch(base+"/api/health");if(r.ok)health=await r.json();if(health&&health.version==="0.8.9")break;}catch{}await delay(250);}
 assert.equal(health&&health.version,"0.8.9");
 browser=await chromium.launch(process.env.CONTEXT_BROWSER_CHANNEL?{headless:true,channel:process.env.CONTEXT_BROWSER_CHANNEL,args:["--use-angle=swiftshader","--enable-unsafe-swiftshader"]}:{headless:true,args:["--no-sandbox","--use-gl=swiftshader","--enable-unsafe-swiftshader"]});
 const page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[];page.on("pageerror",e=>errors.push(e.message));
 await page.route("**/api/**",async route=>{const p=new URL(route.request().url()).pathname;const body=p==="/api/health"?{status:"ok",version:"0.8.9"}:{status:"live",count:0,items:[]};await route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(body)});});
 await page.route("https://tiles.openfreemap.org/styles/**",route=>route.fulfill({status:200,contentType:"application/json",body:JSON.stringify({version:8,name:"fixture",sources:{},layers:[{id:"background",type:"background",paint:{"background-color":"#10140f"}}]})}));
 await page.goto(base,{waitUntil:"domcontentloaded",timeout:60000});
 await page.waitForSelector("#view-events",{state:"attached",timeout:30000});
 assert.equal(await page.locator("#map-language").inputValue(),"en");
 await page.locator('[data-view="events"]').click();
 assert.equal(await page.locator("#view-events").evaluate(el=>el.classList.contains("active")),true);
 assert.equal(await page.locator("#events-unified-stream").count(),1);
 assert.deepEqual(await page.locator("#events-category-filter option").allTextContents(),["All Events","Earthquakes","Floods","Wildfires","Volcanoes","Severe Storms","Snow","Drought","Tsunamis","Landslides","Manmade Events","Water Colour Anomalies","Dust and Haze","Sea and Lake Ice","Temperature Extremes — Unclassified","Temperature Extreme — Hot","Temperature Extreme — Cold"]);
 assert.deepEqual(await page.locator("#events-time-filter option").allTextContents(),["One week","One month","One year"]);
 await page.locator("#events-time-filter").selectOption("365");assert.equal(await page.locator("#events-time-filter").inputValue(),"365");
 await page.locator('[data-view="overview"]').click();
 assert.equal(await page.locator("#conflict-group-mode").count(),1);
 assert.equal(await page.locator("#conflict-location-filter").count(),1);
 assert.equal(await page.locator("#conflict-type-filter").count(),1);
 assert.equal(await page.locator("#conflict-time-filter").count(),1);
 assert.equal(await page.locator("#map-control-popover").count(),1);
 assert.equal(await page.locator("#stream-conflicts").count(),1);
 assert.deepEqual(errors,[]);console.log(JSON.stringify({status:"passed",events:"unified workspace and filter controls",conflicts:"grouping control present",map:"English default and controls present",pageErrors:errors}));
} finally {if(browser)await browser.close();if(server.exitCode===null){server.kill("SIGTERM");await Promise.race([new Promise(r=>server.once("exit",r)),delay(2000)]);}}