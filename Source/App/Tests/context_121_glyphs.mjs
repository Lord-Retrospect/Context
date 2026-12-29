import fs from 'node:fs';
import assert from 'node:assert/strict';
// Execute the real request transform; a source-string assertion missed a broken regex here.
const src = fs.readFileSync(new URL('../app.js', import.meta.url), 'utf8');
const start = src.indexOf('function mapResourceTransform(');
const end = src.indexOf('\nfunction styleValueContainsNull', start);
const transform = new Function(src.slice(start, end) + '; return mapResourceTransform;')();
const base = 'https://tiles.openfreemap.org/fonts/';
assert.equal(transform(base + 'Open%20Sans%20Regular,Arial%20Unicode%20MS%20Regular/0-255.pbf', 'Glyphs').url,
  'ctxcache://tile/' + base + 'Noto%20Sans%20Regular/0-255.pbf');
assert.equal(transform(base + 'Open%20Sans%20Bold/256-511.pbf', 'Glyphs').url,
  'ctxcache://tile/' + base + 'Noto%20Sans%20Bold/256-511.pbf');
console.log('Glyph request rewrite passed.');
