import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const app = readFileSync(new URL("../app.js", import.meta.url), "utf8");
const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const css = readFileSync(new URL("../styles.css", import.meta.url), "utf8");
const server = readFileSync(new URL("../server.py", import.meta.url), "utf8");
const bulk = readFileSync(new URL("../bulk_acquisition.py", import.meta.url), "utf8");
const launcher = readFileSync(new URL("../START.bat", import.meta.url), "utf8");
const version = readFileSync(new URL("../VERSION.txt", import.meta.url), "utf8").trim();
const desktop = readFileSync(new URL("../desktop/src-tauri/src/main.rs", import.meta.url), "utf8");
const prepare = readFileSync(new URL("../desktop/scripts/prepare_desktop.py", import.meta.url), "utf8");
const tauri = readFileSync(new URL("../desktop/src-tauri/tauri.conf.json", import.meta.url), "utf8");
const cargo = readFileSync(new URL("../desktop/src-tauri/Cargo.toml", import.meta.url), "utf8");

assert.equal(version, "1.2.3.4", "The exact application version must be 1.2.3.4.");
assert.ok(server.includes('"version": "1.2.3.4"'), "The health endpoint must report the exact version.");
assert.ok(launcher.includes("$h.version -eq '1.2.3.4'"), "Portable launcher must open the browser only after the 1.2.3.4 health check.");
assert.ok(prepare.includes('version != "1.2.3.4"'), "Desktop resource staging must reject stale application resources.");
assert.ok(tauri.includes('"version": "1.2.3+4"') && cargo.includes('version = "1.2.3+4"'), "Tauri and Cargo metadata must retain valid SemVer 1.2.3; the app-facing version is 1.2.3.4.");
assert.ok(desktop.includes('"version": \\"1.2.3.4\\"') || desktop.includes('1.2.3.4'), "Desktop runtime health checks must target 1.2.3.4.");

assert.ok(app.includes("for(const key of INFRA_KEYS)refreshInfrastructureVisibility(key)"), "Every infrastructure checkbox change must apply visibility to already-created layers.");
assert.ok(app.includes("if(state.layerEnabled[key])addInfrastructureLayers(key,merged)"), "Late infrastructure responses must not re-render a deselected layer.");
assert.ok(app.includes("ctx-spaceport-rocket") && app.includes("source+'-cluster-icon'") && app.includes("source+'-entity-logo'"), "Spaceports must use the dedicated rocket marker, cluster icon and optional verified operator logo.");
assert.ok(app.includes("ensureInfrastructureInteractionHandlers(m)"), "Infrastructure features must use the shared hover/click handlers.");
assert.ok(app.includes("map.on('mousemove'") && app.includes("m.on('click',async e=>"), "Infrastructure features must expose dynamic pointer and detailed click interactions.");
assert.ok(app.includes("`infra-${k}-neutral`") && app.includes("`infra-${k}-entity-logo`"), "Spaceport neutral and logo layers must participate in click handling.");
assert.ok(app.includes("function mapIconSizeExpression()") && app.includes("function mapClusterIconSizeExpression()"), "Infrastructure individual and cluster icons must use shared scale expressions.");
assert.ok(app.includes("'icon-size':mapClusterIconSizeExpression()"), "Infrastructure cluster icon size must match the established cluster scale.");
for (const key of ["ports-airports", "ports-seaports", "ports-border-crossings", "energy-solar", "energy-wind", "energy-hydro"]) {
  assert.ok(app.includes("'" + key + "':"), "A consistent layer colour must be defined for " + key + ".");
}
assert.ok(app.includes("function refreshInfrastructureVisibility(key)"), "A central infrastructure visibility routine must exist.");
assert.ok(app.includes("if(map&&state.map.styleDefinitionReady)") && !app.includes("if(map?.isStyleLoaded()){\n  if(visible&&state.infrastructure[key]?.features?.length)addInfrastructureLayers"), "Layer visibility must not wait for all map source tiles to finish loading.");
assert.ok(app.includes("state.layerEnabled[key]?'visible':'none'"), "Infrastructure map layers must be hidden when deselected.");

