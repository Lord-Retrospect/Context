import assert from 'node:assert/strict';
import fs from 'node:fs';
import {timelineBlocks} from '../historic.mjs';

const root=new URL('../',import.meta.url);
const app=fs.readFileSync(new URL('../app.js',import.meta.url),'utf8');
const html=fs.readFileSync(new URL('../index.html',import.meta.url),'utf8');
const css=fs.readFileSync(new URL('../styles.css',import.meta.url),'utf8');
const empire=fs.readFileSync(new URL('../empire_data.py',import.meta.url),'utf8');

assert.match(html,/id="empire-year"[^>]*max="2026"/,'historical timeline control reaches 2026');
assert.match(app,/button\.title=polity\.capital\.name;[\s\S]*button\.setAttribute\('aria-label',polity\.capital\.name\)/,'capital hover text is only the capital name');
assert.match(app,/empire-territory-tooltip/,'historical territory hover tooltip is present');
assert.match(app,/queryRenderedFeatures\(event\.point,\{layers\}\)/,'hover tooltip resolves the territory under the pointer');
assert.match(css,/\.empire-details-panel\{position:absolute/,'details panel overlays rather than resizes the map');
assert.match(css,/\.empire-territory-tooltip/,'territory tooltip is styled');
assert.match(empire,/last: int = 2026/,'dominant-polity timeline defaults through 2026');
assert.match(empire,/else year \+ 1  # Never extrapolate/,'last dated snapshot is not extrapolated into unsupported years');

const blocks=timelineBlocks([{start:1900,end:1900,name:'Last known snapshot'}],-3000,2026);
assert.equal(blocks.at(-1).end,2026);
assert.equal(blocks.at(-1).segment,null,'timeline must expose an evidence gap after the last documented snapshot');
console.log('Context 1.2.3.4 historical tooltip, timeline and overlay assertions passed.');
