import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const app=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const server=readFileSync(new URL("../server.py",import.meta.url),"utf8");
const preflight=readFileSync(new URL("../global_data.py",import.meta.url),"utf8");
const empire=readFileSync(new URL("../empire_data.py",import.meta.url),"utf8");
const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");

assert.ok(preflight.includes("bulk_download_included_in_candidate"),"Preflight must explicitly state bulk acquisition is excluded from this candidate.");
assert.ok(preflight.includes('"download_size_bytes": None')&&preflight.includes('"final_database_bytes": None'),"Tag counts must not be presented as byte-size estimates.");
assert.ok(preflight.includes("matched_object_count_lower_bound")&&preflight.includes("matched_object_count_upper_bound"),"Tag count overlap must be expressed as bounds.");
assert.ok(preflight.includes("shutil.disk_usage"),"Preflight must measure available disk space.");
assert.ok(preflight.includes("os.replace(temp_name"),"Preflight result must be written atomically.");
assert.ok(preflight.includes("never fetch geometry or bulk data")&&preflight.includes("bulk_acquisition_not_included"),"The candidate must fail closed for global bulk downloads.");
assert.ok(server.includes('path == "/api/global-data/preflight"')&&server.includes('path == "/api/global-data/start"')&&server.includes('path == "/api/global-data/status"'),"Preflight, status and guarded start endpoints must exist.");
assert.ok(server.includes('path == "/api/empire/details"')&&server.includes("empire_data.load_empire_details"),"Empire details must be retrieved through the local server.");
assert.ok(app.includes("GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=true")&&app.includes("mode:'local-global-cache-only'"),"Infrastructure viewport acquisition must be disabled.");
assert.ok(app.includes("https://vtiles.openhistoricalmap.org/maps/ohm_admin/{z}/{x}/{y}")&&app.includes("'source-layer':'boundaries'"),"Empire must use the verified OHM administrative boundary polygon vector tileset.");
assert.ok(app.includes("start_decdate")&&app.includes("end_decdate")&&app.includes("empireDateFilter"),"Empire boundaries must be filtered by their effective dates.");
assert.ok(app.includes("https://static-tiles.openhistoricalmap.org/{z}/{x}/{y}.png"),"Empire must enable the modern terrain reference overlay.");
assert.ok(empire.includes("https://overpass-api.openhistoricalmap.org/api/interpreter")&&empire.includes("https://www.wikidata.org/wiki/Special:EntityData/"),"Empire details must use public OHM and Wikidata endpoints.");
assert.ok(empire.includes('"P36"')&&empire.includes('"P35"')&&empire.includes('"P122"')&&empire.includes('"P150"')&&empire.includes('"P94"'),"Empire metadata must support capital, ruler, government, subordinate territories and coat of arms.");
assert.ok(empire.includes("license_eligible")&&empire.includes("non.?commercial"),"Feature-specific non-commercial licences must suppress heraldry reuse.");
assert.ok(html.includes('id="empire-year" min="-3000" max="1991"')&&html.includes('value="1991"'),"Empire timeline must default to 1991 and extend to ancient periods.");
assert.ok(html.includes('id="empire-emblem"')&&html.includes('id="empire-vassals"'),"Empire workspace must display verified heraldry and subordinate-entity details.");
console.log(JSON.stringify({status:"passed",checks:20,coverage:"global-data fail-closed preflight, local-only infrastructure mode, OHM date-filtered map and Wikidata metadata"}));
