import assert from 'node:assert/strict';
import fs from 'node:fs';
import {timelineBlocks} from '../historic.mjs';

const root=new URL('../',import.meta.url);
const app=fs.readFileSync(new URL('../app.js',import.meta.url),'utf8');
const html=fs.readFileSync(new URL('../index.html',import.meta.url),'utf8');
const css=fs.readFileSync(new URL('../styles.css',import.meta.url),'utf8');
const empire=fs.readFileSync(new URL('../empire_data.py',import.meta.url),'utf8');
const server=fs.readFileSync(new URL('../server.py',import.meta.url),'utf8');
const master=fs.readFileSync(new URL('../global_master.py',import.meta.url),'utf8');
const datasets=fs.readFileSync(new URL('../page-datasets.mjs',import.meta.url),'utf8');
const download=fs.readFileSync(new URL('../global-download.js',import.meta.url),'utf8');

assert.match(fs.readFileSync(new URL('../desktop/src-tauri/Cargo.toml',import.meta.url),'utf8'),/^version = "1\.3\.1"$/m,'Tauri Rust package version is 1.3.1');
assert.equal(JSON.parse(fs.readFileSync(new URL('../desktop/src-tauri/tauri.conf.json',import.meta.url),'utf8')).version,'1.3.1','Tauri installer metadata version is 1.3.1');
assert.match(html,/id="empire-year"[^>]*max="2027"/,'historical timeline control reaches current year 2027');
assert.match(fs.readFileSync(new URL('../VERSION.txt',import.meta.url),'utf8'),/^1\.3\.1\s*$/,'application version identity is 1.3.1');
assert.match(html,/id="empire-year"[^>]*value="2027"/,'historical slider current-year fallback is 2027');
assert.match(app,/const currentYear=new Date\(\)\.getFullYear\(\);slider\.max=String\(currentYear\);slider\.value=String\(currentYear\)/,'Empire defaults dynamically to the current calendar year');
assert.equal((html.match(/class="map-data-indicator"/g)||[]).length,2,'both maps expose a data-loading indicator');
assert.match(app,/function installMapDataIndicator/,'map data progress is driven by source events');
assert.match(app,/function setMapDataTask/,'external historical requests participate in map loading state');
assert.match(app,/setMapDataTask\('empire',taskId,true\)/,'historical metadata requests are included in loading state');
assert.match(app,/data-mode=|dataset\.mode=indeterminate/,'provider requests use indeterminate rather than fabricated progress');
assert.match(app,/installMapDataIndicator\(map,'map-data-indicator'/,'Situation Map loading is tracked');
assert.match(app,/installMapDataIndicator\(empireMap,'empire-map-data-indicator'/,'Historical World Map loading is tracked');
assert.match(app,/map\.on\('style\.load',[\s\S]*known\.clear\(\);active\.clear\(\);failed\.clear\(\)/,'map style replacement resets source progress instead of retaining stale source IDs');
assert.match(html,/offline-manager-select-all-not-local/,'Offline Data Manager supports Select All Not Local');
assert.match(html,/offline-manager-cancel-pending/,'Offline Data Manager supports Cancel Pending');
assert.match(html,/DOWNLOAD DATA/,'global acquisition action uses concise Download Data wording');
assert.match(app,/function offlineManagerSelectable/,'offline dataset categories are selectable');
assert.match(app,/window\.__contextOfflineSelection/,'selection state is shared with global acquisition');
assert.match(datasets,/window\.__contextPageDatasetSelection/,'page dataset selection is shared with Offline Data Manager');
assert.match(datasets,/anchor\.append\(host\)/,'overview dataset selector stays inside Local Data Cache');
assert.match(css,/\.page-datasets\[open\].*grid-template-columns/,'dataset selector uses a compact grid');
assert.match(server,/selected_datasets/,'backend accepts validated selected dataset identifiers');
assert.match(master,/selected_datasets: list\[str\] \| None/,'global acquisition accepts selected datasets');
assert.match(download,/selected_datasets:ids/,'Download Data sends the selected global dataset identifiers');
assert.match(app,/snapshot_actions:snapshotActions/,'Download Data includes selected snapshot actions');
assert.match(app,/window\.__contextQueueSelectedSnapshots/,'snapshot refreshes share the existing acquisition queue');
assert.match(download,/window\.__contextQueueSelectedSnapshots\(snapshotActions\)/,'Download Data runs selected snapshot refreshes');
assert.match(download,/window\.__contextResetSnapshotQueueCancel/,'new Download Data operations reset prior cancellation state');
assert.match(app,/window\.__contextSnapshotQueueCancelRequested/,'snapshot queue exposes cancellation state to global acquisition');
assert.match(download,/if\(ids\.length\)/,'global acquisition starts only when global datasets are selected');
assert.match(server,/cancel-pending/,'backend exposes safe cancellation of pending global datasets');
assert.match(server,/if not selected:/,'server rejects empty acquisition selections');
assert.match(server,/selected_osm = bool\(set\(selected\) & osm_keys\)/,'server derives OSM acquisition only from selected OSM categories');
assert.match(master,/def cancel_pending/,'global acquisition can cancel pending datasets without aborting the active one');
assert.match(app,/button\.title=polity\.capital\.name;[\s\S]*button\.setAttribute\('aria-label',polity\.capital\.name\)/,'capital hover text is only the capital name');
assert.match(app,/window\.__contextCliopatriaFallback=fallbackState/,'Cliopatria provider status is published before global map idle');
assert.match(app,/requestAnimationFrame\(\(\)=>requestAnimationFrame\(updateFallbackDisplay\)\)/,'Cliopatria render status is refreshed without waiting for unrelated map sources');
assert.match(app,/empire-territory-tooltip/,'historical territory hover tooltip is present');
assert.match(app,/queryRenderedFeatures\(event\.point,\{layers\}\)/,'hover tooltip resolves the territory under the pointer');
assert.match(css,/\.empire-details-panel\{position:absolute/,'details panel overlays rather than resizes the map');
assert.match(css,/\.empire-territory-tooltip/,'territory tooltip is styled');
assert.match(empire,/last: int = 2027/,'dominant-polity timeline supports the current year');
assert.match(empire,/else year \+ 1  # Never extrapolate/,'last dated snapshot is not extrapolated into unsupported years');

const blocks=timelineBlocks([{start:1900,end:1900,name:'Last known snapshot'}],-3000,2027);
assert.equal(blocks.at(-1).end,2027);
assert.equal(blocks.at(-1).segment,null,'timeline must expose an evidence gap after the last documented snapshot');
console.log('Context 1.3 historical tooltip, timeline and overlay assertions passed.');

// 1.3: the supplied spaceport art is the base marker; only a documented controller is badged.
{
 const {readFileSync}=await import('node:fs');
 const source=readFileSync(new URL('../app.js',import.meta.url),'utf8');
 const manifest=JSON.parse(readFileSync(new URL('../assets/icons/naval/manifest.json',import.meta.url),'utf8'));
 if(Object.keys(manifest).length!==39)throw new Error('expected 39 supplied icons');
 for(const item of Object.values(manifest))readFileSync(new URL('../assets/icons/naval/'+item.file,import.meta.url));
 if(source.includes('ports-spaceports.svg'))throw new Error('old spaceport art still referenced');
 if(source.includes('result?.operator,result?.owner'))throw new Error('operator/owner used as controller');
}

// 1.3: size totals count shared files once and never report unknown as zero.
{
 const {summarizeEstimates}=await import('../page-datasets.mjs');
 const one={sources:[{url:'same',bytes:100}]};
 const total=summarizeEstimates([{key:'a',bytes:5},{key:'b'},{key:'c'},{key:'o1',offline:'bundle'},{key:'o2',offline:'bundle'}],{a:one,b:one},1000);
 assert.deepEqual(total,{download:1100,unknown:1,cached:5});
 assert.equal(summarizeEstimates([{key:'c'}],{}).download,null);
}
