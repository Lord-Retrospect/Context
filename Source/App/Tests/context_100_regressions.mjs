import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const appPath = new URL('../app.js', import.meta.url);
const source = fs.readFileSync(appPath, 'utf8');
const css = fs.readFileSync(new URL('../styles.css', import.meta.url), 'utf8');
const start = source.indexOf('function styleValueContainsNull');
const end = source.indexOf('async function loadCachedMapStyle', start);
assert.ok(start >= 0 && end > start, 'Map style normalizer must be present.');
const sandbox = {};
vm.runInNewContext(source.slice(start, end) + '\nglobalThis.normalizeMapStyleDefinition=normalizeMapStyleDefinition;', sandbox);
const style = { layers: [
  { id: 'highway-shield-us-interstate', type: 'symbol', filter: ['all', ['<=', 'ref_length', null], ['in', 'network', 'us-interstate']], layout: {} },
  { id: 'unrelated-layer', type: 'line', filter: ['==', 'class', 'primary'], layout: {} }
] };
const normalized = sandbox.normalizeMapStyleDefinition(style);
const interstate = normalized.layers[0];
assert.equal(interstate.metadata['context:null-filter-corrected'], true);
assert.deepEqual(JSON.parse(JSON.stringify(interstate.filter)), ['all', ['==', ['get', 'network'], 'us-interstate'], ['==', ['geometry-type'], 'LineString'], ['>=', ['to-number', ['get', 'ref_length'], -1], 1], ['<=', ['to-number', ['get', 'ref_length'], -1], 6]]);
assert.deepEqual(JSON.parse(JSON.stringify(normalized.layers[1].filter)), ['==', 'class', 'primary']);
assert.ok(source.includes("url+':v5'"), 'Map style cache key must be versioned to v5.');
assert.match(source, /d\?\.status==='unavailable'/);
assert.match(source, /previously loaded orbital records were retained/);
assert.match(css, /map-legend-approved-icon[^}]*background-size:90px 216px/);
assert.match(css, /orbital-type-swatch[^}]*background-size:90px 216px/);
console.log('Context 1.0 regression checks passed: malformed interstate numeric filter corrected; sprite sheet rows remain addressable; unavailable satellite groups handled as partial failures.');
