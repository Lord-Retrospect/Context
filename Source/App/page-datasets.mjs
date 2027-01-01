// Per-page dataset lists and the one acquisition queue that both these lists and the
// Offline Data Manager use. The catalogue is the Offline Data Manager inventory.

export const PAGES = ['overview', 'events', 'statistics', 'commodities', 'empire', 'news', 'finances'];
export const ORBITAL_GROUPS = {stations: 'Space Stations', active: 'Spacecraft and active satellites',
  starlink: 'Satellites · Starlink', weather: 'Satellites · Weather', communications: 'Satellites · Communications',
  navigation: 'Satellites · Navigation', military: 'Satellites · Military', science: 'Satellites · Science'};

const size = n => !n ? null : n >= 1e9 ? (n / 1e9).toFixed(2) + ' GB' : n >= 1e6 ? (n / 1e6).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1e3)) + ' KB';

// One row per separately acquirable packet. The orbital catalogue expands into its groups.
export function rowsForPage(datasets, page) {
  const rows = [];
  for (const item of datasets || []) {
    if (!(item.pages || []).includes(page)) continue;
    const actions = (item.actions || (item.action ? [item.action] : [])).filter(Boolean);
    if (item.key === 'orbital') {
      for (const url of actions) {
        const group = new URL(url, 'http://local').searchParams.get('group');
        rows.push({id: 'orbital:' + group, label: ORBITAL_GROUPS[group] || group, description: 'Orbital Objects catalogue (CelesTrak).',
          offline: item.offline, cached: (item.cached_groups || []).includes(group), url, estimate: null, basis: 'not published by the source'});
      }
      continue;
    }
    rows.push({id: item.key, label: item.label, description: item.description, offline: item.offline,
      cached: item.status === 'cached', url: item.offline === 'snapshot' ? actions[0] || null : null,
      estimate: item.estimate_bytes, basis: item.estimate_basis, updated: item.modified_at, bytes: item.bytes});
  }
  return rows;
}

export function stateOf(row, job) {
  if (job) return job.state;
  if (row.offline === 'live') return 'live';
  if (row.cached) return 'cached';
  if (row.offline === 'viewport') return 'viewport';
  if (row.offline === 'bundle') return 'bundle';
  return 'available';
}

const STATE_TEXT = {cached: 'LOCAL COPY', available: 'AVAILABLE', live: 'LIVE ONLY', viewport: 'CACHED AS VIEWED',
  bundle: 'GLOBAL PACKAGE', queued: 'QUEUED', downloading: 'DOWNLOADING', complete: 'COMPLETE', failed: 'FAILED'};

export function createAcquisitionQueue(request, onChange = () => {}) {
  const jobs = new Map(); // url -> {state, error, promise}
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
        // A stale fallback keeps the old copy but is not a successful update.
        if (['unavailable', 'error', 'stale', 'busy'].includes(result?.status)) throw new Error(result.warning || result.error || 'Source ' + result.status + '; existing data kept.');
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

const selected = new Set();

export function renderPageDatasets(inventory, queue, {onAcquired, openManager}) {
  for (const page of PAGES) {
    const view = document.getElementById('view-' + page);
    if (!view) continue;
    let host = document.getElementById('page-datasets-' + page);
    if (!host) {
      host = document.createElement('details'); host.id = 'page-datasets-' + page; host.className = 'panel page-datasets';
      const anchor = page === 'overview' ? document.getElementById('sync-panel') : null;
      if (anchor) anchor.append(host); else view.querySelector('.page-head')?.after(host);
    }
    const rows = rowsForPage(inventory?.datasets, page);
    host.replaceChildren();
    const summary = document.createElement('summary');
    summary.textContent = 'Page datasets · ' + rows.filter(row => row.cached).length + ' local of ' + rows.length;
    host.append(summary);
    const eligible = [];
    for (const row of rows) {
      const job = row.url ? queue.job(row.url) : null, state = stateOf(row, job);
      const line = document.createElement('label'); line.className = 'page-dataset is-' + state;
      const box = document.createElement('input'); box.type = 'checkbox';
      box.disabled = !row.url || state === 'queued' || state === 'downloading';
      box.checked = selected.has(row.url) && !box.disabled;
      box.addEventListener('change', () => { if (box.checked) selected.add(row.url); else selected.delete(row.url); });
      if (row.url && !row.cached) eligible.push({url: row.url, box});
      const text = document.createElement('span'), name = document.createElement('span');
      name.textContent = row.label;
      const details = document.createElement('small');
      details.textContent = [row.description,
        row.offline === 'live' ? null : 'Size: ' + (size(row.estimate) ? '≈ ' + size(row.estimate) + ' (' + row.basis + ')' : 'unavailable'),
        row.updated ? 'Last acquired ' + new Date(row.updated).toLocaleString() : null,
        row.cached && row.url ? 'Update availability is not published; select to check for a newer copy.' : null,
        job?.error].filter(Boolean).join(' · ');
      text.append(name, details);
      const badge = document.createElement('b'); badge.className = 'state'; badge.textContent = STATE_TEXT[state] || state;
      line.append(box, text, badge); host.append(line);
    }
    const actions = document.createElement('div'); actions.className = 'sync-actions';
    const button = (label, run) => { const el = document.createElement('button'); el.type = 'button'; el.className = 'btn subtle small'; el.textContent = label; el.addEventListener('click', run); actions.append(el); };
    button('SELECT ALL NOT LOCAL', () => eligible.forEach(({url, box}) => { selected.add(url); box.checked = true; }));
    button('CLEAR', () => { rows.forEach(row => selected.delete(row.url)); host.querySelectorAll('input').forEach(box => { box.checked = false; }); });
    button('DOWNLOAD SELECTED', async () => {
      const urls = rows.filter(row => row.url && selected.has(row.url)).map(row => row.url);
      if (!urls.length) return;
      urls.forEach(url => selected.delete(url));
      await Promise.all(urls.map(url => queue.enqueue(url)));
      await onAcquired();
    });
    button('CANCEL PENDING', () => queue.cancelPending());
    if (rows.some(row => row.offline === 'bundle')) button('OPEN GLOBAL PACKAGE', openManager);
    host.append(actions);
  }
}
