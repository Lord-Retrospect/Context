import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const source=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const server=readFileSync(new URL("../server.py",import.meta.url),"utf8");
const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");
const start=source.indexOf("function classifyAircraft(item){");
const end=source.indexOf("\nfunction classifyOrbitalObject",start);
assert.ok(start>=0&&end>start,"Aircraft classifier must exist.");
const api=new Function("aircraftRegistration",source.slice(start,end)+"\nreturn {classifyAircraft,aircraftRole,aircraftMetadataConfidence};")(item=>String(item?.registration||item?.tail_number||"").trim().toUpperCase());
const cases=[
 [{aircraft_type:"F5E",description:"Northrop F-5E Tiger II"},"aircraftMilitaryFighter","Fighter"],
 [{aircraft_type:"KC135",description:"Boeing KC-135 Stratotanker"},"aircraftMilitaryOther","Aerial refuelling tanker"],
 [{aircraft_type:"K35R",description:"Boeing KC-135R Stratotanker"},"aircraftMilitaryOther","Aerial refuelling tanker"],
 [{military_flag:true,aircraft_type:"KC46",description:"Pegasus tanker"},"aircraftMilitaryOther","Aerial refuelling tanker"],
 [{military_flag:true,aircraft_type:"C130",description:"Hercules military transport"},"aircraftMilitaryCargo","Military transport / cargo"],
 [{military_flag:true,aircraft_type:"B52",description:"Strategic bomber"},"aircraftMilitaryBomber","Bomber"],
 [{military_flag:true,aircraft_type:"F16",description:"Fighting Falcon"},"aircraftMilitaryFighter","Fighter"],
 [{military_flag:true,aircraft_type:"MQ9",description:"Unmanned aircraft"},"aircraftMilitaryDrone","Uncrewed aircraft"],
 [{military_flag:true,aircraft_type:"UNKNOWN",description:"No reliable type data"},"aircraftUnknown","Unknown"],
 [{military_flag:true,description:""},"aircraftUnknown","Unknown"],
 [{military_flag:false,category_code:"A1"},"aircraftPrivate","Private"],
 [{military_flag:false,operator:"Example Airline"},"aircraftCommercial","Commercial"],
 [{military_flag:false},"aircraftUnknown","Unknown"]
];
for(const [item,expected,role] of cases){
 assert.equal(api.classifyAircraft(item),expected,JSON.stringify(item));
 assert.equal(api.aircraftRole(item),role,JSON.stringify(item));
}
assert.ok(source.includes("aircraftMilitaryOther:'Military · other role'"),"Aerial-refuelling tankers must not be labelled as a Special Mission role in the detail panel.");
assert.ok(source.includes("const w=1100,h=430")&&source.includes("bottom=165"),"Currency chart must reserve additional bottom clearance.");
assert.ok(source.includes("top+plotH+bottom-12"),"Currency chart time-axis title must be offset below the tick labels.");
assert.ok(source.includes("const MVP_INFRASTRUCTURE_ENABLED=true"),"Infrastructure acquisition must be enabled.");
assert.ok(!source.includes("comms-submarine-cables"),"Removed submarine cable routes must not have active styling.");
assert.ok(source.includes("function countryFlagEmoji(code)"),"Operating-country flag helper must exist.");
assert.ok(source.includes("operatingCountryCode")&&source.includes("flag_icon"),"Flags must be driven by explicit operating-country metadata.");
assert.ok(source.includes("function aircraftMetadataConfidence(item)"),"Aircraft provenance confidence must be shown.");
assert.ok(!source.includes("makeDetails('Aircraft'"),"Aircraft must not be a persistent Map Controls layer.");
assert.ok(html.includes('id="aircraft-query"')&&source.includes("radiusKm:250*1.852"),"Dedicated Aircraft control must preview a 250 NM circle.");
assert.ok(source.includes("const returnedItems=rawReturnedItems.filter"),"General aircraft map query must exclude commercial/private records.");
assert.ok(source.includes("discarded_civilian_count"),"Civilian records from general provider responses must be excluded before local caching.");
assert.ok(source.includes("safePayload={...payload,items:allowedItems"),"Existing aircraft cache entries must be sanitised before reuse.");
assert.ok(source.includes("async function loadAircraftRegistration(registration)"),"Civil aircraft lookup must be an explicit Asset Finder action.");
assert.ok(!source.includes("state.layerEnabled.aircraft&&state.loaded.aircraft"),"Map movement must not automatically refresh aircraft.");
assert.ok(source.includes("makeDetails('Orbital Objects','orbital-objects'")&&source.includes("makeDetails('Satellites'"),"Orbital Objects and its Satellites subgroup must be independently expandable.");
assert.equal(api.aircraftMetadataConfidence({registration:"N123AB",aircraft_type:"F5E",source:"ADS-B.lol"}),"Source-provided by ADS-B.lol; not independently verified");
assert.equal(api.aircraftMetadataConfidence({registration:"N123AB",source:"ADS-B.lol"}),"Incomplete source metadata");
assert.equal(api.aircraftMetadataConfidence({}),"Unidentified");
assert.equal(api.aircraftMetadataConfidence({registration:"N123AB",aircraft_type:"F5E",public_reference_confirmed:true}),"Public-reference-confirmed");
assert.equal(api.aircraftMetadataConfidence({registration:"N123AB",aircraft_type:"F5E",metadata_sources:["source-a","source-b"],metadata_consistent:true}),"Multiple consistent public sources");
assert.equal(api.aircraftMetadataConfidence({registration:"N123AB",aircraft_type:"F5E",metadata_conflict:true}),"Incomplete / conflicting metadata");
const flagStart=source.indexOf("function countryFlagEmoji(code){"),flagEnd=source.indexOf("\nfunction ensureCountryFlagIcon",flagStart);
const flagFn=new Function(source.slice(flagStart,flagEnd)+"\nreturn countryFlagEmoji;")();
assert.equal(flagFn("US"),"🇺🇸");assert.equal(flagFn("USA"),"");
assert.ok(source.includes("async function lookupAircraftRegistration()")&&source.includes("await loadAircraftRegistration(registration)"),"Tail-number lookup must use the exact registration endpoint.");
assert.ok(server.includes("AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT = 400"),"Server-side provider rolling 24-hour safety budget must be active.");
assert.ok(server.includes("CREATE TABLE IF NOT EXISTS aircraft_provider_requests"),"Server-side request accounting must persist across restarts.");
assert.ok(server.includes("CREATE TABLE IF NOT EXISTS aircraft_provider_state"),"Provider cooldown must persist across restarts.");
assert.ok(source.includes("dailyLimit=400"),"Client-side aircraft request budget must be 400.");
assert.ok(source.includes("function readAircraftRequestBudget(now=Date.now())"),"Client request budget must use a rolling 24-hour window.");
assert.ok(source.includes("now-86400000"),"Client request budget must expire credits after 24 hours.");
assert.ok(!source.includes("Math.floor(now/86400000)"),"Client request budget must not reset at midnight UTC.");
assert.ok(source.includes("window.__contextAircraftPreviewState"),"Aircraft hover preview state must be testable without making a request.");
assert.ok(!source.includes("buildAircraftViewportPlan"),"Aircraft queries must not revert to viewport tiling.");
assert.ok(source.includes("QUERY DEFERRED")&&source.includes("Single 250 NM query area"),"Aircraft query budget and single-area coverage status must be explicit.");
assert.ok(source.includes("Composite terrestrial cluster"),"Terrestrial composite cluster inspector must exist.");
assert.ok(source.includes("const EVENT_COMPOSITE_GROUPS=MAP_CLUSTER_GROUPS.filter(group=>group.event&&group.kind!=='conflict-event'&&group.kind!=='event-manmade')"),"Conflict and manmade event records must remain outside natural-event composites.");
assert.ok(source.includes("clusterMaxZoom:group.event&&group.kind!=='conflict-event'?10"),"Terrestrial clusters must continue splitting by geography at closer zoom.");
assert.ok(source.includes("const eventOffset=")&&source.includes("const eventCountOffset="),"Composite clusters must display the represented event-type icons and counts together.");
assert.ok(source.includes("[[x-38,y-38],[x+38,y+38]]"),"Composite selection hit-testing must include the full offset icon group.");
assert.ok(source.includes("queryRenderedFeatures([[x-38,y-38],[x+38,y+38]]"),"Nearby terrestrial category clusters must be gathered for composite selection.");
assert.ok(source.includes("function ensureMapFeatureLayers()")&&source.includes("m.on('click',e=>{const debug=window.__contextClusterClickDebug"),"Cluster click handlers must remain inside ensureMapFeatureLayers.");
assert.ok(!source.includes("source.getClusterLeaves(clusterId,Math.min(count,1000),0)"),"Obsolete cluster-leaf callback code must not remain outside the cluster inspector.");
assert.ok(!server.toLowerCase().includes("peeringdb"),"PeeringDB must not be a Context 1.1.1 dependency.");
console.log(JSON.stringify({status:"passed",aircraftCases:cases.length,checks:["F-5 fighter","Stratotanker role","unknown military remains unknown","aircraft role labels","chart clearance","infrastructure enabled"]}));
