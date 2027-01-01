// Pure helpers for the Empire map. No DOM or network access, so Node can test them.
export const FALLBACK_POLITY_COLOUR = '#9da984';

// Accepts the colour spellings MapLibre understands plus the 0xRRGGBB form used by
// the Cliopatria service. Anything else gives the fallback, never black.
export function normaliseColour(value, fallback = FALLBACK_POLITY_COLOUR) {
  if (typeof value !== 'string') return fallback;
  const text = value.trim();
  const long = text.match(/^(?:#|0x)([0-9a-f]{6}|[0-9a-f]{8})$/i);
  if (long) return '#' + long[1].toLowerCase();
  if (/^#[0-9a-f]{3,4}$/i.test(text)) return text.toLowerCase();
  if (/^(?:rgb|hsl)a?\([0-9.,%\s/+-]+\)$/i.test(text)) return text;
  return fallback;
}

// Dominant flag colour: ignore transparent pixels, group into 32-level RGB buckets,
// take the fullest bucket and return the mean of its pixels. Ties go to the bucket
// seen first, so the same image always gives the same answer.
export function dominantColour(rgba) {
  const buckets = new Map();
  for (let i = 0; i + 3 < rgba.length; i += 4) {
    if (rgba[i + 3] < 200) continue;
    const key = ((rgba[i] >> 5) << 6) | ((rgba[i + 1] >> 5) << 3) | (rgba[i + 2] >> 5);
    const bucket = buckets.get(key) || [0, 0, 0, 0];
    bucket[0] += 1; bucket[1] += rgba[i]; bucket[2] += rgba[i + 1]; bucket[3] += rgba[i + 2];
    buckets.set(key, bucket);
  }
  let best = null;
  for (const bucket of buckets.values()) if (!best || bucket[0] > best[0]) best = bucket;
  if (!best) return null;
  return '#' + [1, 2, 3].map(n => Math.round(best[n] / best[0]).toString(16).padStart(2, '0')).join('');
}

// Timeline segments as percentages of the slider range, with explicit gaps.
export function timelineBlocks(segments, first, last) {
  const span = last - first + 1, blocks = [];
  let cursor = first;
  const push = (start, end, segment) => blocks.push({start, end, segment, width: 100 * (end - start + 1) / span});
  for (const segment of [...segments].sort((a, b) => a.start - b.start)) {
    const start = Math.max(segment.start, cursor), end = Math.min(segment.end, last);
    if (end < start) continue;
    if (start > cursor) push(cursor, start - 1, null);
    push(start, end, segment);
    cursor = end + 1;
  }
  if (cursor <= last) push(cursor, last, null);
  return blocks;
}
