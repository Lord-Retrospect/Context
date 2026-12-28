import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const source = readFileSync(new URL("../app.js", import.meta.url), "utf8");
const start = source.indexOf("function terrestrialEventLayer(item){");
const end = source.indexOf("\nfunction terrestrialIconKind", start);
assert.ok(start >= 0 && end > start, "Event classifier must be present.");
const classify = new Function(source.slice(start, end) + "\nreturn terrestrialEventLayer;")();
const iconStart=source.indexOf("function temperatureExtremeKind(item){");
const iconEnd=source.indexOf("\nfunction terrestrialIconKind",iconStart);
const classifyTemperature=new Function(source.slice(iconStart,iconEnd)+"\nreturn temperatureExtremeKind;")();

const cases = [
  [{kind:"natural-event",category:"Snow"}, "snow"],
  [{kind:"natural-event",category:"Floods"}, "floods"],
  [{kind:"natural-event",category:"Drought"}, "drought"],
  [{kind:"natural-event",category:"Manmade"}, "manmade"],
  [{kind:"natural-event",category:"Manmade events"}, "manmade"],
  [{kind:"natural-event",title:"Tsunami event"}, "tsunamis"],
  [{kind:"natural-event",category:"Volcanoes"}, "volcanoes"],
  [{kind:"natural-event",category:"Wildfires"}, "wildfires"],
  [{kind:"natural-event",category:"Landslides"}, "landslides"],
  [{kind:"natural-event",category:"Earthquakes"}, "earthquakes"],
  [{kind:"natural-event",category:"Water Color"}, "water-color"],
  [{kind:"natural-event",category:"Dust and Haze"}, "dust-haze"],
  [{kind:"natural-event",category:"Severe Storms"}, "severe-storms"],
  [{kind:"natural-event",category:"Sea and Lake Ice",title:"Iceberg sighting"}, "sea-lake-ice"],
  [{kind:"natural-event",category:"Temperature Extremes"}, "temperature-extremes"],
  [{kind:"weather-alert",title:"Flood Warning",source:"Uganda Department of Meteorology"}, "floods"],
  [{kind:"weather-alert",title:"Tropical Cyclone Warning"}, "severe-storms"],
  [{kind:"weather-alert",title:"Heavy rainfall advisory"}, "severe-storms"],
  [{kind:"weather-alert",title:"Strong winds warning"}, "severe-storms"],
  [{kind:"weather-alert",title:"Excessive Heat Warning"}, "temperature-extremes"],
  [{kind:"weather-alert",title:"Winter Weather Advisory"}, "snow"],
  [{kind:"weather-alert",category:"TS",title:"Tsunami alert"}, "tsunamis"],
  [{kind:"weather-alert",category:"FL",title:"Flash flood warning"}, "floods"],
  [{kind:"weather-alert",category:"EQ",title:"Seismic event"}, "earthquakes"],
  [{kind:"weather-alert",category:"TC",title:"Tropical storm alert"}, "severe-storms"],
  [{kind:"earthquake",title:"USGS event"}, "earthquakes"],
  [{kind:"weather-alert",title:"Unclassified advisory"}, null],
];
for (const [item, expected] of cases) {
  assert.equal(classify(item), expected, JSON.stringify(item));
}
assert.equal(classifyTemperature({kind:"weather-alert",title:"Excessive Heat Warning"}),"event-temperature-hot");
assert.equal(classifyTemperature({kind:"weather-alert",title:"Extreme Cold Warning"}),"event-temperature-cold");
assert.equal(classifyTemperature({kind:"weather-alert",title:"Temperature Advisory"}),null);
assert.ok(source.includes("ctx-approved-event-sea-lake-ice"));
assert.ok(source.includes('fill="#ed4b55"'));
console.log(JSON.stringify({status:"passed",cases:cases.length,categoryOrder:"14 canonical categories"}));
