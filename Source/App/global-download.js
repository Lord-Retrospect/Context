const $=id=>document.getElementById(id);
const json=async(url,body)=>{const r=await fetch(url,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json();if(!r.ok)throw new Error(d.error||d.message||d.code||('HTTP '+r.status));return d;};
const size=n=>n===null||n===undefined?'not measured':n>=1e9?(n/1e9).toFixed(2)+' GB':(n/1e6).toFixed(1)+' MB';
const time=s=>!Number.isFinite(s)?'—':s>3600?(s/3600).toFixed(1)+' h':Math.ceil(s/60)+' min';
const rows=new Map();let timer=null;
const deletePackage=async id=>{const response=await fetch('/api/global-data/packages/'+encodeURIComponent(id),{method:'DELETE'});const data=await response.json();if(!response.ok)throw new Error(data.error||data.message||'Package deletion failed');return data;};

function row(d){
  let el=rows.get(d.id);
  if(!el){el=document.createElement('div');el.innerHTML='<b></b><span></span><progress max="100"></progress><small></small><button type="button" class="btn subtle small gd-delete-package" hidden>DELETE PACKAGE</button>';rows.set(d.id,el);$('gd-datasets').append(el);}
  const [name,info,bar,note,remove]=el.children;
  const percent=d.status==='complete'?100:d.size_bytes?Math.min(100,100*d.downloaded_bytes/d.size_bytes):0;
  el.className='gd-row gd-'+d.status;
  name.textContent=d.name;
  info.textContent=d.reused_bytes?'REUSED LOCALLY · '+size(d.reused_bytes):d.reused_records?'REUSED LOCALLY · '+d.reused_records+' records':d.status.toUpperCase()+' · '+(d.size_bytes!==null&&d.size_bytes!==undefined?size(d.downloaded_bytes)+' of '+size(d.size_bytes):'size not published by source');
  bar.value=percent;
  const noteParts=[];
  if(d.error)noteParts.push(d.error);
  if(d.records)noteParts.push(d.records.toLocaleString()+' records');
  noteParts.push(percent.toFixed(1)+'% complete');
  note.textContent=noteParts.join(' · ');
  remove.hidden=d.status!=='complete'||!d.id;
  remove.disabled=Boolean(window.__contextGlobalAcquisitionRunning);
  remove.onclick=async()=>{if(!window.confirm('Delete the locally stored package “'+d.name+'”? Features shared with other downloaded packages will be retained.'))return;remove.disabled=true;try{const result=await deletePackage(d.id);$('gd-summary').textContent='Deleted '+d.name+'. Removed '+(result.removed_features||0).toLocaleString()+' unshared records; reclaimed '+size(result.database_bytes_reclaimed||0)+' of database storage.';await poll();}catch(error){$('gd-summary').textContent='Could not delete '+d.name+': '+error.message;remove.disabled=false;}};
}

function render(state){
  const plan=state.plan,running=['running','stopping'].includes(state.status),selection=window.__contextOfflineSelection||{ids:[],snapshot_actions:[]};
  const snapshotActions=selection.snapshot_actions||[];
  const hasSelection=Boolean(selection.ids?.length||snapshotActions.length);
  window.__contextGlobalAcquisitionRunning=running;
  $('gd-start').disabled=running||Boolean(window.__contextSnapshotQueueRunning)||!hasSelection;
  $('gd-start').textContent=running?'DOWNLOADING…':window.__contextSnapshotQueueRunning?'REFRESHING…':'DOWNLOAD DATA';
  $('gd-pause').hidden=!running||state.status!=='running';
  $('gd-stop').hidden=!running;
  if(plan&&selection.include_osm)$('gd-preflight').textContent=plan.packet_count+' non-overlapping Geofabrik packets remain to download for the shared whole-globe OSM package ('+(plan.selected_packet_count??plan.packet_count)+' selected; '+(plan.reused_packet_count||0)+' previously completed packets reused). Measured compressed download payload: '+size(plan.download_bytes)+'. Reused local packet payload: '+size(plan.reused_bytes||0)+'. Largest pending packet: '+size(plan.largest_packet_bytes)+'. Available disk: '+size(plan.available_disk_bytes)+'. Final database growth and temporary processing space: '+(plan.final_storage_bytes===null?'not measured':size(plan.final_storage_bytes))+' / '+(plan.temporary_bytes===null?'not measured':size(plan.temporary_bytes))+'. '+plan.storage_note+' '+plan.restrictions+(plan.unavailable.length?' Unavailable: '+plan.unavailable.map(x=>x.name).join(', ')+'.':'')+' Live only, not included: '+plan.live_only.join('; ')+'.'+(snapshotActions.length?' Selected snapshot refreshes: '+snapshotActions.length+'; provider sizes are not published.':'');
  else if(selection.include_osm)$('gd-preflight').textContent='The shared global OSM package is selected. Click Download Data to measure pending packets, previously completed packets and available disk space; no download has started.'+(snapshotActions.length?' '+snapshotActions.length+' additional snapshot refresh actions are selected.':'');
  else if(snapshotActions.length)$('gd-preflight').textContent=snapshotActions.length+' independent snapshot refresh actions are selected. Their providers do not publish a comparable download-size estimate; the selected refreshes will run sequentially. No Geofabrik PBF packets will be downloaded.';
  else $('gd-preflight').textContent='Select downloadable categories in Offline Data Manager to calculate a preflight.';
  if(!state.datasets?.length)return;
  state.datasets.forEach(row);
  const total=state.total_bytes||0,done=state.downloaded_bytes||0,speed=state.speed_bytes_per_s||0,c=state.counts||{};
  $('gd-overall').value=total?100*done/total:0;
  $('gd-summary').textContent=state.status.replaceAll('_',' ').toUpperCase()+' · '+(total?(100*done/total).toFixed(1)+'% · '+size(done)+' of '+size(total)+', '+size(Math.max(0,total-done))+' left':'download byte size not published')+(state.reused_bytes?' · '+size(state.reused_bytes)+' reused locally':'')+' · '+(speed?size(speed)+'/s, about '+time((total-done)/speed)+' left':'speed —')+' · '+(c.complete||0)+' complete, '+(c.pending||0)+' pending, '+(c.failed||0)+' failed, '+(c.unavailable||0)+' unavailable, '+(c.cancelled||0)+' cancelled'+(state.current?' · Now: '+state.current:'')+(state.error?' · '+state.error:'');
}

async function poll(){
  clearTimeout(timer);
  try{const state=await json('/api/global-data/master/status');render(state);if(['running','stopping'].includes(state.status))timer=setTimeout(poll,1500);}
  catch(error){$('gd-summary').textContent='Status unavailable: '+error.message;timer=setTimeout(poll,5000);}
}

$('gd-start').addEventListener('click',async()=>{
  const button=$('gd-start'),selection=window.__contextOfflineSelection||{ids:[],snapshot_actions:[]};
  const ids=selection.ids||[],snapshotActions=selection.snapshot_actions||[];
  if(!ids.length&&!snapshotActions.length){$('gd-summary').textContent='Select at least one downloadable category in Offline Data Manager first.';return;}
  button.disabled=true;
  window.__contextResetSnapshotQueueCancel?.();
  try{
    const includeOsm=Boolean(selection.include_osm),snapshotLabels=selection.snapshot_labels||[];
    let plan=null;
    if(includeOsm){
      $('gd-summary').textContent='Measuring the selected shared OSM packet set. No download has started.';
      plan=await json('/api/global-data/master/plan',{});
      render({status:'ready',plan,datasets:[]});
    }else{
      $('gd-summary').textContent='Preparing the selected independent datasets. No download has started.';
      render({status:'ready',plan:null,datasets:[]});
    }
    const parts=[];
    if(ids.length)parts.push('Global acquisition categories: '+(selection.labels||[]).join(', ')+'.');
    if(snapshotActions.length)parts.push('Snapshot refreshes: '+snapshotLabels.join(', ')+'. These will run sequentially before global packet acquisition.');
    if(includeOsm&&plan.disk_space_assessment!=='sufficient'){$('gd-summary').textContent='Download blocked: insufficient available disk space for the largest packet, extraction/import working set and safety reserve. No download or snapshot refresh has started. Required: '+size(plan.minimum_required_disk_bytes)+'. Available: '+size(plan.available_disk_bytes)+'.';return;}
    if(includeOsm)parts.push('The selected OSM categories share one physical global PBF packet set; all supported OSM categories in those packets will be imported together. Download '+size(plan.download_bytes)+' cumulative compressed payload in '+plan.packet_count+' sequential packets? The cumulative total is not simultaneous disk use: each packet is deleted after successful import. '+(plan.reused_packet_count||0)+' previously completed packets will be reused. Available disk: '+size(plan.available_disk_bytes)+'. Minimum working-space requirement: '+size(plan.minimum_required_disk_bytes)+'. Final database growth remains unmeasured.');
    else if(ids.length)parts.push('No OSM packets will be downloaded. Only the selected independent worldwide sources will be acquired.');
    if(snapshotActions.length)parts.push('Cancel Pending will let the active refresh finish and cancel refreshes that have not started.');
    if(selection.size_text)parts.push(selection.size_text);
    if(!window.confirm(parts.join('\n\n'))){$('gd-summary').textContent='Nothing was downloaded.';return;}
    window.__contextAcquisitionConfirmed=true;
    let snapshotResult=null;
    if(snapshotActions.length){
      $('gd-summary').textContent='Refreshing '+snapshotActions.length+' selected snapshot sources before global acquisition…';
      if(typeof window.__contextQueueSelectedSnapshots!=='function')throw new Error('Snapshot refresh queue is unavailable.');
      snapshotResult=await window.__contextQueueSelectedSnapshots(snapshotActions);
      if(snapshotResult.cancelRequested||snapshotResult.cancelled){
        $('gd-summary').textContent='Snapshot refresh queue cancelled: '+snapshotResult.completed+' completed or attempted, '+snapshotResult.failures+' failed, '+snapshotResult.cancelled+' cancelled. Global acquisition was not started.';
        return;
      }
    }
    if(window.__contextSnapshotQueueCancelRequested?.()){
      $('gd-summary').textContent='Pending acquisition was cancelled before the global download began.';
      return;
    }
    if(ids.length){
      $('gd-summary').textContent='Starting selected global datasets…'+(snapshotResult?' Snapshot refreshes: '+snapshotResult.completed+' processed, '+snapshotResult.failures+' failed.':'');
      await json('/api/global-data/master/start',{confirm:true,selected_datasets:ids,include_osm:includeOsm});
      window.__contextGlobalAcquisitionRunning=true;
      await poll();
    }else{
      $('gd-summary').textContent='Snapshot refreshes processed: '+(snapshotResult?.completed||0)+' completed or attempted, '+(snapshotResult?.failures||0)+' failed or unavailable, '+(snapshotResult?.cancelled||0)+' cancelled. No global OSM packets were selected.';
    }
  }catch(error){window.__contextGlobalAcquisitionRunning=false;$('gd-summary').textContent='Could not start: '+error.message;}
  finally{
    window.__contextAcquisitionConfirmed=false;
    const current=window.__contextOfflineSelection||{ids:[],snapshot_actions:[]};
    button.disabled=Boolean(window.__contextGlobalAcquisitionRunning||window.__contextSnapshotQueueRunning)||!(current.ids?.length||(current.snapshot_actions||[]).length);
  }
});
$('gd-pause').addEventListener('click',async()=>{await json('/api/global-data/pause',{});$('gd-summary').textContent='Pausing safely…';poll();});
$('gd-stop').addEventListener('click',async()=>{if(!window.confirm('Stop the active global acquisition? The current transfer will stop at a safe boundary and completed packages will be retained.'))return;try{await json('/api/global-data/master/stop',{});$('gd-summary').textContent='Stop requested. Retaining completed packages…';poll();}catch(error){$('gd-summary').textContent='Stop request failed: '+error.message;}});
poll();
