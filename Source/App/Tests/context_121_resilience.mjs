import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const app=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");
const server=readFileSync(new URL("../server.py",import.meta.url),"utf8");

const statistics=html.indexOf('data-view="statistics"');
const empire=html.indexOf('data-view="empire"');
const events=html.indexOf('data-view="events"');
assert.ok(statistics>=0&&empire>statistics&&events>empire,"Empire navigation must sit between Statistics and Events.");

assert.ok(app.includes("const browserRows=await getCacheRowsSnapshot()"),"Local-only map rendering must rehydrate the existing IndexedDB cache.");
assert.ok(app.includes("startsWith('infra:'+key+':')"),"Existing geographic tile records must be selected per infrastructure layer.");
assert.ok(app.includes("if(visible)scheduleInfrastructurePrefetch([key]);"),"Enabling an infrastructure layer must immediately schedule its local cache read without requiring a pan or zoom.");
assert.ok(app.includes("if(!state.layerEnabled[key]&&!force&&!allowDisabled)return false;"),"A deselected layer must not be rehydrated by a late cache response.");
assert.ok(app.includes("for(const feature of [...(previousFeatures||[]),...(newFeatures||[])])"),"Feature merge must retain records when they leave the current viewport.");
assert.ok(!app.includes("if(!infrastructureFeatureIntersectsViewport(feature,bbox))continue;"),"Viewport changes must not delete cached off-screen features.");
assert.ok(app.includes("browserCacheFeatures")&&app.includes("sqliteFeatures"),"Cache status must distinguish IndexedDB records from global SQLite records.");

assert.ok(app.includes("const supported=/bold/i.test(stack)?'Noto Sans Bold':'Noto Sans Regular'"),"OpenFreeMap glyph requests must use supported Noto Sans font stacks.");
assert.ok(app.includes("providerReturnedCount")&&app.includes("excludedCivilianCount"),"Aircraft results must distinguish raw provider count from the intentionally filtered civilian/private records.");
assert.ok(app.includes("Use Asset Finder registration search for civilian aircraft."),"An all-civilian result must explain the existing general-query policy.");
assert.ok(app.includes("queryRenderedFeatures({layers:['empire-boundary-fill']})"),"Empire timeline must report whether dated polygons are actually visible.");
assert.ok(app.includes("openhistoricalmap:{ttl:24*60*60*1000")&&app.includes("return'openhistoricalmap'")&&app.includes("vtiles.openhistoricalmap.org/maps/ohm_admin/")&&app.includes("provider==='openhistoricalmap'"),"OHM boundary vector tiles must use the persistent tile cache.");
assert.ok(app.includes("empire-terrain-dem")&&app.includes("type:'hillshade'")&&app.includes("elevation-tiles-prod.s3.amazonaws.com"),"Empire must use the same cached Mapzen DEM hillshade source as the main map.");

assert.ok(server.includes("def load_natural_events_cached("),"NASA EONET must use persistent disk-backed stale-cache handling.");
assert.ok(server.includes('self.send_json(load_natural_events_cached())'),"The natural-events API must use the persistent cache.");
assert.ok(server.includes("TLS certificate verification was not disabled"),"TLS failure reporting must explicitly retain certificate verification.");
assert.ok(!server.includes("_create_unverified_context"),"Certificate verification must never be disabled.");

console.log(JSON.stringify({status:"passed",checks:15,scope:"navigation order, persistent infrastructure cache rehydration, pan/zoom retention, glyph font mapping, aircraft filter diagnostics, Empire tile diagnostics and EONET TLS-safe stale cache"}));
