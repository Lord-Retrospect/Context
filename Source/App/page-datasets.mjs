// Per-page dataset lists and the one acquisition queue shared with the Offline Data Manager.
export const PAGES = ['overview', 'events', 'statistics', 'commodities', 'empire', 'news', 'finances'];
export const ORBITAL_GROUPS = {stations: 'Space Stations', active: 'Spacecraft and active satellites',
  starlink: 'Satellites · Starlink', weather: 'Satellites · Weather', communications: 'Satellites · Communications',
  navigation: 'Satellites · Navigation', military: 'Satellites · Military', science: 'Satellites · Science'};

export const formatDatasetSize = n => n === null || n === undefined || n === '' || !Number.isFinite(Number(n)) ? null : Number(n) === 0 ? '0 B' : Number(n) >= 1e9 ? (Number(n) / 1e9).toFixed(2) + ' GB' : Number(n) >= 1e6 ? (Number(n) / 1e6).toFixed(1) + ' MB' : Math.max(1, Math.round(Number(n) / 1e3)) + ' KB';
const size = formatDatasetSize;
const CACHED_STATES = new Set(['cached', 'complete']);

// One row per separately refreshable dataset. OSM layer rows share the same global PBF packet set.
export function rowsForPage(datasets, page) {
  const rows = [];
  for (const item of datasets || []) {
    if (!(item.pages || []).includes(page)) continue;
    const actions = (item.actions || (item.action ? [item.action] : [])).filter(Boolean);
    if (item.key === 'orbital') {
      for (const url of actions) {
        const group = new URL(url, 'http://local').searchParams.get('group');
        const cached = (item.cached_groups || []).includes(group);
        rows.push({id: 'orbital:' + group, label: ORBITAL_GROUPS[group] || group, description: 'Orbital Objects catalogue (CelesTrak).',
          offline: item.offline, cached, url, estimate: null, basis: 'not published by the source'});
      }
      continue;
    }
    rows.push({id: item.key, label: item.label, description: item.description, offline: item.offline,
      cached: CACHED_STATES.has(item.status), partial: item.status === 'partial_cached',
      url: item.offline === 'snapshot' ? actions[0] || null : null,
      estimate: item.estimate_bytes, basis: item.estimate_basis, estimateScope: item.estimate_scope,
      updated: item.modified_at, bytes: item.bytes, localRecords: item.local_record_count});
  }
  return rows;
}

export function stateOf(row, job) {
  if (job) return job.state;
  if (row.cached) return 'cached';
  if (row.partial) return 'partial';
  if (row.offline === 'live') return 'live';
  if (row.offline === 'viewport') return 'viewport';
  if (row.offline === 'bundle') return 'bundle';
  return 'available';
}

const STATE_TEXT = {cached: 'LOCAL COPY', partial: 'PARTIAL LOCAL CACHE', available: 'AVAILABLE', live: 'STREAMED LIVE',
  viewport: 'STREAMED / VIEWPORT CACHE', bundle: 'GLOBAL PACKAGE', queued: 'QUEUED', downloading: 'DOWNLOADING',
  complete: 'COMPLETE', failed: 'FAILED', cancelled: 'CANCELLED'};
const selected = new Set();
if (typeof window !== 'undefined') window.__contextPageDatasetSelection = selected;

export function createAcquisitionQueue(request, onChange = () => {}) {
  const jobs = new Map();
  let chain = Promise.resolve();
  function enqueue(url) {
    const existing = jobs.get(url);
    if (existing && (existing.state === 'queued' || existing.state === 'downloading')) return existing.promise;
    const job = {state: 'queued', error: null};
    jobs.set(url, job);
    job.promise = chain.then(async () => {
      if (job.state !== 'queued') return job;
      job.state = 'downloading'; onChange();
      try {
        const result = await request(url);
        if (result?.status === 'cancelled') { job.state = 'cancelled'; job.error = null; onChange(); return job; }
        if (['unavailable', 'error', 'stale', 'busy'].includes(result?.status))
          throw new Error(result.warning || result.error || 'Source ' + result.status + '; existing data kept.');
        job.state = 'complete';
      } catch (error) { job.state = 'failed'; job.error = String(error?.message || error); }
      onChange();
      return job;
    });
    chain = job.promise;
    onChange();
    return job.promise;
  }
  function cancelPending() {
    for (const [url, job] of jobs) if (job.state === 'queued') { job.state = 'cancelled'; jobs.delete(url); }
    onChange();
  }
  return {enqueue, cancelPending, job: url => jobs.get(url)};
}

