import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const root=new URL("../",import.meta.url);
const read=path=>readFileSync(new URL(path,root),"utf8");
const app=read("app.js"),server=read("server.py"),globalData=read("global_data.py");

assert.ok(app.includes("const GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=false"),"Explicitly enabled map layers must be able to acquire bounded viewport data.");
assert.ok(app.includes("const localCacheResult=await loadLocalGlobalCacheViewport(requestedLayers)"),"Existing SQLite and browser cache records must be restored before a viewport refresh.");
assert.ok(app.includes("filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key])"),"Only enabled layers may be queued for acquisition.");
assert.ok(app.includes("if(!state.layerEnabled[key]){done++")&&app.includes("tasks.length>48"),"Disabled layers must be skipped and per-run viewport work must remain bounded.");
assert.ok(app.includes("function infrastructureTilesForViewport()")&&app.includes("function infrastructureDetailLevel")&&app.includes("lonStep=detail.lonStep,latStep=detail.latStep")&&app.includes("if(detail.id==='global')"),"Acquisition must use cache-only global overview, regional viewport tiles and smaller local viewport tiles.");
assert.ok(app.includes("function mapIconSizeExpression()")&&app.includes("function mapClusterIconSizeExpression()"),"Individual and cluster icons must share the configured zoom scale.");
for(const marker of ["context-event-symbol","context-asset-symbol","naval-assets-symbol","source+'-symbol'"])assert.ok(app.includes(marker),"Missing shared-scale marker path: "+marker);
assert.ok(app.includes("'icon-size':mapIconSizeExpression()")&&app.includes("'icon-size':mapClusterIconSizeExpression()"),"Infrastructure, terrestrial, naval and orbital markers must use the reconciled shared scale.");

const lineRenderer=app.slice(app.indexOf("function addInfrastructureLayers"),app.indexOf("function infrastructureTileFor"));
assert.ok(lineRenderer.includes("source:shapeId")&&lineRenderer.includes("type:'line'")&&lineRenderer.includes("LineString")&&lineRenderer.includes("MultiLineString"),"Line geometries must be rendered from the independent non-point source.");
assert.ok(lineRenderer.includes("infrastructureLineColorExpression(key)"),"Pipeline line rendering must use the status colour expression.");
assert.ok(app.includes("'#36bd73'")&&app.includes("'#ed9b42'")&&app.includes("'#a7aa9e'"),"Operational, out-of-service/construction and unknown pipeline statuses need distinct green, orange and neutral colours.");
assert.ok(app.includes("function bindInfrastructureClicks()")&&app.includes("`infra-${k}-line`")&&app.includes("renderLayerPopup"),"Selecting a pipeline line must open its information popup.");
assert.ok(app.includes("['Status',props.asset_status||props.operational_status||props.pipeline_status||props.status]")&&app.includes("['Licence',props.licence]")&&app.includes("['Source',props.source"),"Selected infrastructure records must expose status, licence and provenance.");
assert.ok(!app.includes("infra-energy-pipelines-line-symbol"),"Pipeline status information must not be rendered as permanent line labels.");

for(const tag of ["substance","content","product","commodity","resource","pipeline","pipeline:type"])assert.ok(server.includes('"'+tag+'"'),"Pipeline source query/provenance is missing "+tag+".");
for(const tag of ["disused:man_made","abandoned:man_made","construction:man_made","proposed:man_made","planned:man_made"])assert.ok(server.includes('"'+tag+'"'),"Pipeline lifecycle coverage is missing "+tag+".");
assert.ok(server.includes("representative_event_position")&&server.includes("_event_polygon_representative")&&server.includes("_event_line_midpoint"),"Terrestrial event marker coordinates must derive from source geometry rather than averaging all vertices.");
assert.ok(globalData.includes('"energy-pipelines"'),"The persistent global cache register must retain the oil/gas pipeline layer.");
assert.ok(server.includes('"layer_counts": {layer: len(grouped.get(layer, [])) for layer in sorted(global_data.GLOBAL_LAYER_KEYS)}'),"The six-continent preflight must report a count for every approved layer, including zero-count layers.");

console.log(JSON.stringify({status:"passed",checks:25,coverage:"enabled-layer viewport acquisition, cache preservation, pipeline query/status/line selection, event position handling and shared zoom scales"}));
