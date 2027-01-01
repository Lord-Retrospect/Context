const $=id=>document.getElementById(id);
const json=async(url,body)=>{const r=await fetch(url,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json();if(!r.ok)throw new Error(d.error||d.message||d.code||('HTTP '+r.status));return d;};
const size=n=>n===null||n===undefined?'not measured':n>=1e9?(n/1e9).toFixed(2)+' GB':(n/1e6).toFixed(1)+' MB';
const time=s=>!Number.isFinite(s)?'—':s>3600?(s/3600).toFixed(1)+' h':Math.ceil(s/60)+' min';
const rows=new Map();let timer=null;

function row(d){
  let el=rows.get(d.id);
  if(!el){el=document.createElement('div');el.innerHTML='<b></b><span></span><progress max="100"></progress><small></small>';rows.set(d.id,el);$('gd-datasets').append(el);}
  const [name,info,bar,note]=el.children;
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
}

function render(state){
  const plan=state.plan,running=state.status==='running',selection=window.__contextOfflineSelection||{ids:[]};
  window.__contextGlobalAcquisitionRunning=running;
  $('gd-start').disabled=running||!selection.ids?.length;
  $('gd-start').textContent=running?'DOWNLOADING…':'DOWNLOAD DATA';
  $('gd-pause').hidden=!running;
  if(plan&&selection.include_osm)$('gd-preflight').textContent=plan.packet_count+' non-overlapping Geofabrik packets remain to download for the shared whole-globe OSM package ('+(plan.selected_packet_count??plan.packet_count)+' selected; '+(plan.reused_packet_count||0)+' previously completed packets reused). Measured compressed download payload: '+size(plan.download_bytes)+'. Reused local packet payload: '+size(plan.reused_bytes||0)+'. Largest pending packet: '+size(plan.largest_packet_bytes)+'. Available disk: '+size(plan.available_disk_bytes)+'. Final database growth and temporary processing space: '+(plan.final_storage_bytes===null?'not measured':size(plan.final_storage_bytes))+' / '+(plan.temporary_bytes===null?'not measured':size(plan.temporary_bytes))+'. '+plan.storage_note+' '+plan.restrictions+(plan.unavailable.length?' Unavailable: '+plan.unavailable.map(x=>x.name).join(', ')+'.':'')+' Live only, not included: '+plan.live_only.join('; ')+'.';
  else $('gd-preflight').textContent=selection.include_osm?'The shared global OSM package is selected. Click Download Data to measure pending packets, previously completed packets and available disk space; no download has started.':!selection.ids?.length?'Select downloadable categories in Offline Data Manager to calculate a preflight.':'No OSM packet bundle is selected. Only the independently selected worldwide datasets will be acquired; their providers do not publish a comparable compressed download-size estimate. No Geofabrik PBF packets will be downloaded.';
  if(!state.datasets?.length)return;
  state.datasets.forEach(row);
  const total=state.total_bytes||0,done=state.downloaded_bytes||0,speed=state.speed_bytes_per_s||0,c=state.counts||{};
  $('gd-overall').value=total?100*done/total:0;
  $('gd-summary').textContent=state.status.replaceAll('_',' ').toUpperCase()+' · '+(total?(100*done/total).toFixed(1)+'% · '+size(done)+' of '+size(total)+', '+size(Math.max(0,total-done))+' left':'download byte size not published')+(state.reused_bytes?' · '+size(state.reused_bytes)+' reused locally':'')+' · '+(speed?size(speed)+'/s, about '+time((total-done)/speed)+' left':'speed —')+' · '+(c.complete||0)+' complete, '+(c.pending||0)+' pending, '+(c.failed||0)+' failed, '+(c.unavailable||0)+' unavailable, '+(c.cancelled||0)+' cancelled'+(state.current?' · Now: '+state.current:'')+(state.error?' · '+state.error:'');
}

async function poll(){
  clearTimeout(timer);
  try{const state=await json('/api/global-data/master/status');render(state);if(state.status==='running')timer=setTimeout(poll,1500);}
  catch(error){$('gd-summary').textContent='Status unavailable: '+error.message;timer=setTimeout(poll,5000);}
}

$('gd-start').addEventListener('click',async()=>{
  const button=$('gd-start'),selection=window.__contextOfflineSelection||{ids:[]};
  if(!selection.ids?.length){$('gd-summary').textContent='Select at least one downloadable category in Offline Data Manager first.';return;}
  button.disabled=true;
  try{
    const includeOsm=Boolean(selection.include_osm);
    let plan=null;
    if(includeOsm){
      $('gd-summary').textContent='Measuring the selected shared OSM packet set. No download has started.';
      plan=await json('/api/global-data/master/plan',{});
      render({status:'ready',plan,datasets:[]});
    }else{
      $('gd-summary').textContent='Preparing the selected independent datasets. No OSM packet download will start.';
      render({status:'ready',plan:null,datasets:[]});
    }
    const names=(selection.labels||[]).join(', ');
    const prompt=includeOsm
      ?'Selected categories: '+names+'.\\n\\nThe selected OSM categories share one physical global PBF packet set; all supported OSM categories in those packets will be imported together.\\n\\nDownload '+size(plan.download_bytes)+' in '+plan.packet_count+' pending packets? '+(plan.reused_packet_count||0)+' previously completed packets will be reused.\\nAvailable disk: '+size(plan.available_disk_bytes)+'. Final database and temporary space are not yet measured.'
      :'Selected independent datasets: '+names+'.\\n\\nNo OSM packets will be downloaded. Source download sizes and final storage are not published or measured for these datasets.';
    if(!window.confirm(prompt)){$('gd-summary').textContent='Nothing was downloaded.';return;}
    await json('/api/global-data/master/start',{confirm:true,selected_datasets:selection.ids,include_osm:includeOsm});
    await poll();
  }catch(error){$('gd-summary').textContent='Could not start: '+error.message;}
  finally{if($('gd-pause').hidden)button.disabled=!(window.__contextOfflineSelection?.ids?.length);}
});
$('gd-pause').addEventListener('click',async()=>{await json('/api/global-data/pause',{});$('gd-summary').textContent='Pausing…';poll();});
poll();