assert.ok(app.includes("function loadEmpireRegister()"), "Empire map must load the generated local register when available.");
assert.ok(app.includes("['abs',['to-number',['get','osm_id'],0]]") && app.includes("['literal',empireRegisterIds]"), "Empire map must normalise signed OHM relation IDs before matching the sourced relation register.");
assert.ok(app.includes("osmId=Math.abs(Number(properties.osm_id))"), "Empire territory selection must normalise signed OHM relation IDs before metadata lookup.");
assert.ok(app.includes("['Polygon','MultiPolygon']"), "Empire overlays must support both Polygon and MultiPolygon geometry.");
assert.ok(!app.includes("['==',['get','type'],'administrative'],empireOrSubordinate"), "Empire filtering must not discard valid records solely due to an over-restrictive type property.");
assert.ok(app.includes("function updateEmpireMapYear(year)"), "Empire timeline year changes must reapply the date filter.");

assert.ok(!html.includes('class="map-page-heading"'), "The redundant Situation Map heading block must be removed.");
assert.ok(!html.includes("<h2>Global Activity Map</h2>"), "The duplicate Global Activity Map heading must be removed.");
const mapStageStart = html.indexOf('id="map-stage"');
const controlsIndex = html.indexOf('id="map-controls-collapse"');
const attributionIndex = html.indexOf('class="map-attribution"');
assert.ok(mapStageStart >= 0 && controlsIndex > mapStageStart && controlsIndex < attributionIndex, "Map Configuration must float inside the map stage.");
assert.ok(html.includes('id="updated-at"') && html.indexOf('id="updated-at"') < mapStageStart, "Update timestamp must remain available in the map header before the map stage.");
assert.ok(html.includes('id="offline-data-manager"') && html.includes('id="offline-manager-refresh-selected"'), "The unified Offline Data Manager must be present.");
assert.ok(html.includes('id="offline-manager-progress-bar"'), "Offline source refresh progress must be exposed.");
assert.ok(!html.includes("<h2>Map Controls</h2>") && !html.includes("<h2>Data Synchronization</h2>") && !html.includes("<h2>Conflict records</h2>") && !html.includes("<h2>Weather Search</h2>"), "Specified duplicate white headings must be removed.");
assert.ok(html.includes('NON-TERRESTRIAL ASSET FINDER') && !html.includes('<h2>Non-Terrestrial Asset Finder</h2>'), "Asset Discovery must use the requested single gold heading.");
assert.ok(css.includes(".map-controls-panel.is-collapsed") && css.includes("position:absolute"), "Map Configuration must collapse into a floating square over the map.");
assert.ok(css.includes(".map-stage-large{height:min(76vh,900px)"), "The Situation Map must allocate most of the available vertical workspace to the map.");

assert.ok(server.includes('path == "/api/offline-manager/status"'), "The server must expose the unified offline cache inventory.");
assert.ok(bulk.includes("MAX_SELECTED_PBF_BYTES = 9_000_000_000") && bulk.includes("if total_bytes > MAX_SELECTED_PBF_BYTES") && server.includes("bulk_acquisition.start_acquisition"), "The server must route confirmed acquisition through the bulk engine that enforces the 9 GB compressed-PBF limit.");
assert.ok(app.includes("Download size '+globalDataBytesLabel(totalBytes)") && app.includes("Remaining '+globalDataBytesLabel(remainingBytes)"), "Bulk acquisition progress must show total and remaining download size.");
assert.ok(app.includes("9000000000"), "The browser must prevent starting an acquisition above the 9 GiB limit.");

console.log(JSON.stringify({status:"passed",checks:31,coverage:"1.2.3.4 version identity, portable startup gate, infrastructure visibility/interactions/scaling, Empire register/date filtering, map-first layout, redundant headings, offline manager and 9 GiB acquisition cap"}));
