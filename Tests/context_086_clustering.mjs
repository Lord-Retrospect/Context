import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const js = await readFile(new URL("../Source/App/app.js", import.meta.url), "utf8");
const html = await readFile(new URL("../Source/App/index.html", import.meta.url), "utf8");

const normaliseStart = js.indexOf("function normaliseTerrestrialSvg(svg){");
const normaliseEnd = js.indexOf("\nfunction ensureMapIcon", normaliseStart);
assert.ok(normaliseStart >= 0 && normaliseEnd > normaliseStart, "Terrestrial SVG normaliser must be present.");
const normaliseTerrestrialSvg = new Function(js.slice(normaliseStart, normaliseEnd) + "\nreturn normaliseTerrestrialSvg;")();
const normalisedSvg = normaliseTerrestrialSvg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path d="M1 1h30v30H1z"/></svg>');
assert.match(normalisedSvg, /width="32"/);
assert.match(normalisedSvg, /height="32"/);
assert.match(normalisedSvg, /viewBox="0 0 32 32"/);
assert.match(normalisedSvg, /preserveAspectRatio="xMidYMid meet"/);
assert.match(normalisedSvg, /translate\(2 2\) scale\(\.875\)/);

const military = js.slice(js.indexOf("function classifyAircraft"), js.indexOf("function classifyOrbitalObject"));
for (const subtype of ["Cargo","Bomber","Fighter","Drone","Other"]) assert.ok(military.includes("aircraftMilitary" + subtype), "Missing military subtype " + subtype);
const atlas = js.slice(js.indexOf("const APPROVED_MAP_ICON_INDEX="), js.indexOf("function registerApprovedMapIcons()"));
assert.ok(!/aircraftMilitary(?:Cargo|Bomber|Fighter|Drone|Other):2/.test(atlas), "Military subtype must not reuse atlas cell 2");
assert.ok(js.includes("registerSvgMarkerIcon(id,kind,svgIcon(kind,color,0))"));
assert.ok(js.includes('"id":"aircraft-military"') && js.includes('"icon":"ctx-approved-military"'));

const rows = js.slice(js.indexOf("const SATELLITE_TYPE_ROWS="), js.indexOf("const MILITARY_AIRCRAFT_ROWS="));
assert.deepEqual([...rows.matchAll(/\['(navigation|communications|military|other|science|weather)'/g)].map(x => x[1]), ["navigation","communications","military","other","science","weather"]);

const eventLayer = js.slice(js.indexOf("function mapClusterGroupKey"), js.indexOf("function ensureMapFeatureLayers"));
for (const key of ["earthquake","flood","wildfire","volcano","terrestrial-snow","terrestrial-drought","terrestrial-manmade","terrestrial-tsunami","terrestrial-landslide","terrestrial-water-color","terrestrial-dust-haze","terrestrial-sea-lake-ice","terrestrial-temperature-extremes"]) assert.ok(eventLayer.includes(key), "Missing category cluster mapping " + key);
assert.ok(html.includes('placeholder="Paste address"'));
assert.ok(!html.includes('id="export-coordinates"'));
assert.ok(!html.includes('id="export-selected"'));
console.log("Context 0.8.6 clustering and classification assertions passed.");
