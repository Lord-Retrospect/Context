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
  info.textContent=d.status.toUpperCase()+' · '+(d.size_bytes!==null&&d.size_bytes!==undefined?size(d.downloaded_bytes)+' of '+size(d.size_bytes):'size not published by source');
  bar.value=percent;
  const noteParts=[];
  if(d.error)noteParts.push(d.error);
  if(d.records)noteParts.push(d.records.toLocaleString()+' records');
  noteParts.push(percent.toFixed(1)+'% complete');
  note.textContent=noteParts.join(' · ');
}

function render(state){
  const plan=state.plan,running=state.status==='running';
  $('gd-start').disabled=running;
  $('gd-start').textContent=running?'DOWNLOADING…':'DOWNLOAD ALL GLOBAL DATA';
  $('gd-pause').hidden=!running;
  if(plan)$('gd-preflight').textContent=plan.packet_count+' non-overlapping Geofabrik regional packets cover the whole globe and contain the supported OpenStreetMap infrastructure categories. Measured compressed PBF payload: '+size(plan.download_bytes)+'. Largest packet: '+size(plan.largest_packet_bytes)+'. Worldwide airport and spaceport datasets are separate source responses; their sizes are not included in the measured PBF total because the providers do not publish comparable compressed packet sizes. Free disk: '+size(plan.available_disk_bytes)+'. '+plan.storage_note+' '+plan.restrictions+(plan.unavailable.length?' Unavailable: '+plan.unavailable.map(x=>x.name).join(', ')+'.':'')+' Live only, not included: '+plan.live_only.join('; ')+'.';
  if(!state.datasets?.length)return;
  state.datasets.forEach(row);
  const total=state.total_bytes||0,done=state.downloaded_bytes||0,speed=state.speed_bytes_per_s||0,c=state.counts||{};
  $('gd-overall').value=total?100*done/total:0;
  $('gd-summary').textContent=state.status.replaceAll('_',' ').toUpperCase()+' · '+(total?(100*done/total).toFixed(1):0)+'% · '+size(done)+' of '+size(total)+', '+size(Math.max(0,total-done))+' left · '+(speed?size(speed)+'/s, about '+time((total-done)/speed)+' left':'speed —')+' · '+(c.complete||0)+' complete, '+(c.pending||0)+' pending, '+(c.failed||0)+' failed, '+(c.unavailable||0)+' unavailable'+(state.current?' · Now: '+state.current:'')+(state.error?' · '+state.error:'');
}

async function poll(){
  clearTimeout(timer);
  try{const state=await json('/api/global-data/master/status');render(state);if(state.status==='running')timer=setTimeout(poll,1500);}
  catch(error){$('gd-summary').textContent='Status unavailable: '+error.message;timer=setTimeout(poll,5000);}
}

$('gd-start').addEventListener('click',async()=>{
  const button=$('gd-start');button.disabled=true;
  try{
    $('gd-summary').textContent='Measuring every packet. This can take a few minutes…';
    const plan=await json('/api/global-data/master/plan',{});
    render({status:'ready',plan,datasets:[]});
    const ok=window.confirm('Download about '+size(plan.download_bytes)+' of data in '+plan.packet_count+' packets?\n\nFree disk: '+size(plan.available_disk_bytes)+'.\nThe database will need more space, which has not been measured. This may take many hours and use your data allowance.');
    if(!ok){$('gd-summary').textContent='Nothing was downloaded.';return;}
    await json('/api/global-data/master/start',{confirm:true});
    await poll();
  }catch(error){$('gd-summary').textContent='Could not start: '+error.message;}
  finally{if($('gd-pause').hidden)button.disabled=false;}
});
$('gd-pause').addEventListener('click',async()=>{await json('/api/global-data/pause',{});$('gd-summary').textContent='Pausing…';poll();});
poll();
