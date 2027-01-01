import assert from 'node:assert/strict';
import fs from 'node:fs';
import {normaliseColour,dominantColour,timelineBlocks,FALLBACK_POLITY_COLOUR} from '../historic.mjs';
import {rowsForPage,stateOf,createAcquisitionQueue,formatDatasetSize} from '../page-datasets.mjs';

assert.equal(normaliseColour('0x575757'),'#575757');
assert.equal(formatDatasetSize(null),null);assert.equal(formatDatasetSize(undefined),null);assert.equal(formatDatasetSize(0),'0 B');
assert.equal(normaliseColour('#FfF'),'#fff');
for(const bad of [null,undefined,'','nonsense',12,{}])assert.equal(normaliseColour(bad),FALLBACK_POLITY_COLOUR);
const pixels=[...Array(3).fill([200,0,0,255]),[0,0,200,255],...Array(9).fill([0,255,0,0])].flat();
assert.equal(dominantColour(pixels),'#c80000');
assert.equal(dominantColour([0,0,0,0]),null);
const blocks=timelineBlocks([{start:10,end:19,name:'A'}],0,29);
assert.deepEqual(blocks.map(b=>[b.start,b.end,!!b.segment]),[[0,9,false],[10,19,true],[20,29,false]]);

const rows=rowsForPage([
 {key:'orbital',pages:['overview'],offline:'snapshot',actions:['/api/satellites?group=stations','/api/satellites?group=starlink'],cached_groups:['stations']},
 {key:'live-feeds',label:'Live',pages:['overview'],offline:'live',status:'live_only'},
 {key:'commodities',label:'C',pages:['commodities'],offline:'snapshot',action:'/api/commodities?refresh=1',status:'cached'},
],'overview');
assert.deepEqual(rows.map(r=>stateOf(r)),['cached','available','live']);
assert.equal(rows[2].url,null,'live data must not offer a download');
const layerRows=rowsForPage([{key:'osm-energy-solar',label:'Solar',pages:['overview'],offline:'bundle',status:'partial_cached',estimate_bytes:1000,estimate_scope:'shared'}],'overview');
assert.equal(stateOf(layerRows[0]),'partial');assert.equal(layerRows[0].estimateScope,'shared');

let calls=0;const queue=createAcquisitionQueue(async url=>{calls++;await new Promise(r=>setTimeout(r,5));return url==='/stale'?{status:'stale'}:{status:'ok'};});
const [a,b]=await Promise.all([queue.enqueue('/x'),queue.enqueue('/x')]);
assert.equal(calls,1,'simultaneous requests share one download');assert.equal(a,b);assert.equal(a.state,'complete');
assert.equal((await queue.enqueue('/stale')).state,'failed','a stale fallback is not a completed download');
const first=queue.enqueue('/1');queue.enqueue('/2');queue.cancelPending();await first;assert.equal(queue.job('/2'),undefined);

const app=fs.readFileSync(new URL('../app.js',import.meta.url),'utf8');
assert.ok(!app.includes("'fill-pattern'"),'no fill-pattern writes on historical layers');
assert.ok(app.includes("promoteId:{boundaries:'osm_id'}"),'OHM boundaries expose stable IDs for per-feature styling');
assert.ok(app.includes("['feature-state','display_color']"),'OHM territories can use their dated flag colour');
assert.ok(app.includes("removeFeatureState({source:'empire-boundaries',sourceLayer:'boundaries'})")&&!app.includes("removeFeatureState({source:'empire-boundaries',sourceLayer:'boundaries'},'display_color')"),'MapLibre clears source-layer feature state without an invalid key-only target.');
assert.ok(app.includes('applyEmpireVectorPolityStyles'),'visible OHM polities receive date-qualified styles');
assert.ok(app.includes("await refreshOfflineManagerInventory();const picker=$('page-datasets-overview');if(picker)picker.open=true;await runCoreManualSync();"),'Sync Now refreshes the page dataset catalogue and opens its choices before normal sync.');
console.log('Context 1.2.3.4 colour, timeline and acquisition checks passed.');
