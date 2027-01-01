import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const app=readFileSync(new URL("../app.js",import.meta.url),"utf8");
const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");
const empire=readFileSync(new URL("../empire_data.py",import.meta.url),"utf8");
const server=readFileSync(new URL("../server.py",import.meta.url),"utf8");
const smoke=readFileSync(new URL("./empire_live_smoke.py",import.meta.url),"utf8");
const pack=readFileSync(new URL("../empire_package.py",import.meta.url),"utf8");
const empireData=readFileSync(new URL("../empire_data.py",import.meta.url),"utf8");
const datasets=readFileSync(new URL("../page-datasets.mjs",import.meta.url),"utf8");
const globalDownload=readFileSync(new URL("../global-download.js",import.meta.url),"utf8");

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


assert.ok(pack.includes('"briefs"')&&pack.includes('"capitals"')&&pack.includes('"heraldry"')&&pack.includes('MAX_HERALDRY_BYTES'),"The indivisible package must acquire briefs, capital metadata and bounded licence-verified heraldry.");
assert.ok(pack.includes('def _acquire_briefs')&&pack.includes('def _acquire_capitals')&&pack.includes('def _acquire_heraldry'),"All required Empire package components must have acquisition stages.");
assert.ok(pack.includes('"total_download_bytes": None')&&pack.includes('"remaining_bytes": None')&&pack.includes('"download_speed_bytes_per_second"'),"Empire progress must report measured transfer data without fabricating an unavailable provider total.");
assert.ok(pack.includes('brief_unavailable == 0')&&pack.includes('heraldry_unavailable == 0')&&pack.includes('heraldry_excluded == 0'),"The Empire package must remain incomplete while required briefs or licence-eligible heraldry are missing.");
assert.ok(pack.includes('commons_url')&&pack.includes('license_url')&&pack.includes('attribution'),"Offline heraldry assets must retain Commons licence and attribution provenance.");
assert.ok(pack.includes("def polity_details")&&empireData.includes("empire_package.polity_details")&&server.includes("/api/empire/package/heraldry/"),"The complete Empire package must serve cached polity details and licence-verified heraldry while offline.");
assert.ok(server.includes('"empire-package"')&&server.includes('/api/empire/package/start')&&server.includes('empire_package.status(DATA_DIR)'),"The complete Empire package must be one independently managed Offline Data Manager entry.");
assert.ok(app.includes("requestPageDataset('/api/empire/package/start')")&&app.includes("postJSON(url,{confirm:true})")&&app.includes("getJSON('/api/empire/package')"),"Empire acquisition must require confirmation and poll its real package status.");
assert.ok(app.includes("initEmpirePackageManager()")&&app.includes("empire-package-components")&&app.includes("remaining bytes and byte-based ETA unavailable"),"The Empire page must display package components, processing progress, actual bytes, speed and honest unknown totals.");
assert.ok(html.includes('id="empire-package-panel"')&&html.includes('id="empire-package-start"')&&html.includes('id="empire-package-pause"')&&html.includes('id="empire-package-progress"'),"The Empire page must provide a single-package download and pause interface.");
assert.ok(datasets.includes("createAcquisitionQueue")&&globalDownload.includes("window.__contextAcquisitionConfirmed=true"),"Empire package selection must flow through the shared Offline Data Manager acquisition queue and explicit preflight confirmation.");

console.log(JSON.stringify({status:"passed",checks:23,coverage:"OHM empire classification, date filtering, Commons heraldry licence, Wikipedia summary attribution, subordinate-territory semantics and timeline defaults"}));
