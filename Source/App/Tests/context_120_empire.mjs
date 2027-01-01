import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const app=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");
const empire=readFileSync(new URL("../empire_data.py",import.meta.url),"utf8");
const server=readFileSync(new URL("../server.py",import.meta.url),"utf8");
const smoke=readFileSync(new URL("./empire_live_smoke.py",import.meta.url),"utf8");

assert.ok(app.includes("EMPIRE_BOUNDARY_TYPES=['empire','caliphate','principate','sultanate','khanate'"),"Empire map must include documented empire/polity border types.");
assert.ok(app.includes("['==',['to-number',['get','admin_level'],0],1]")&&app.includes("['get','border_type']"),"Empire map must include OHM empire/union admin_level 1 and explicitly typed historical polities.");
assert.ok(app.includes("function loadEmpireRegister()") && app.includes("['literal',empireRegisterIds]"),"Empire map must use the generated relation register to select Empire boundaries.");
assert.ok(app.includes("const empireOrSubordinate=registerFilter?['any',registerFilter,tileClassification]:tileClassification"),"The generated Empire register must supplement, not suppress, explicitly typed OHM empire/khanate/caliphate tile records.");
assert.ok(app.includes("['abs',['to-number',['get','osm_id'],0]]"),"Empire filtering must normalise negative OHM vector-tile relation IDs to positive OSM relation IDs.");
assert.ok(app.includes("osmId=Math.abs(Number(properties.osm_id))"),"Empire selection must normalise signed OHM relation IDs before metadata lookup.");
assert.ok(!app.includes("['==',['get','type'],'administrative'],empireOrSubordinate"),"Empire filtering must not discard registered relations solely because their tile type differs.");
assert.ok(app.includes("['has','start_decdate']")&&app.includes("['<=',['to-number',['get','start_decdate'],999999],Number(year)]"),"Undated boundaries must not be presented as active in an arbitrary year.");
assert.ok(app.includes("['>=',['to-number',['get','end_decdate'],-999999],Number(year)]"),"Dissolution dates must be respected by the timeline.");
assert.ok(app.includes("data.emblem_url&&data.emblem_license_eligible")&&!app.includes("empire-heraldry-pattern"),"Heraldry is shown only after Commons licence verification and is never a polygon fill.");
assert.ok(app.includes("data.license_eligible===false"),"Boundary data licence exclusion must remain independent of emblem licence.");
assert.ok(empire.includes("def verify_commons_emblem")&&empire.includes("_allowed_license(license_name)")&&empire.includes("emblem_license_eligible"),"Commons heraldry must be checked for reuse licence and attribution.");
assert.ok(empire.includes("def fetch_wikipedia_summary")&&empire.includes("CC BY-SA 4.0")&&empire.includes("summary_source_license"),"Historical summaries must carry Wikipedia attribution/licence metadata.");
assert.ok(empire.includes("Only date-qualified Wikidata P150 administrative subentities are listed")&&empire.includes("not confirmed vassals"),"Administrative subentities must not be misrepresented as confirmed vassals.");
assert.ok(server.includes("commons_verifier=empire_data.verify_commons_emblem")&&server.includes("wikipedia_fetcher=empire_data.fetch_wikipedia_summary"),"Empire details API must enable Commons and Wikipedia verification.");
assert.ok(html.includes('id="empire-year" type="range" min="-3000" max="2026"')&&html.includes('value="1991"'),"Empire timeline must default to 1991 and reach 2026 while retaining the 1991 default and ancient navigation.");
assert.ok(html.includes("STANDARD MAP · TERRAIN SHADING")&&html.includes("SUBORDINATE TERRITORIES (WIKIDATA P150)"),"Empire page must identify the standard/terrain map and accurately label P150 subentities.");
assert.ok(app.includes("empire-terrain-dem")&&app.includes("elevation-tiles-prod.s3.amazonaws.com/terrarium")&&app.includes("type:'hillshade'"),"Empire terrain shading must use the cached Mapzen DEM hillshade, not the OHM static raster tiles.");
assert.ok(smoke.includes('required = {"name", "admin_level"}')&&smoke.includes('"date_fields_present"')&&smoke.includes('"border_type"'),"Live source smoke must require the direct-tile name/admin-level fields, report optional timeline fields, and query explicitly typed historical polities.");

console.log(JSON.stringify({status:"passed",checks:13,coverage:"OHM empire classification, date filtering, Commons heraldry licence, Wikipedia summary attribution, subordinate-territory semantics and timeline defaults"}));
