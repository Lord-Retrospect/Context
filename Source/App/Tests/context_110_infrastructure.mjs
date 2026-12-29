import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const app=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const server=readFileSync(new URL("../server.py",import.meta.url),"utf8");
const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");

assert.ok(app.includes("const MVP_INFRASTRUCTURE_ENABLED=true"));
assert.ok(app.indexOf("const INFRA_KEYS=")<app.indexOf("const state = {"),"Infrastructure keys must be initialised before saved layer state references them.");
assert.ok(app.includes("Object.fromEntries([...INFRA_KEYS].map("),"Infrastructure keys are a Set and must be expanded before mapping saved layer values.");
const energy=app.indexOf("{title:'Energy Infrastructure'");
const comms=app.indexOf("{title:'Comms Infrastructure'");
const transport=app.indexOf("{title:'Ports'");
assert.ok(energy>=0&&comms>energy&&transport>comms,"Layer order must be Energy, Comms, Ports.");
assert.ok(app.includes("{title:'Air',keys:['ports-airports']}")&&app.includes("{title:'Sea',keys:['ports-seaports']}")&&app.includes("{title:'Land',keys:['ports-border-crossings']}"),"Ports must contain Air, Sea and Land groups.");
assert.ok(!app.includes("comms-telecom-towers")&&!app.includes("comms-submarine-cables")&&!app.includes("comms-cable-landing-stations")&&!app.includes("comms-internet-exchanges"),"Removed communications layers must not remain in app source.");
for(const key of [
 "ports-airports","ports-seaports","ports-border-crossings",
 "energy-wind","energy-solar","energy-hydro","energy-bioenergy","energy-geothermal",
 "energy-oil","energy-gas","energy-coal","energy-nuclear",
 "energy-pipelines","energy-refineries","energy-substations","energy-lng-terminals","energy-storage-facilities",
 "comms-data-centres"
]){
 assert.ok(app.includes("'"+key+"'")||server.includes('"'+key+'"'),"Missing infrastructure layer "+key);
}
assert.ok(server.includes('nwr["industrial"="port"]'),"Seaports must include port/harbour tags.");
assert.ok(server.includes("OURAIRPORTS_URL")&&server.includes("load_ourairports_airports"),"Airport coverage must be supplemented by the public-domain OurAirports dataset.");
assert.ok(server.includes('licence": "Public domain'),"OurAirports data must be attributed as public domain.");
assert.ok(!server.toLowerCase().includes("adsb.fi"),"Non-commercial ADS-B.fi must not be used.");
assert.ok(server.includes('nwr["barrier"="border_control"]'),"Land border crossings must use explicit border-control tags.");
assert.ok(server.includes('aerodrome|airfield|heliport|helipad|airstrip'),"Airport query must include airfields and airstrips.");
assert.ok(server.includes('way["man_made"="pipeline"]["substance"~"^(gas|natural_gas|oil|crude_oil|petroleum)$"]'),"Pipelines must include explicitly tagged oil and gas routes.");
assert.ok(!server.includes('"comms-submarine-cables"'),"Submarine cable routes must not be acquired.");
assert.ok(server.includes('out body geom'),"Infrastructure routes must retain provider geometry.");
assert.ok(!app.includes("comms-submarine-cables"),"Removed communications layers must not remain in the map UI.");
assert.ok(app.includes("'#36bd73'")&&app.includes("'#ed9b42'")&&app.includes("'#a7aa9e'"),"Pipeline colours must distinguish active, inactive/construction and unknown status.");
for(const field of ["Consortium","Construction company","Linked facilities (source-provided)","Connection evidence","Diameter","Pressure","Direction","Fibre pairs","Repairs","Outages","Stored resource type"]){
 assert.ok(app.includes(field),"Infrastructure popup missing field: "+field);
}
assert.ok(app.includes("['Source',props.source||'OpenStreetMap']"),"OSM provenance must be retained.");
assert.ok(app.includes("['Licence',props.licence]"),"Licence metadata must be displayable.");
assert.ok(!server.toLowerCase().includes("peeringdb"),"PeeringDB is excluded because its use policy is not suitable.");
assert.ok(!server.includes('"power-lines"')&&!app.includes("'power-lines'"),"Transmission lines must not be acquired or exposed as an infrastructure layer.");
assert.ok(!server.includes("straightLine")&&!server.includes("straight_line"),"No synthetic straight-line infrastructure geometry may be generated.");
assert.ok(html.includes("CONTEXT 1.1.1"),"Visible app identity must be Context 1.1.1.");
console.log(JSON.stringify({status:"passed",checks:24,coverage:"static source and taxonomy assertions"}));
