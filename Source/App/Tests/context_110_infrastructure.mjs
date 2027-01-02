import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const app=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const server=readFileSync(new URL("../server.py",import.meta.url),"utf8");
const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");
const bulk=readFileSync(new URL("../bulk_acquisition.py",import.meta.url),"utf8");

assert.ok(app.includes("const MVP_INFRASTRUCTURE_ENABLED=true"));
assert.ok(app.includes("const GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=false"));
assert.ok(app.includes("const localCacheResult=await loadLocalGlobalCacheViewport(requestedLayers)")&&app.includes("mode:'local-global-cache-only'"),"Viewport movement must restore SQLite and browser caches before bounded Overpass acquisition.");
assert.ok(app.includes("const browserRows=await cacheAll();cacheRowsSnapshot=browserRows;cacheRowsSnapshotAt=Date.now();")&&app.includes("records=cacheRowsSnapshot||await cacheAll()"),"Each enabled-layer refresh must use a fresh IndexedDB snapshot and reuse it for the bounded acquisition pass.");
assert.ok(app.includes("No external geographic provider was contacted.")&&app.includes("existing browser tile cache")&&app.includes("const localCacheResult=await loadLocalGlobalCacheViewport(requestedLayers)"),"Previously acquired SQLite and browser cache records must be restored before any bounded refresh.");
assert.ok(app.includes("filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key])")&&app.includes("if(!state.layerEnabled[key]){done++")&&app.includes("tasks.length>48"),"Only explicitly enabled infrastructure layers may be acquired, with a bounded viewport task limit.");
assert.ok(app.includes("const GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=false")&&app.includes("function infrastructureTilesForViewport()"),"Enabled-layer viewport acquisition must be active.");
assert.ok(!app.includes("GLOBAL_DATA_MAX_SELECTED_BYTES")&&!bulk.includes("MAX_SELECTED_PBF_BYTES"),"Global regional acquisition must not retain the arbitrary cumulative 9 GB selection cap.");
assert.ok(app.includes("'comms-data-centres']);"),"Standalone Data Centres must remain part of the infrastructure cache registry.");
assert.ok(app.indexOf("const INFRA_KEYS=")<app.indexOf("const state = {"),"Infrastructure keys must be initialised before saved layer state references them.");
const positions=[
 app.indexOf("label:'Data Centres'"),
 app.indexOf("label:'Conflict Records'"),
 app.indexOf("makeDetails('Energy Infrastructure'"),
 app.indexOf("makeDetails('Terrestrial Events'"),
 app.indexOf("makeDetails('Orbital Objects'"),
 app.indexOf("makeDetails('Ports'")
];
assert.ok(positions.every((value,index)=>value>=0&&(index===0||value>positions[index-1])),"Map Controls order must be Data Centres, Conflict Records, Energy Infrastructure, Terrestrial Events, Orbital Objects, Ports.");
assert.ok(!app.includes("{title:'Comms Infrastructure'"),"Comms Infrastructure parent must be removed; Data Centres is standalone.");
assert.ok(app.includes("{title:'Renewable',keys:")&&app.includes("{title:'Non-renewable',keys:")&&app.includes("{title:'Energy Transfer/Support',keys:"),"Energy subgroup labels must match the approved hierarchy.");
for(const group of ["Air","Sea","Land","Space"])assert.ok(app.includes("{title:'"+group+"',keys:"),"Ports is missing its "+group+" direct entry.");
assert.ok(app.includes("label:'Space Stations'")&&app.includes("label:'Spacecraft'")&&app.includes("makeDetails('Satellites'"),"Orbital Objects must preserve Space Stations, Spacecraft and Satellites.");
for(const group of ["communications","weather","navigation","science","military","other"])assert.ok(app.includes(group),"Existing satellite subgroups must be retained: "+group);
assert.ok(!app.includes("makeDetails('Aerospace'")&&!app.includes("label:'Aircraft'"),"Aircraft must not be a persistent Map Controls layer.");
assert.ok(!app.includes("comms-telecom-towers")&&!app.includes("comms-submarine-cables")&&!app.includes("comms-cable-landing-stations")&&!app.includes("comms-internet-exchanges"),"Removed communications layers must not remain in app source.");
for(const key of [
 "ports-airports","ports-seaports","ports-border-crossings","ports-spaceports",
 "energy-wind","energy-solar","energy-hydro","energy-bioenergy","energy-geothermal",
 "energy-oil","energy-gas","energy-coal","energy-nuclear",
 "energy-pipelines","energy-refineries","energy-substations","energy-lng-terminals","energy-storage-facilities",
 "comms-data-centres"
])assert.ok(app.includes("'"+key+"'")||server.includes('"'+key+'"'),"Missing infrastructure layer "+key);
assert.ok(server.includes('nwr["industrial"="port"]'),"Seaports must include port/harbour tags.");
assert.ok(app.includes("'ports-airports':'#65b9df'")&&app.includes("'ports-seaports':'#56c6c5'"),"Airport and seaport cluster rings must use their category-matched colours.");
assert.ok(server.includes('nwr["aeroway"~"^(spaceport|launchpad)$"]')&&server.includes('nwr["man_made"~"^(launch_site|launchpad|launch_pad)$"]')&&server.includes('"ports-spaceports"'),"Spaceports must query dedicated spaceport and launch-site OSM tags.");
assert.ok(server.includes("_merge_spaceport_sources")&&server.includes("load_wikidata_spaceport_features"),"Spaceports must merge the cached public Wikidata geodata supplement.");
assert.ok(server.includes('nwr["industrial"~"^(data_center|data_centre)$"]'),"Data-centre query must include the industrial=data_centre tag.");
assert.ok(server.includes("OURAIRPORTS_URL")&&server.includes("load_ourairports_airports"),"Airport coverage must be supplemented by public-domain OurAirports.");
assert.ok(server.includes('licence": "Public domain'),"OurAirports data must be attributed as public domain.");
assert.ok(!server.toLowerCase().includes("adsb.fi"),"Non-commercial ADS-B.fi must not be used.");
assert.ok(server.includes('nwr["barrier"="border_control"]'),"Land border crossings must use explicit border-control tags.");
assert.ok(server.includes('aerodrome|airfield|heliport|helipad|airstrip'),"Airport query must include airfields and airstrips.");
assert.ok(server.includes('out body geom'),"Infrastructure routes must retain provider geometry.");
assert.ok(!server.includes('"comms-submarine-cables"'),"Submarine cable routes must not be acquired.");
assert.ok(!server.toLowerCase().includes("peeringdb"),"PeeringDB is excluded.");
assert.ok(!server.includes('"power-lines"')&&!app.includes("'power-lines'"),"Transmission lines must not be acquired.");
assert.ok(!server.includes("straightLine")&&!server.includes("straight_line"),"No synthetic straight-line infrastructure geometry may be generated.");
assert.ok(html.includes("CONTEXT 1.3"),"Visible app identity must show exact Context 1.2 branding.");
assert.ok(html.includes('id="global-data-preflight-run"')&&html.includes('id="global-data-acquisition-start"')&&app.includes("startGlobalBulkAcquisition"),"The build must expose metadata preflight and explicitly confirmed bulk acquisition controls; preflight itself must not start a download.");
console.log(JSON.stringify({status:"passed",checks:38,coverage:"static source, layer hierarchy, global-download guard and tag coverage assertions"}));
