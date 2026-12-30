import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const appPath = new URL('../app.js', import.meta.url);
const source = fs.readFileSync(appPath, 'utf8');
const css = fs.readFileSync(new URL('../styles.css', import.meta.url), 'utf8');
const start = source.indexOf('const ROAD_SHIELD_LAYER_IDS');
const end = source.indexOf('async function loadCachedMapStyle', start);
assert.ok(start >= 0 && end > start, 'Road-shield style normalizer must be present.');
const sandbox = {};
vm.runInNewContext(source.slice(start, end) + '\nglobalThis.normalizeMapStyleDefinition=normalizeMapStyleDefinition;', sandbox);
const style = { layers: [
  { id: 'highway-shield-non-us', type: 'symbol', filter: ['all', ['<=', ['get', 'ref_length'], 6], ['match', ['get', 'network'], ['us-highway', 'us-interstate', 'us-state'], false, true]], layout: {} },
  { id: 'highway-shield-us-interstate', type: 'symbol', filter: ['all', ['<=', ['get', 'ref_length'], 6], ['match', ['get', 'network'], ['us-interstate'], true, false]], layout: {} },
  { id: 'road_shield_us', type: 'symbol', filter: ['all', ['<=', ['get', 'ref_length'], 6], ['match', ['get', 'network'], ['us-highway', 'us-state'], true, false]], layout: {} },
  { id: 'unrelated-layer', type: 'line', filter: ['==', ['get', 'class'], 'primary'], layout: {} }
] };
const normalized = sandbox.normalizeMapStyleDefinition(style);
for (const id of ['highway-shield-non-us', 'highway-shield-us-interstate', 'road_shield_us']) {
  const layer = normalized.layers.find(item => item.id === id);
  const filter = JSON.stringify(layer.filter);
  assert.equal(layer.metadata['context:ref-length-null-guarded'], true, id + ' must be marked as normalized.');
  assert.ok(filter.includes('"has","ref_length"'), id + ' must guard absent ref_length values.');
  assert.ok(filter.includes('"to-number",["get","ref_length"],0'), id + ' must coerce ref_length with a numeric fallback.');
  assert.ok(filter.includes('"match"') || filter.includes('"network"'), id + ' must retain its network classification.');
}
assert.deepEqual(JSON.parse(JSON.stringify(normalized.layers[3].filter)), ['==', ['get', 'class'], 'primary']);
assert.ok(source.includes("url+':v5'"), 'Map style cache key must be versioned to v5.');
assert.match(source, /d\?\.status==='unavailable'/);
assert.match(source, /previously loaded orbital records were retained/);
assert.match(css, /map-legend-approved-icon[^}]*background-size:90px 216px/);
assert.match(css, /orbital-type-swatch[^}]*background-size:90px 216px/);
console.log('Context 1.0 regression checks passed: all road-shield ref_length filters guard null/missing numeric values; sprite sheet rows remain addressable; unavailable satellite groups handled as partial failures.');