export function renderPageDatasets(inventory, queue, {onAcquired, openManager}) {
  for (const page of PAGES) {
    const view = document.getElementById('view-' + page);
    if (!view) continue;
    let host = document.getElementById('page-datasets-' + page);
    const rows = rowsForPage(inventory?.datasets, page);
    if (!rows.length) { host?.remove(); continue; }
    const wasOpen = host?.open || false;
    if (!host) {
      host = document.createElement('details'); host.id = 'page-datasets-' + page; host.className = 'panel page-datasets';
      const anchor = page === 'overview' ? document.getElementById('sync-panel') : null;
      if (anchor) anchor.append(host); else view.querySelector('.page-head')?.after(host);
    }
    host.open = wasOpen;
    host.replaceChildren();
    const pageUrls = rows.filter(row => row.url).map(row => row.url);
    const hasBundle = rows.some(row => row.offline === 'bundle');
    const bundleSelected = hasBundle && selected.has('bundle:osm-infrastructure');
    const selectedCount = pageUrls.filter(url => selected.has(url)).length + (bundleSelected ? 1 : 0);
    const summary = document.createElement('summary');
    summary.textContent = 'PAGE DATASETS · ' + rows.filter(row => row.cached).length + ' local · ' + rows.filter(row => row.partial).length + ' partial · ' + rows.filter(row => row.offline === 'live').length + ' streamed · ' + selectedCount + ' selected';
    host.append(summary);
    const eligible = [];
    for (const row of rows) {
      const job = row.url ? queue.job(row.url) : null, state = stateOf(row, job);
      const line = document.createElement('div'); line.className = 'page-dataset is-' + state;
      const text = document.createElement('span'), name = document.createElement('span');
      name.textContent = row.label;
      const details = document.createElement('small');
      const estimate = row.offline === 'live' ? null : row.estimateScope === 'shared'
        ? 'Shared global packet set: ' + (size(row.estimate) ? '≈ ' + size(row.estimate) : 'not yet measured') + ' · shared by OSM infrastructure layers; not additive'
        : 'Packet size: ' + (size(row.estimate) ? '≈ ' + size(row.estimate) + (row.basis ? ' (' + row.basis + ')' : '') : 'unavailable from source');
      details.textContent = [row.description, estimate, row.localRecords ? row.localRecords.toLocaleString() + ' local records' : null,
        row.updated ? 'Last acquired ' + new Date(row.updated).toLocaleString() : null,
        row.cached && row.url ? 'Select to check/refresh this local copy.' : null,
        row.partial ? 'Some local records exist; global coverage is not complete.' : null,
        row.offline === 'bundle' ? 'Shared-source limitation: Geofabrik PBF packets contain all supported OSM infrastructure layers. Selecting this package imports all OSM categories together; the shared estimate is not additive.' : null,
        job?.error].filter(Boolean).join(' · ');
      text.append(name, details);
      const badge = document.createElement('b'); badge.className = 'state'; badge.textContent = STATE_TEXT[state] || state;
      const action = document.createElement('button'); action.type = 'button'; action.className = 'btn subtle small dataset-action';
      if (row.url) {
        const busy = state === 'queued' || state === 'downloading';
        action.textContent = busy ? STATE_TEXT[state] : selected.has(row.url) ? 'SELECTED' : row.cached ? 'SELECT UPDATE' : 'SELECT';
        action.disabled = busy || state === 'complete';
        action.setAttribute('aria-pressed', String(selected.has(row.url)));
        action.addEventListener('click', () => {
          if (selected.has(row.url)) selected.delete(row.url); else selected.add(row.url);
          renderPageDatasets(inventory, queue, {onAcquired, openManager});
        });
        if (!row.cached && state !== 'complete') eligible.push(row.url);
      } else if (row.offline === 'bundle') {
        if (row.cached) { action.textContent = 'LOCAL PACKAGE'; action.disabled = true; }
        else {
          action.textContent = selected.has('bundle:osm-infrastructure') ? 'SELECTED' : 'SELECT SHARED PACKAGE';
          action.setAttribute('aria-pressed', String(selected.has('bundle:osm-infrastructure')));
          action.addEventListener('click', () => {
            if (selected.has('bundle:osm-infrastructure')) selected.delete('bundle:osm-infrastructure');
            else selected.add('bundle:osm-infrastructure');
            renderPageDatasets(inventory, queue, {onAcquired, openManager});
          });
        }
      } else if (row.offline === 'live') {
        action.textContent = 'STREAMED LIVE'; action.disabled = true;
      } else if (row.offline === 'viewport') {
        action.textContent = row.cached ? 'LOCAL CACHE' : 'STREAMED; CACHES AS VIEWED'; action.disabled = true;
      } else {
        action.textContent = row.cached ? 'LOCAL COPY' : 'NOT AVAILABLE'; action.disabled = true;
      }
      line.append(text, badge, action); host.append(line);
    }
    const actions = document.createElement('div'); actions.className = 'sync-actions page-dataset-actions';
    const button = (label, run, disabled = false) => { const el = document.createElement('button'); el.type = 'button'; el.className = 'btn subtle small'; el.textContent = label; el.disabled = disabled; el.addEventListener('click', run); actions.append(el); };
    button('SELECT ALL NOT LOCAL', () => { eligible.forEach(url => selected.add(url)); if (hasBundle && rows.some(row => row.offline === 'bundle' && !row.cached)) selected.add('bundle:osm-infrastructure'); renderPageDatasets(inventory, queue, {onAcquired, openManager}); });
    button('CLEAR SELECTION', () => { pageUrls.forEach(url => selected.delete(url)); if (hasBundle) selected.delete('bundle:osm-infrastructure'); renderPageDatasets(inventory, queue, {onAcquired, openManager}); });
    button(bundleSelected && pageUrls.every(url => !selected.has(url)) ? 'OPEN GLOBAL PACKAGE MANAGER' : 'DOWNLOAD SELECTED', async () => {
      const urls = pageUrls.filter(url => selected.has(url)), useBundle = hasBundle && selected.has('bundle:osm-infrastructure');
      urls.forEach(url => selected.delete(url)); if (useBundle) selected.delete('bundle:osm-infrastructure');
      if (urls.length) { await Promise.all(urls.map(url => queue.enqueue(url))); await onAcquired(); }
      if (useBundle) openManager();
    }, selectedCount === 0);
    button('CANCEL PENDING', () => queue.cancelPending());
    if (rows.some(row => row.offline === 'bundle')) button('OPEN GLOBAL PACKAGE MANAGER', openManager);
    host.append(actions);
  }
  if (typeof window !== 'undefined') window.__contextSyncOfflineManagerSelection?.();
}

// 1.3: selected-download total. A URL shared by several datasets is counted once.
export function summarizeEstimates(items, estimates, sharedPackageBytes = null) {
  const urls = new Map(); let unknown = 0, cached = 0, shared = false;
  for (const item of items || []) {
    cached += Number(item.bytes) || 0;
    if (item.offline === 'bundle') { shared = true; continue; }
    const found = estimates?.[item.key];
    if (!found?.sources?.length) { unknown++; continue; }
    for (const source of found.sources) urls.set(source.url, source.bytes);
  }
  let download = [...urls.values()].reduce((sum, n) => sum + n, 0);
  if (shared) { if (sharedPackageBytes === null || sharedPackageBytes === undefined) unknown++; else download += sharedPackageBytes; }
  return {download: urls.size || (shared && sharedPackageBytes > 0) ? download : null, unknown, cached};
}
