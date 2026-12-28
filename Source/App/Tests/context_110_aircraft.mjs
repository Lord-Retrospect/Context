import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const source=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const start=source.indexOf("function classifyAircraft(item){");
const end=source.indexOf("\nfunction classifyOrbitalObject",start);
assert.ok(start>=0&&end>start,"Aircraft classifier must exist.");
const api=new Function(source.slice(start,end)+"\nreturn {classifyAircraft,aircraftRole};")();
const cases=[
 [{military_flag:true,aircraft_type:"F5E",description:"Northrop F-5E Tiger II"},"aircraftMilitaryFighter","Fighter"],
 [{military_flag:true,aircraft_type:"KC135",description:"Boeing KC-135 Stratotanker"},"aircraftMilitaryOther","Aerial refuelling"],
 [{military_flag:true,aircraft_type:"KC46",description:"Pegasus tanker"},"aircraftMilitaryOther","Aerial refuelling"],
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
assert.ok(source.includes("const w=1100,h=390"),"Currency chart must reserve additional bottom clearance.");
assert.ok(source.includes("const MVP_INFRASTRUCTURE_ENABLED=true"),"Infrastructure acquisition must be enabled.");
assert.ok(source.includes("if(key==='comms-submarine-cables')return '#9b70d6';"),"Submarine cable route colour must be purple.");
console.log(JSON.stringify({status:"passed",aircraftCases:cases.length,checks:["F-5 fighter","Stratotanker role","unknown military remains unknown","aircraft role labels","chart clearance","infrastructure enabled"]}));
