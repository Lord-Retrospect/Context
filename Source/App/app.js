import {createAcquisitionQueue,summarizeEstimates,renderPageDatasets} from './page-datasets.mjs';
import {normaliseColour,dominantColour,timelineBlocks,FALLBACK_POLITY_COLOUR} from './historic.mjs';
import * as maplibregl from './vendor/maplibre-gl.mjs';
maplibregl.setWorkerUrl(new URL('./vendor/maplibre-gl-worker.mjs', import.meta.url).toString());
'use strict';

// Satellite propagation is isolated from application startup. A failure to reach
// the optional satellite module must not prevent the base map or other pages loading.
let satellitejs = null;
const satellitejsReady = import('./vendor/satellite-js.js')
  .then(module => { satellitejs = module; window.__contextSatelliteModuleLoaded = true; return module; })
  .catch(error => {
    window.__contextSatelliteModuleError = String(error?.message || error);
    console.warn('Satellite propagation module unavailable; map startup will continue.', error);
    return null;
  });

const $ = (id) => document.getElementById(id);
const nf = new Intl.NumberFormat('en-US');
const LOCAL = window.localStorage;
function postClientDiagnostic(level,message){const safe=String(message??'').replace(/(authorization|access[_-]?token|refresh[_-]?token|api[_-]?key|password|secret)(\s*[:=]\s*)[^\s,;]+/gi,'$1$2[REDACTED]').slice(0,1800);fetch('/api/diagnostics/client',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({level,message:safe}),keepalive:true}).catch(()=>{});}
window.addEventListener('error',event=>postClientDiagnostic('ERROR',`${event.message||'Browser error'}${event.filename?' · '+event.filename.split('?')[0]:''}${event.lineno?':'+event.lineno:''}`));
window.addEventListener('unhandledrejection',event=>postClientDiagnostic('ERROR','Unhandled promise rejection: '+String(event.reason?.message||event.reason||'unknown rejection')));
// Persistent browser cache for geographic data. Cache is separate from the app bundle and survives upgrades.
const CACHE_DB='context-local-cache-v1', CACHE_STORE='datasets', CACHE_TTL=Number.MAX_SAFE_INTEGER;
function cacheIndexMetadata(key,value){
 const payload=value?.payload||value||{},raw=Array.isArray(payload.items)?payload.items:Array.isArray(payload.features)?payload.features:Array.isArray(payload.geojson?.features)?payload.geojson.features:[];
 const records=raw.map(item=>item?.properties?{...item.properties,geometry:item.geometry}:item||{}),types=[...new Set(records.map(item=>String(item.kind||item.event_type||item.category||item.type||item.power||item.amenity||item.man_made||item.natural||item.landuse||'unclassified')))].slice(0,48);
 const coordinates=[];const collectCoordinates=node=>{if(!Array.isArray(node))return;if(node.length>=2&&typeof node[0]==='number'&&typeof node[1]==='number'){coordinates.push({lat:Number(node[1]),lon:Number(node[0])});return;}for(const child of node)collectCoordinates(child);};for(const item of records){const lat=Number(item.lat??item.latitude),lon=Number(item.lon??item.lng??item.longitude);if(Number.isFinite(lat)&&Number.isFinite(lon))coordinates.push({lat,lon});else collectCoordinates(item.geometry?.coordinates);}const validCoordinates=coordinates.filter(point=>Number.isFinite(point.lat)&&Number.isFinite(point.lon));
 const match=String(key).match(/^(?:infra|infrastructure):([^:]+)/),layer=match?.[1]||payload.layer||payload.kind||(String(key).startsWith('aircraft:')?'aircraft':String(key).startsWith('satellite:')?'orbital':'feed');
 const geoIndex=validCoordinates.length?validCoordinates.reduce((bounds,p)=>({minLat:Math.min(bounds.minLat,p.lat),maxLat:Math.max(bounds.maxLat,p.lat),minLon:Math.min(bounds.minLon,p.lon),maxLon:Math.max(bounds.maxLon,p.lon)}),{minLat:Infinity,maxLat:-Infinity,minLon:Infinity,maxLon:-Infinity}):null;
 return{layer:String(layer),type:types.join('|')||String(payload.type||'unclassified'),types,recordCount:records.length,geoIndex};
}
function openCacheDB(){return new Promise((resolve,reject)=>{const req=indexedDB.open(CACHE_DB,2);req.onupgradeneeded=()=>{const db=req.result,tx=req.transaction,store=db.objectStoreNames.contains(CACHE_STORE)?tx.objectStore(CACHE_STORE):db.createObjectStore(CACHE_STORE,{keyPath:'key'});for(const [name,keyPath] of [['byLayer','layer'],['byType','type'],['byTypeValues','types'],['bySavedAt','savedAt'],['byMinLat','geoIndex.minLat'],['byMaxLat','geoIndex.maxLat'],['byMinLon','geoIndex.minLon'],['byMaxLon','geoIndex.maxLon']])if(!store.indexNames.contains(name))store.createIndex(name,keyPath,{unique:false,multiEntry:name==='byTypeValues'});const cursor=store.openCursor();cursor.onsuccess=()=>{const item=cursor.result;if(!item)return;const row=item.value;if(!row.layer||!row.geoIndex)item.update({...row,...cacheIndexMetadata(row.key,row.value)});item.continue();};};req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);});}
async function cacheGet(key){try{const db=await openCacheDB();return await new Promise((resolve,reject)=>{const r=db.transaction(CACHE_STORE).objectStore(CACHE_STORE).get(key);r.onsuccess=()=>resolve(r.result||null);r.onerror=()=>reject(r.error);});}catch(e){console.warn('Cache read failed',e);return null;}}
let cacheRowsSnapshot=null,cacheRowsSnapshotAt=0;
async function cachePut(key,value){try{const db=await openCacheDB();await new Promise((resolve,reject)=>{const tx=db.transaction(CACHE_STORE,'readwrite');tx.objectStore(CACHE_STORE).put({key,value,savedAt:Date.now(),...cacheIndexMetadata(key,value)});tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);});if(String(key).startsWith('infra:'))cacheRowsSnapshot=null;}catch(e){console.warn('Cache write failed',e);}}
async function cacheCount(){try{const db=await openCacheDB();return await new Promise((resolve,reject)=>{const r=db.transaction(CACHE_STORE).objectStore(CACHE_STORE).count();r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}catch{return 0;}}
async function cacheAll(){try{const db=await openCacheDB();return await new Promise((resolve,reject)=>{const r=db.transaction(CACHE_STORE).objectStore(CACHE_STORE).getAll();r.onsuccess=()=>resolve(r.result||[]);r.onerror=()=>reject(r.error);});}catch(e){console.warn('Cache enumeration failed',e);return [];}}
async function getCacheRowsSnapshot(force=false){if(!force&&cacheRowsSnapshot&&Date.now()-cacheRowsSnapshotAt<5000)return cacheRowsSnapshot;cacheRowsSnapshot=await cacheAll();cacheRowsSnapshotAt=Date.now();return cacheRowsSnapshot;}
function containsBinaryPayload(value,seen=new Set()){
 if(value===null||value===undefined)return false;
 if(typeof Blob!=='undefined'&&value instanceof Blob)return true;
 if(value instanceof ArrayBuffer||ArrayBuffer.isView(value))return true;
 if(typeof value!=='object')return false;
 if(seen.has(value))return false;seen.add(value);
 if(Array.isArray(value))return value.some(item=>containsBinaryPayload(item,seen));
 return Object.values(value).some(item=>containsBinaryPayload(item,seen));
}
async function exportContextProfile(){
 const status=$('profile-transfer-status');if(status)status.textContent='Preparing local profile export…';
 try{
  const localStorageEntries={};
  for(let i=0;i<localStorage.length;i++){const key=localStorage.key(i);if(key&&key.startsWith('context.'))localStorageEntries[key]=localStorage.getItem(key);}
  const allRows=await cacheAll(),rows=[];let skippedBinary=0;
  for(const row of allRows){
   if(!row||typeof row.key!=='string')continue;
   if(containsBinaryPayload(row.value)){skippedBinary++;continue;}
   try{rows.push(JSON.parse(JSON.stringify(row)));}catch{skippedBinary++;}
  }
  const payload={schema:'context-profile-transfer',format_version:1,app_version:'1.3.1',exported_at:new Date().toISOString(),localStorage:localStorageEntries,indexedDb:{database:CACHE_DB,store:CACHE_STORE,rows},skipped_binary_records:skippedBinary};
  const blob=new Blob([JSON.stringify(payload)],{type:'application/json'});
  const url=URL.createObjectURL(blob),anchor=document.createElement('a');
  anchor.href=url;anchor.download='Context-1.3.1-profile-'+new Date().toISOString().replace(/[:.]/g,'-')+'.json';
  document.body.appendChild(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
  if(status)status.textContent='Exported '+Object.keys(localStorageEntries).length+' settings and '+rows.length+' JSON-compatible cache records. '+skippedBinary+' binary cache records were excluded (map tiles may be re-downloaded). Source profile was not changed.';
 }catch(error){if(status)status.textContent='Profile export failed: '+String(error?.message||error);}
}
async function importContextProfile(file){
 const status=$('profile-transfer-status');if(!file)return;
 if(status)status.textContent='Validating profile file…';
 try{
  const payload=JSON.parse(await file.text());
  if(payload.schema!=='context-profile-transfer'||payload.format_version!==1)throw new Error('Unsupported profile transfer format.');
  if(!['1.0','1.1','1.1.1','1.2','1.2.2','1.2.3','1.2.3.1','1.2.3.2','1.2.3.3','1.2.3.4','1.3.1'].includes(String(payload.app_version)))throw new Error('Only supported Context profile exports can be imported.');
  const entries=Object.entries(payload.localStorage||{}).filter(([key,value])=>key.startsWith('context.')&&typeof value==='string');
  const rows=Array.isArray(payload.indexedDb?.rows)?payload.indexedDb.rows:[];
  const acceptedRows=rows.filter(row=>row&&typeof row.key==='string'&&!containsBinaryPayload(row.value));
  if(acceptedRows.length>100000)throw new Error('Profile contains an unexpectedly large number of cache records.');
  const db=await openCacheDB();
  await new Promise((resolve,reject)=>{
   const tx=db.transaction(CACHE_STORE,'readwrite'),store=tx.objectStore(CACHE_STORE);
   for(const row of acceptedRows)store.put(row);
   tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error||new Error('Cache import was aborted.'));
  });
  for(const [key,value] of entries)localStorage.setItem(key,value);
  if(status)status.textContent='Imported '+entries.length+' settings and '+acceptedRows.length+' cache records from Context '+payload.app_version+'. Reloading this profile to apply the imported settings…';
  setTimeout(()=>location.reload(),900);
 }catch(error){if(status)status.textContent='Profile import failed: '+String(error?.message||error)+'. Existing settings and cache have been retained where the import transaction did not complete.';}
}


const MAP_STYLE_CACHE_TTL=60*60*1000;
const MAP_TILE_CACHE_POLICY={
 nasa:{ttl:24*60*60*1000,label:'NASA GIBS satellite imagery',version:'date-keyed GIBS product'},
 gebco:{ttl:30*24*60*60*1000,label:'GEBCO bathymetry/elevation',version:'GEBCO latest WMS; revalidated monthly'},
 terrain:{ttl:30*24*60*60*1000,label:'Mapzen/AWS terrain tiles',version:'Terrarium tile URL; revalidated monthly'},
 openfreemap:{ttl:24*60*60*1000,label:'OpenFreeMap vector tiles, glyphs and sprites',version:'OpenFreeMap public resources; response-header revalidation'},
 openhistoricalmap:{ttl:24*60*60*1000,label:'OpenHistoricalMap historical boundary vector tiles',version:'OHM boundary tiles; response-header revalidation'}
};
function mapTileProvider(url){if(url.includes('tiles.openfreemap.org'))return'openfreemap';if(url.includes('vtiles.openhistoricalmap.org/maps/ohm_admin/'))return'openhistoricalmap';if(url.includes('gibs.earthdata.nasa.gov'))return'nasa';if(url.includes('wms.gebco.net'))return'gebco';if(url.includes('elevation-tiles-prod.s3.amazonaws.com'))return'terrain';return null;}
function mapResourceTransform(url,resourceType){
 if(url.startsWith('https://tiles.openfreemap.org/fonts/')){
  const glyphPath=url.split('/fonts/')[1],parts=glyphPath?glyphPath.split('/'):[],fontPath=parts[0]||'';
  if(fontPath&&parts[1]&&/^\d+-\d+\.pbf/.test(parts[1])){
   let stack='';try{stack=decodeURIComponent(fontPath);}catch{stack=fontPath;}
   const supported=/bold/i.test(stack)?'Noto Sans Bold':'Noto Sans Regular';
   url=url.replace('/fonts/'+fontPath+'/','/fonts/'+encodeURIComponent(supported)+'/');
  }
 }
 if(url.startsWith('https://vtiles.openhistoricalmap.org/maps/ohm_admin/')&&resourceType==='Tile')return{url:'ctxcache://tile/'+url};
 if(url.startsWith('https://tiles.openfreemap.org/')&&['Style','Source','Tile','Glyphs','SpriteImage','SpriteJSON'].includes(resourceType))return{url:'ctxcache://tile/'+url};
 return{url};
}
const ROAD_SHIELD_LAYER_IDS=new Set(['highway-shield-non-us','highway-shield-us-interstate','road_shield_us']);
function normalizeRoadShieldRefLengthFilter(expression){
 if(!Array.isArray(expression))return expression;
 if(expression[0]==='<='&&((expression[1]==='ref_length'&&(expression[2]===null||Number(expression[2])===6))||(Array.isArray(expression[1])&&expression[1][0]==='get'&&expression[1][1]==='ref_length'&&(expression[2]===null||Number(expression[2])===6)))){
  const numeric=['to-number',['get','ref_length'],0];
  return ['all',['has','ref_length'],['>=',numeric,1],['<=',numeric,6]];
 }
 return expression.map(normalizeRoadShieldRefLengthFilter);
}
function normalizeMapStyleDefinition(definition){
 if(!definition||typeof definition!=='object'||!Array.isArray(definition.layers))throw new Error('Map style definition has no valid layers array.');
 for(const layer of definition.layers){
  const layout=layer?.layout;
  if(layout&&Object.prototype.hasOwnProperty.call(layout,'text-font')){const fonts=layout['text-font'];const fontList=Array.isArray(fonts)?fonts:(typeof fonts==='string'?[fonts]:[]);layout['text-font']=[fontList.some(font=>/bold/i.test(String(font)))?'Noto Sans Bold':'Noto Sans Regular'];}
  if(ROAD_SHIELD_LAYER_IDS.has(layer?.id)&&Array.isArray(layer.filter)){
   const before=JSON.stringify(layer.filter),after=normalizeRoadShieldRefLengthFilter(layer.filter);
   if(JSON.stringify(after)!==before){layer.filter=after;layer.metadata={...(layer.metadata||{}),'context:ref-length-null-guarded':true};}
  }
 }
 return definition;
}
async function loadCachedMapStyle(style){
 const url=MAP_STYLES[style]||MAP_STYLES.dark,key='mapstyle:'+style+':'+url+':v5',legacyKey='mapstyle:'+style+':'+url+':v4',cached=await cacheGet(key),legacy=cached?null:await cacheGet(legacyKey),styleRecord=cached||legacy,now=Date.now();
 if(styleRecord?.value?.style){
  try{
   const definition=normalizeMapStyleDefinition(styleRecord.value.style);
   if(!cached||legacy||JSON.stringify(definition)!==JSON.stringify(styleRecord.value.style)||styleRecord.value.version!=='openfreemap-style-v3')await cachePut(key,{...styleRecord.value,style:definition,version:'openfreemap-style-v3',storedAt:now});
   if(styleRecord.value.expiresAt>now)return definition;
  }catch(error){console.warn('Discarding malformed cached map style and refetching',style,error);}
 }
 const protocolCached=await cacheGet('maptile:'+url);
 if(protocolCached?.value?.bytes&&protocolCached.value.version===MAP_TILE_CACHE_POLICY.openfreemap.version&&protocolCached.value.expiresAt>now&&String(protocolCached.value.mime||'').toLowerCase().includes('application/json')){
  try{const definition=normalizeMapStyleDefinition(JSON.parse(new TextDecoder().decode(protocolCached.value.bytes)));await cachePut(key,{style:definition,sourceUrl:url,version:'openfreemap-style-v3',storedAt:now,expiresAt:protocolCached.value.expiresAt,cacheControl:protocolCached.value.cacheControl||''});return definition;}catch(error){console.warn('Cached map style JSON could not be decoded',style,error);}
 }
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),12000);
 try{
  const response=await fetchMapResource(url,{mode:'cors',credentials:'omit',signal:controller.signal},12000);
  if(!response.ok)throw new Error('Map style request failed: HTTP '+response.status);
  const definition=normalizeMapStyleDefinition(await response.json()),cacheControl=response.headers.get('cache-control')||'',expiresHeader=Date.parse(response.headers.get('expires')||'');
  let expiresAt=now+MAP_STYLE_CACHE_TTL;const maxAge=cacheControl.match(/max-age=(\d+)/i);
  if(maxAge)expiresAt=Math.min(expiresAt,now+Number(maxAge[1])*1000);
  if(Number.isFinite(expiresHeader))expiresAt=Math.min(expiresAt,expiresHeader);
  const lower=cacheControl.toLowerCase();
  if(!lower.includes('no-store')&&!lower.includes('no-cache')&&expiresAt>now)await cachePut(key,{style:definition,sourceUrl:url,version:'openfreemap-style-v3',storedAt:now,expiresAt,cacheControl});
  return definition;
 }catch(error){
  if(styleRecord?.value?.style&&styleRecord.value.expiresAt>0){try{return normalizeMapStyleDefinition(styleRecord.value.style);}catch{}}
  throw error;
 }finally{clearTimeout(timer);}
}
async function fetchMapResource(url,options={},timeoutMs=12000){const controller=new AbortController(),external=options.signal,onAbort=()=>controller.abort();if(external){if(external.aborted)controller.abort();else external.addEventListener('abort',onAbort,{once:true});}const timer=setTimeout(()=>controller.abort(),timeoutMs);try{return await fetch(url,{...options,signal:controller.signal});}finally{clearTimeout(timer);external?.removeEventListener('abort',onAbort);}}
async function fetchMapResourceWithRetry(url,options={},timeoutMs=12000,maxAttempts=2){
 let lastError=null;
 for(let attempt=1;attempt<=maxAttempts;attempt++){
  if(options.signal?.aborted)throw new DOMException('Map resource request aborted.','AbortError');
  try{const response=await fetchMapResource(url,options,timeoutMs);if(response.ok||![408,429,500,502,503,504].includes(response.status))return response;lastError=new Error('Map resource request returned HTTP '+response.status+'.');if(attempt===maxAttempts)return response;const retryHeader=Number(response.headers.get('retry-after'));const waitMs=Number.isFinite(retryHeader)&&retryHeader>0?Math.min(2000,retryHeader*1000):250*attempt;await new Promise(resolve=>setTimeout(resolve,waitMs));}
  catch(error){lastError=error;if(options.signal?.aborted||attempt===maxAttempts)throw error;await new Promise(resolve=>setTimeout(resolve,250*attempt));}
 }
 throw lastError||new Error('Map resource request failed after bounded retries.');
}
function decodeMapProtocolData(bytes,mime,requestType){const type=String(requestType||'').toLowerCase();if(type==='json'||(!type&&String(mime||'').toLowerCase().includes('application/json')))return JSON.parse(new TextDecoder().decode(bytes));if(type==='string')return new TextDecoder().decode(bytes);return bytes;}
function installPersistentMapTileCache(){
 if(!maplibregl?.addProtocol||window.__contextTileProtocolInstalled)return;
 maplibregl.addProtocol('ctxcache',async(params,abortController)=>{
  const remote=params.url.replace(/^ctxcache:\/\/tile\//,'');
  const provider=mapTileProvider(remote);
  if(!provider)throw new Error('Unregistered map tile provider.');
  const policy=MAP_TILE_CACHE_POLICY[provider],key=`maptile:${remote}`,cached=await cacheGet(key),now=Date.now();
  if(cached?.value?.bytes&&cached.value.version===policy.version&&cached.value.expiresAt>now){
   let cachedBytes=cached.value.bytes;
   if(provider==='openfreemap'&&remote.includes('/styles/')&&String(cached.value.mime||'').toLowerCase().includes('application/json')){
    const definition=normalizeMapStyleDefinition(JSON.parse(new TextDecoder().decode(cachedBytes)));
    cachedBytes=new TextEncoder().encode(JSON.stringify(definition));
    if(new TextDecoder().decode(cachedBytes)!==new TextDecoder().decode(cached.value.bytes))await cachePut(key,{...cached.value,bytes:cachedBytes,byteLength:cachedBytes.byteLength,normalizationVersion:2});
   }
   return{data:decodeMapProtocolData(cachedBytes,cached.value.mime,params.type)};
  }
  try{
   let response=await fetchMapResourceWithRetry(remote,{signal:abortController?.signal,mode:'cors',credentials:'omit'},15000,2);
   if(!response.ok&&provider==='nasa'&&response.status===404){
    const match=remote.match(/GoogleMapsCompatible_Level(?:8|9)\/(\d+)\/(\d+)\/(\d+)\.(?:jpg|jpeg|png)$/i);
    if(match){const z=Number(match[1]),y=Number(match[2]),x=Number(match[3]),fallbackZ=Math.min(8,z),factor=2**Math.max(0,z-fallbackZ),fallbackY=Math.floor(y/factor),fallbackX=Math.floor(x/factor),fallbackUrl=`https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/${fallbackZ}/${fallbackY}/${fallbackX}.jpeg`;
     response=await fetchMapResourceWithRetry(fallbackUrl,{signal:abortController?.signal,mode:'cors',credentials:'omit'},15000,2);
     if(response.ok){const fallbackMime=response.headers.get('content-type')||'',fallbackBytes=await response.arrayBuffer();if(fallbackMime.toLowerCase().startsWith('image/')&&fallbackBytes.byteLength&&fallbackBytes.byteLength<=8*1024*1024){window.__contextGibsTileFallbacks=window.__contextGibsTileFallbacks||[];window.__contextGibsTileFallbacks.push({requested:remote,fallback:fallbackUrl,status:404,at:new Date().toISOString()});if(window.__contextGibsTileFallbacks.length>100)window.__contextGibsTileFallbacks.shift();const fallbackExpiry=now+MAP_TILE_CACHE_POLICY.nasa.ttl;await cachePut(key,{bytes:fallbackBytes,mime:fallbackMime,provider,providerLabel:policy.label,version:policy.version,storedAt:now,expiresAt:fallbackExpiry,byteLength:fallbackBytes.byteLength,sourceUrl:fallbackUrl,fallbackFor:remote});return{data:decodeMapProtocolData(fallbackBytes,fallbackMime,params.type)};}}
    }
   }
   if(!response.ok)throw new Error(`Tile request failed: HTTP ${response.status}`);
   const vectorTile=/\/\d+\/\d+\/\d+(?:\.pbf|\.mvt)?(?:\?|$)/.test(remote)&&(provider==='openhistoricalmap'||provider==='openfreemap');
   if(vectorTile&&response.status===204)return{data:new ArrayBuffer(0)};
   const mime=response.headers.get('content-type')||'';
   const lowerMime=mime.toLowerCase(),isImage=lowerMime.startsWith('image/jpeg')||lowerMime.startsWith('image/png')||lowerMime.startsWith('image/webp')||lowerMime.startsWith('image/avif'),isVector=(provider==='openfreemap'||provider==='openhistoricalmap')&&(lowerMime.includes('x-protobuf')||lowerMime.includes('vnd.mapbox-vector-tile')||lowerMime.includes('application/octet-stream')||lowerMime.includes('application/json'));if(!isImage&&!isVector)throw new Error(`Unexpected map resource content type: ${mime||'unknown'}`);
   let bytes=await response.arrayBuffer();
   if(provider==='openfreemap'&&remote.includes('/styles/')&&lowerMime.includes('application/json')){try{const definition=normalizeMapStyleDefinition(JSON.parse(new TextDecoder().decode(bytes)));bytes=new TextEncoder().encode(JSON.stringify(definition));}catch(error){throw new Error('OpenFreeMap style JSON could not be normalised: '+(error?.message||String(error)));}}
   if((!bytes.byteLength&&!vectorTile)||bytes.byteLength>8*1024*1024)throw new Error('Tile response was empty or exceeded the 8 MB cache limit.');
   const cacheControl=response.headers.get('cache-control')||'';
   const expiresHeader=Date.parse(response.headers.get('expires')||'');
   let ttl=policy.ttl;if(provider==='openfreemap'&&remote.includes('/planet')&&!remote.includes('.pbf'))ttl=60*60*1000;let expiresAt=now+ttl;
   const maxAge=cacheControl.match(/(?:^|,)\s*max-age=(\d+)/i);
   if(maxAge)expiresAt=Math.min(expiresAt,now+Number(maxAge[1])*1000);
   if(Number.isFinite(expiresHeader))expiresAt=Math.min(expiresAt,expiresHeader);
   if(!/\bno-store\b|\bno-cache\b/i.test(cacheControl)&&expiresAt>now){
    const value={bytes,mime,provider,providerLabel:policy.label,version:policy.version,storedAt:now,expiresAt,byteLength:bytes.byteLength,sourceUrl:remote,cacheControl};
    await cachePut(key,value);
   }
   return{data:decodeMapProtocolData(bytes,mime,params.type)};
  }catch(error){throw error;}
 });
 window.__contextTileProtocolInstalled=true;
}

const safeParse = (key, fallback) => { try { const v = JSON.parse(LOCAL.getItem(key)); return v ?? fallback; } catch { return fallback; } };
let cacheSyncFailureDetails=safeParse('context.cacheSyncFailureDetails',{});
let cacheSyncRetryState=safeParse('context.cacheSyncRetryState',{});
function recordInfrastructureFailure(key,tileKey,error){
 const id=key+':'+tileKey,attempt=(Number(cacheSyncRetryState[id]?.attempts)||0)+1,details=error?.details||{};
 const providerErrors=Array.isArray(details.provider_errors)?details.provider_errors:[];
 const latestProvider=providerErrors[providerErrors.length-1]||{};
 const message=String(error?.message||error||'Unknown provider error');
 const providerDelay=Math.max(0,Number(error?.retryAfterSeconds||details.retry_after_seconds||latestProvider.retry_after_seconds||0));
 const backoff=Math.min(900,30*Math.pow(2,Math.min(attempt-1,5)));
 const delay=Math.max(providerDelay,backoff*(0.85+Math.random()*0.3)),nextRetryAt=Date.now()+delay*1000;
 cacheSyncFailureDetails[id]={
  message,provider:details.provider||latestProvider.provider||null,
  httpStatus:details.http_status??latestProvider.status??null,
  contentType:details.content_type||latestProvider.content_type||null,
  receivedBytes:Number(details.source_bytes_received??latestProvider.source_bytes_received??0),
  declaredBytes:Number(details.source_bytes_declared??latestProvider.source_bytes_declared??0),
  responseMs:Number(details.response_ms??latestProvider.elapsed_ms??0),
  retryAfterSeconds:providerDelay,retryCount:Number(details.retry_count??latestProvider.retry_count??0),
  excerpt:String(latestProvider.excerpt||details.error||'').slice(0,320),
  providerErrors:providerErrors.slice(0,4).map(x=>({
   provider:x.provider||null,status:x.status??null,contentType:x.content_type||null,
   receivedBytes:Number(x.source_bytes_received)||0,declaredBytes:Number(x.source_bytes_declared)||0,
   elapsedMs:Number(x.elapsed_ms)||0,retryAfterSeconds:Number(x.retry_after_seconds)||0,
   error:String(x.error||'').slice(0,240),excerpt:String(x.excerpt||'').slice(0,240)
  }))
 };
 cacheSyncRetryState[id]={attempts:attempt,nextRetryAt,retryAfterSeconds:providerDelay,lastError:message};
 LOCAL.setItem('context.cacheSyncFailureDetails',JSON.stringify(cacheSyncFailureDetails));
 LOCAL.setItem('context.cacheSyncRetryState',JSON.stringify(cacheSyncRetryState));
}
function clearInfrastructureFailure(key,tileKey){
 const id=key+':'+tileKey;let changed=false;
 if(Object.prototype.hasOwnProperty.call(cacheSyncFailureDetails,id)){delete cacheSyncFailureDetails[id];changed=true;LOCAL.setItem('context.cacheSyncFailureDetails',JSON.stringify(cacheSyncFailureDetails));}
 if(Object.prototype.hasOwnProperty.call(cacheSyncRetryState,id)){delete cacheSyncRetryState[id];LOCAL.setItem('context.cacheSyncRetryState',JSON.stringify(cacheSyncRetryState));}
 return changed;
}
const TERRESTRIAL_LAYERS=[
 {key:'snow',label:'Snow',icon:'event-snow'},
 {key:'floods',label:'Floods',icon:'flood'},
 {key:'drought',label:'Drought',icon:'event-drought'},
 {key:'manmade',label:'Manmade events',icon:'event-manmade'},
 {key:'tsunamis',label:'Tsunamis',icon:'event-tsunami'},
 {key:'volcanoes',label:'Volcanoes',icon:'volcano'},
 {key:'wildfires',label:'Wildfires',icon:'wildfire'},
 {key:'landslides',label:'Landslides',icon:'event-landslide'},
 {key:'earthquakes',label:'Earthquakes',icon:'earthquake'},
 {key:'water-color',label:'Water Colour anomalies',icon:'event-water-colour'},
 {key:'dust-haze',label:'Dust and Haze',icon:'event-dust-haze'},
 {key:'severe-storms',label:'Severe Storms',icon:'weather'},
 {key:'sea-lake-ice',label:'Sea and Lake Ice',icon:'event-sea-lake-ice'},
 {key:'temperature-extremes',label:'Temperature Extremes',icon:'event-temperature-hot'}
];
const TERRESTRIAL_LABELS=Object.fromEntries(TERRESTRIAL_LAYERS.map(x=>[x.key,x.label]));
const TERRESTRIAL_KEYS=TERRESTRIAL_LAYERS.map(x=>x.key);
const SATELLITE_TYPE_ROWS=[['navigation','Navigation'],['communications','Communications'],['military','Military / Defence'],['other','Other / Unclassified'],['science','Science / Technology'],['weather','Weather / Earth Observation']];
const MILITARY_AIRCRAFT_ROWS=[['cargo','Cargo / Transport'],['bomber','Bomber'],['fighter','Fighter'],['drone','Drone'],['other','Other / Special Mission']];
const defaultLayerColors = {
  earthquake:'#e3a445','natural-event':'#5bc58c','conflict-event':'#e56a57','weather-alert':'#72b5df',snow:'#83cfe8',drought:'#e3a445',manmade:'#d4b36b',tsunamis:'#3d9fe2',landslides:'#b88a58','water-color':'#ed4b55','dust-haze':'#c5c6b9','sea-lake-ice':'#7ccfe8','temperature-extremes':'#e46a4d',
  aircraftCommercial:'#38c977',aircraftPrivate:'#a78bfa',aircraftMilitary:'#ef625d',aircraftUnknown:'#e6d8a1',
  satellite:'#bfc8d5','space-station':'#e2bd57',spacecraft:'#67c9d0','satellite-communications':'#4da3e8','satellite-weather':'#58bd83','satellite-navigation':'#a78bfa','satellite-science':'#e5b45b','satellite-military':'#d96a6a','satellite-other':'#bfc8d5',airports:'#65b9df',seaports:'#56c6c5',
  'power-plants':'#8dcf6b',substations:'#b8d68b',renewables:'#a9d65e',pipelines:'#e18b48','oil-facilities':'#d58b44','fuel-stations':'#c5a36a',
  'data-centres':'#68b7c7','ports-airports':'#65b9df','ports-seaports':'#56c6c5','ports-border-crossings':'#d4b36b','ports-spaceports':'#009B68','energy-solar':'#a9d65e','energy-wind':'#8dcf6b','energy-hydro':'#3d9fe2','energy-bioenergy':'#5bc58c','energy-geothermal':'#e3a445','energy-oil':'#d58b44','energy-gas':'#e18b48','energy-coal':'#697063','energy-nuclear':'#b8d68b','energy-pipelines':'#e18b48','energy-refineries':'#d58b44','energy-substations':'#b8d68b','energy-lng-terminals':'#56c6c5','energy-storage-facilities':'#a7aa9e'
};
// Context 0.8.8 infrastructure layers use bounded public Overpass acquisition and local imports.
// Provider limits and geographic coverage remain variable; no paid API is required.
const INFRA_GROUPS=[
 {title:'Energy Infrastructure',groups:[
  {title:'Renewable',keys:['energy-solar','energy-wind','energy-hydro','energy-bioenergy','energy-geothermal']},
  {title:'Non-renewable',keys:['energy-oil','energy-gas','energy-coal','energy-nuclear']},
  {title:'Energy Transfer/Support',keys:['energy-pipelines','energy-refineries','energy-substations','energy-lng-terminals','energy-storage-facilities']}
 ]},
 {title:'Ports',groups:[
  {title:'Air',keys:['ports-airports']},{title:'Sea',keys:['ports-seaports']},
  {title:'Land',keys:['ports-border-crossings']},{title:'Space',keys:['ports-spaceports']}
 ]}
];
const INFRA_KEYS=new Set([...INFRA_GROUPS.flatMap(group=>group.groups?group.groups.flatMap(x=>x.keys):group.keys),'comms-data-centres']);
const state = {
  feeds:{earthquake:[],'natural-event':[],'conflict-event':[],'weather-alert':[],aircraft:[],satellite:[]},
  layerEnabled:{'conflict-event':true,satellite:true,...safeParse('context.layerEnabled',{}),aircraft:false},
  layerColors:{...defaultLayerColors,...safeParse('context.layerColors',{})},
  layerOpacity:safeParse('context.layerOpacity',{}), infrastructure:{}, infrastructureImports:[], infraBounds:{}, infraTileCache:{}, mapItemsByKey:new Map(), mapRenderSeq:0,
  sourceList:[],countries:[],countryMetrics:{},worldMetrics:{},
  map:{lat:5,lon:18,zoom:2,mode:'pan',instance:null,markers:[],loaded:false,markerRenderRetryScheduled:false,style:'liberty',styleRequestSeq:0,styleDefinitionReady:false,pre3dPitch:null,viewMode:'default',threeDBuildingsStatus:'not loaded',language:'local',satellite:safeParse('context.satelliteImagery',false),gibsDate:null,gibsProbeUrl:null,satelliteOverlayError:null,terrain:safeParse('context.terrain',true),bathymetry:safeParse('context.bathymetry',false),globe:false,drawStart:null,previewCircle:null},
  circles:safeParse('context.circles',[]),lastMapPoint:{lat:5,lon:18},
  activeEventTab:'conflict-event',eventTabs:safeParse('context.eventTabs',[{key:'conflict-event',visible:true},{key:'earthquake',visible:true},{key:'weather-alert',visible:true},{key:'natural-event',visible:true},{key:'aircraft',visible:true},{key:'satellite',visible:true}]),
  loaded:{core:false,conflicts:false,satellites:false,satelliteVisual:false,aircraft:false,countries:false,bitcoin:false,crypto:false,fx:false,commodities:false}, pinnedAssets:safeParse('context.pinnedAssets',[]), pinnedAssetData:safeParse('context.pinnedAssetData',{}), onlyPinned:safeParse('context.onlyPinned',false), aircraftFilters:safeParse('context.aircraftFilters',{commercial:false,private:false,military:true,unknown:true}),militaryAircraftFilters:(()=>{const saved=safeParse('context.militaryAircraftFilters',null),legacy=safeParse('context.aircraftFilters',{commercial:true,private:true,military:true,unknown:true});return saved||{cargo:legacy.military!==false,bomber:legacy.military!==false,fighter:legacy.military!==false,drone:legacy.military!==false,other:legacy.military!==false};})(), aircraftRefreshInFlight:false,aircraftRefreshPending:false,aircraftLastReturnedCount:0, aircraftLastQuery:null, aircraftRefreshFailures:0, aircraftNextRefreshAt:0, orbitalTypes:(()=>{const saved=safeParse('context.orbitalTypes',{}),legacySatellite=saved.satellites!==undefined?!!saved.satellites:true;return{stations:saved.stations!==undefined?!!saved.stations:true,spacecraft:saved.spacecraft!==undefined?!!saved.spacecraft:legacySatellite,communications:saved.communications!==undefined?!!saved.communications:legacySatellite,weather:saved.weather!==undefined?!!saved.weather:legacySatellite,navigation:saved.navigation!==undefined?!!saved.navigation:legacySatellite,science:saved.science!==undefined?!!saved.science:legacySatellite,military:saved.military!==undefined?!!saved.military:legacySatellite,other:saved.other!==undefined?!!saved.other:legacySatellite,...saved};})(), stationFinderOpen:false, aircraftFinderMode:'space', trackedAssetKey:LOCAL.getItem('context.trackedAssetKey')||null
};
const savedLayerEnabled=safeParse('context.layerEnabled',{});
const legacyTerrestrialDefault=savedLayerEnabled['natural-event']??savedLayerEnabled['weather-alert']??true;
state.layerEnabled={
 'conflict-event':savedLayerEnabled['conflict-event']??true,
 ...Object.fromEntries(TERRESTRIAL_LAYERS.map(x=>[x.key,savedLayerEnabled[x.key]??(x.key==='earthquakes'?(savedLayerEnabled.earthquake??legacyTerrestrialDefault):legacyTerrestrialDefault)])),
 aircraft:savedLayerEnabled.aircraft??true,
 satellite:savedLayerEnabled.satellite??true,
 ...Object.fromEntries([...INFRA_KEYS].map(key=>[key,savedLayerEnabled[key]??false])),
};
const ICON_RING_COLORS={'energy-solar':'#1f7ab8','energy-wind':'#1f9a9a','energy-hydro':'#2f5fc8','energy-bioenergy':'#189858','energy-geothermal':'#d84818','energy-oil':'#b4b4ac','energy-gas':'#f04838','energy-coal':'#9c9c94','energy-nuclear':'#f0a808','energy-pipelines':'#f04838','energy-refineries':'#7050d8','energy-substations':'#b85818','energy-lng-terminals':'#0878a8','energy-storage-facilities':'#3458b8','comms-data-centres':'#1f9a9a','ports-airports':'#189868','ports-seaports':'#3858c8','ports-border-crossings':'#0878a8','ports-spaceports':'#009B68'};
Object.assign(defaultLayerColors,ICON_RING_COLORS);
if(LOCAL.getItem('context.iconRingColours')!=='1232'){Object.assign(state.layerColors,ICON_RING_COLORS);LOCAL.setItem('context.layerColors',JSON.stringify(state.layerColors));LOCAL.setItem('context.iconRingColours','1232');}
if(LOCAL.getItem('context.layerColorsLockedVersion')!=='080'){state.layerColors={...defaultLayerColors};LOCAL.setItem('context.layerColors',JSON.stringify(state.layerColors));LOCAL.setItem('context.layerColorsLockedVersion','080');}
// 0.7.0 stores map view mode and a single overlay independently from basemap style.
(function migrateMapControls(){
 const legacyStyle=LOCAL.getItem('context.mapStyle')||'liberty';
 if(legacyStyle==='3d'){state.map.style='liberty';state.map.viewMode='buildings';}
 else if(legacyStyle==='topographic'){state.map.style='bright';state.map.viewMode='default';if(!state.map.satellite&&!state.map.bathymetry)state.map.terrain=true;}
 else state.map.style=['dark','liberty','bright','positron','fiord','satellite'].includes(legacyStyle)?legacyStyle:'dark';
 const savedView=LOCAL.getItem('context.mapViewMode');
 if(savedView==='default'||savedView==='globe')state.map.viewMode=savedView;else state.map.viewMode='default';
 const savedOverlay=LOCAL.getItem('context.mapOverlay');
 if(savedOverlay==='satellite')state.map.style='satellite';
 let overlay=['none','terrain','bathymetry'].includes(savedOverlay)?savedOverlay:(LOCAL.getItem('context.mapOverlay')===null?'terrain':state.map.terrain?'terrain':state.map.bathymetry?'bathymetry':'none');
 state.map.satellite=state.map.style==='satellite';state.map.terrain=overlay==='terrain';state.map.bathymetry=overlay==='bathymetry';
 state.map.globe=state.map.viewMode==='globe';
 LOCAL.setItem('context.mapStyle',state.map.style);LOCAL.setItem('context.mapViewMode',state.map.viewMode);LOCAL.setItem('context.mapOverlay',overlay);
 LOCAL.setItem('context.satelliteImagery',JSON.stringify(state.map.satellite));LOCAL.setItem('context.terrain',JSON.stringify(state.map.terrain));LOCAL.setItem('context.bathymetry',JSON.stringify(state.map.bathymetry));
})();
function mapStyleReady(m=state.map.instance){try{const style=m?.getStyle?.();return !!m&&!!state.map.styleDefinitionReady&&Array.isArray(style?.layers)&&style.layers.length>0;}catch{return false;}}
function fmt(value){return Number(value||0).toLocaleString('en-US');}
function number(value,digits=1){return Number(value).toLocaleString('en-US',{maximumFractionDigits:digits});}
function notify(message){const el=$('toast');el.textContent=message;el.classList.add('show');clearTimeout(notify.timer);notify.timer=setTimeout(()=>el.classList.remove('show'),4200);}
async function getJSON(url,options={}){
 const response=await fetch(url,{cache:'no-store',...options}),raw=await response.text();
 let payload;try{payload=JSON.parse(raw);}catch{const error=new Error('Server returned an unreadable response ('+response.status+'): '+raw.slice(0,240));error.status=response.status;error.responseExcerpt=raw.slice(0,240);throw error;}
 if(payload&&typeof payload==='object')payload._contextTransportBytes=Number(response.headers.get('content-length'))||new TextEncoder().encode(raw).length;
 if(!response.ok||payload.status==='error'||(payload.status==='unavailable'&&payload.error)){
  const error=new Error(payload.error||('Request failed ('+response.status+').'));
  error.status=response.status;error.details=payload;error.retryAfterSeconds=payload.retry_after_seconds;throw error;
 }
 return payload;
}
async function postJSON(url,body){return getJSON(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});}
function safeDate(value){if(!value)return'Date unavailable';const d=new Date(value);return Number.isNaN(d.getTime())?String(value):d.toLocaleString('en-GB',{dateStyle:'medium',timeStyle:'short',hour12:false});}
function compact(value,prefix=''){if(value===null||value===undefined||Number.isNaN(Number(value)))return'—';const v=Number(value);if(Math.abs(v)>=1e12)return prefix+(v/1e12).toFixed(2)+'T';if(Math.abs(v)>=1e9)return prefix+(v/1e9).toFixed(2)+'B';if(Math.abs(v)>=1e6)return prefix+(v/1e6).toFixed(2)+'M';if(Math.abs(v)>=1e3)return prefix+nf.format(Math.round(v));return prefix+number(v,2);}
function clamp(v,lo,hi){return Math.min(hi,Math.max(lo,v));}
function normalizeLon(lon){return((lon+540)%360)-180;}
function escapeHTML(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function safeHttpUrl(v){try{const u=new URL(String(v));return['http:','https:'].includes(u.protocol)?u.href:null;}catch{return null;}}
function escapeAttr(v){return escapeHTML(v);}

// ---------- MapLibre map, layer registry and map tools ----------
const MAP_STYLES={dark:'https://tiles.openfreemap.org/styles/dark',liberty:'https://tiles.openfreemap.org/styles/liberty',bright:'https://tiles.openfreemap.org/styles/bright',positron:'https://tiles.openfreemap.org/styles/positron',fiord:'https://tiles.openfreemap.org/styles/fiord',satellite:'https://tiles.openfreemap.org/styles/dark'};
const NAVAL_GROUPS=[
 {key:'aircraft-carriers',label:'Aircraft Carriers',items:[{key:'aircraft-carrier',label:'Aircraft Carriers',icon:'aircraft-carrier'}]},
 {key:'surface-combatants',label:'Surface Combatants',items:[{key:'cruiser',label:'Cruisers',icon:'cruiser'},{key:'destroyer',label:'Destroyers',icon:'destroyer'},{key:'frigate',label:'Frigates',icon:'frigate'},{key:'corvette',label:'Corvettes',icon:'corvette'}]},
 {key:'amphibious-warfare',label:'Amphibious Warfare',items:[{key:'amphibious-assault-ship',label:'Amphibious Assault Ships',icon:'amphibious-assault-ship'},{key:'landing-helicopter-dock',label:'Landing Helicopter Docks',icon:'landing-helicopter-dock'},{key:'landing-platform-dock',label:'Landing Platform Docks',icon:'landing-platform-dock'},{key:'landing-ship',label:'Landing Ships',icon:'landing-ship'}]},
 {key:'patrol-coastal-warfare',label:'Patrol and Coastal Warfare',items:[{key:'offshore-patrol-vessel',label:'Offshore Patrol Vessels',icon:'offshore-patrol-vessel'},{key:'patrol-boat',label:'Patrol Boats',icon:'patrol-boat'},{key:'fast-attack-craft',label:'Fast Attack Craft',icon:'fast-attack-craft'},{key:'missile-boat',label:'Missile Boats',icon:'missile-boat'},{key:'coastal-defence-vessel',label:'Coastal Defence Vessels',icon:'coastal-defence-vessel'}]},
 {key:'mine-warfare',label:'Mine Warfare',items:[{key:'minehunter',label:'Minehunters',icon:'minehunter'},{key:'minesweeper',label:'Minesweepers',icon:'minesweeper'},{key:'minelayer',label:'Minelayers',icon:'minelayer'},{key:'mine-countermeasure-support-vessel',label:'Mine Countermeasure Support Vessels',icon:'mcm-support-vessel'}]},
 {key:'naval-auxiliary-logistics',label:'Naval Auxiliary and Logistics',items:[{key:'fleet-replenishment-ship',label:'Fleet Replenishment Ships',icon:'fleet-replenishment-ship'},{key:'naval-oiler',label:'Naval Oilers / Fuel Tankers',icon:'naval-oiler'},{key:'naval-cargo-supply-ship',label:'Naval Cargo / Supply Ships',icon:'cargo-supply-ship'},{key:'repair-maintenance-vessel',label:'Repair and Maintenance Vessels',icon:'repair-vessel'},{key:'salvage-vessel',label:'Salvage Vessels',icon:'salvage-vessel'},{key:'naval-tug',label:'Naval Tugs',icon:'naval-tug'},{key:'submarine-support-vessel',label:'Submarine Support Vessels',icon:'submarine-support-vessel'}]},
 {key:'special-purpose-naval-vessels',label:'Special-purpose Naval Vessels',items:[{key:'intelligence-vessel',label:'Intelligence Vessels',icon:'intelligence-vessel'},{key:'signals-intelligence-vessel',label:'Signals Intelligence Vessels',icon:'sigint-vessel'},{key:'hydrographic-survey-vessel',label:'Hydrographic Survey Vessels',icon:'hydrographic-survey-vessel'},{key:'oceanographic-research-vessel',label:'Oceanographic Research Vessels',icon:'oceanographic-research-vessel'},{key:'training-vessel',label:'Training Vessels',icon:'training-vessel'},{key:'hospital-ship',label:'Hospital Ships',icon:'hospital-ship'},{key:'icebreaker',label:'Icebreakers',icon:'icebreaker'}]},
 {key:'submarines',label:'Submarines',items:[{key:'submarine-nuclear-attack',label:'Nuclear Attack Submarines',icon:'nuclear-attack-submarine'},{key:'submarine-ballistic-missile',label:'Ballistic Missile Submarines',icon:'ballistic-missile-submarine'},{key:'submarine-guided-missile',label:'Guided Missile Submarines',icon:'guided-missile-submarine'},{key:'submarine-diesel-electric',label:'Diesel-electric Submarines',icon:'diesel-electric-submarine'},{key:'submarine-air-independent-propulsion',label:'Air-independent Propulsion Submarines',icon:'aip-submarine'}]}
];
const NAVAL_LAYER_KEYS=NAVAL_GROUPS.flatMap(group=>group.items.map(item=>item.key));
const NAVAL_LAYER_LABELS=Object.fromEntries(NAVAL_GROUPS.flatMap(group=>group.items.map(item=>['naval-'+item.key,item.label])));
const LAYER_GROUPS=[
 {title:'Conflict Records',items:[['conflict-event','Conflict Records']]},
 {title:'Naval Assets',items:NAVAL_GROUPS.flatMap(group=>group.items.map(item=>['naval-'+item.key,item.label]))},
 {title:'Terrestrial Events',items:TERRESTRIAL_LAYERS.map(x=>[x.key,x.label])},
 {title:'Orbital Objects',items:[['satellite','Orbital Objects']]}
];

const MVP_INFRASTRUCTURE_ENABLED=true;
const GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=false;
const INFRA_LABELS=Object.fromEntries([
 ['ports-airports','Airports and Airfields'],['ports-seaports','Seaports and Harbours'],['ports-border-crossings','Land Border Crossings'],['ports-spaceports','Spaceports'],
 ['energy-wind','Wind'],['energy-solar','Solar'],['energy-hydro','Hydro'],['energy-bioenergy','Bioenergy'],['energy-geothermal','Geothermal'],
 ['energy-oil','Oil'],['energy-gas','Gas'],['energy-coal','Coal'],['energy-nuclear','Nuclear'],
 ['energy-pipelines','Pipelines'],['energy-refineries','Refineries'],['energy-substations','Substations'],['energy-lng-terminals','LNG Terminals'],['energy-storage-facilities','Storage Facilities'],
 ['comms-data-centres','Data Centres']
]);
state.layerEnabled['energy-marine']=false;
const LAYER_LABELS={...INFRA_LABELS,...Object.fromEntries(LAYER_GROUPS.flatMap(g=>g.items)),...NAVAL_LAYER_LABELS};
for(const key of NAVAL_LAYER_KEYS)if(state.layerEnabled['naval-'+key]===undefined)state.layerEnabled['naval-'+key]=false;
const MAP_ATTR='OpenFreeMap © OpenMapTiles · Data from OpenStreetMap · OurAirports (public domain) · NASA GIBS · GEBCO 2026';
function persistMapSettings(){LOCAL.setItem('context.layerEnabled',JSON.stringify(state.layerEnabled));LOCAL.setItem('context.layerColors',JSON.stringify(state.layerColors));LOCAL.setItem('context.layerOpacity',JSON.stringify(state.layerOpacity));LOCAL.setItem('context.circles',JSON.stringify(state.circles));}
function haversine(a,b){const R=6371.0088,rad=Math.PI/180,dLat=(b.lat-a.lat)*rad,dLon=(b.lon-a.lon)*rad,h=Math.sin(dLat/2)**2+Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin(dLon/2)**2;return 2*R*Math.asin(Math.sqrt(h));}
function destination(center,distanceKm,bearing){const R=6371.0088,d=distanceKm/R,br=bearing*Math.PI/180,p1=center.lat*Math.PI/180,l1=center.lon*Math.PI/180,p2=Math.asin(Math.sin(p1)*Math.cos(d)+Math.cos(p1)*Math.sin(d)*Math.cos(br)),l2=l1+Math.atan2(Math.sin(br)*Math.sin(d)*Math.cos(p1),Math.cos(d)-Math.sin(p1)*Math.sin(p2));return{lat:p2*180/Math.PI,lon:normalizeLon(l2*180/Math.PI)};}
function circleCoords(circle,steps=96){const points=Array.from({length:steps},(_,i)=>{const p=destination(circle,circle.radiusKm,i*360/steps);return[p.lon,p.lat];});points.push(points[0]);return points;}
function circleAreaKm2(radiusKm){const R=6371.0088;return 2*Math.PI*R*R*(1-Math.cos(Number(radiusKm)/R));}
function circleCollection(){const list=[...state.circles,...(state.map.previewCircle?[state.map.previewCircle]:[])];return{type:'FeatureCollection',features:list.map((c,i)=>({type:'Feature',properties:{label:`${number(c.radiusKm,1)} km`,index:i},geometry:{type:'Polygon',coordinates:[circleCoords(c)]}}))};}
function addCircleLayers(){const m=state.map.instance;if(!mapStyleReady(m))return;if(!m.getSource('context-circles'))m.addSource('context-circles',{type:'geojson',data:circleCollection()});if(!m.getLayer('context-circle-fill'))m.addLayer({id:'context-circle-fill',type:'fill',source:'context-circles',paint:{'fill-color':'#d9b65c','fill-opacity':0.10}});if(!m.getLayer('context-circle-line'))m.addLayer({id:'context-circle-line',type:'line',source:'context-circles',paint:{'line-color':'#f0d47c','line-width':2,'line-dasharray':[2,2]}});}
function updateCircles(){const m=state.map.instance;if(!mapStyleReady(m))return;addCircleLayers();m.getSource('context-circles')?.setData(circleCollection());}
function svgIcon(kind,color,heading=0){
 const common=`fill="none" stroke="${color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"`;
 let paths='';
 if(kind.startsWith('aircraft')){
   if(kind==='aircraftMilitaryCargo')paths='<path d="M22 3h4l3 14 16 8v5l-16-3v10l6 5v3l-9-2-9 2v-3l6-5V27L7 30v-5l16-8Z"/><path d="M18 18h12M18 34h12"/>';
   else if(kind==='aircraftMilitaryBomber')paths='<path d="M24 3 30 18 46 27 46 31 29 28 26 43 33 47 33 50 24 48 15 50 15 47 22 43 19 28 2 31 2 27 18 18Z"/><path d="m12 27 12-5 12 5"/>';
   else if(kind==='aircraftMilitaryFighter'||kind==='aircraftMilitary')paths='<path d="M24 3 29 18 44 25 44 29 28 27 26 42 32 47 32 50 24 47 16 50 16 47 22 42 20 27 4 29 4 25 19 18Z"/>';
   else if(kind==='aircraftMilitaryDrone')paths='<path d="M24 8v32M5 23h38M24 8l-4 5h8Z"/><path d="m5 23 5-4v8ZM43 23l-5-4v8ZM24 40l-4-5h8Z"/>';
   else if(kind==='aircraftMilitaryOther')paths='<path d="M24 5 28 18 43 25 43 29 28 27 26 42 32 47 32 50 24 48 16 50 16 47 22 42 20 27 5 29 5 25 20 18Z"/><ellipse cx="24" cy="18" rx="12" ry="3"/>';
   else if(kind==='aircraftUnknown')paths='<ellipse cx="24" cy="25" rx="20" ry="8"/><path d="M12 24c2-9 8-13 12-13s10 4 12 13M14 29l3 5m8-5v6m8-6-3 5"/>';
   else if(kind==='aircraftPrivate')paths='<path d="M24 4 27 18 43 25 43 29 27 27 26 41 31 45 31 48 24 46 17 48 17 45 22 41 21 27 5 29 5 25 21 18Z"/><path d="M18 24 12 28M30 24 36 28"/>';
   else paths='<path d="M24 3 29 19 45 25 45 30 29 28 27 43 33 47 33 50 24 48 15 50 15 47 21 43 19 28 3 30 3 25 19 19Z"/>';
   paths=`<g transform="rotate(${Number(heading)||0} 24 24)">${paths}</g>`;
 }else if(kind==='space-station')paths='<path d="M24 17v14M17 24h14M8 19l8 5-8 5M40 19l-8 5 8 5M17 9l7 8 7-8M17 39l7-8 7 8"/><rect x="18" y="18" width="12" height="12" rx="2"/>';
 else if(kind==='satellite')paths='<path d="m20 20 8 8M15 11l7 7-7 7-7-7Z M33 29l7 7-7 7-7-7Z M24 24l-5 5M29 19l-5 5M24 10l-3 3M38 38l-3 3"/><path d="m26 9 4 4-4 4-4-4Z"/>';
 else paths='<circle cx="24" cy="24" r="8"/><path d="M24 2v7M24 39v7M2 24h7M39 24h7"/>';
 return `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 52 52" aria-hidden="true"><g transform="translate(2 2)" ${common}>${paths}</g></svg>`;
}
function eventSvgIcon(kind,color){
 const shapes={
  earthquake:'<path d="M5 26h8l4-12 7 23 5-17 4 6h10"/>',
  'conflict-event':'<path d="m9 8 7-3 27 27-3 7L9 8Z"/><path d="m39 8-7-3L5 32l3 7L39 8Z"/>',
  'weather-alert':'<path d="M12 33h22a8 8 0 0 0 0-16 11 11 0 0 0-21-2 9 9 0 0 0-1 18Z"/><path d="m25 20-5 8h6l-2 8 8-12h-7l2-4"/>',
  wildfire:'<path d="M25 5c2 8-4 9-2 15 2-3 5-5 7-9 7 7 9 13 6 21-2 6-7 9-13 9S12 37 12 29c0-6 4-12 8-16-1 6 1 8 3 10 3-6 4-11 2-18Z"/>',
  flood:'<path d="M7 17c5-6 10 6 15 0s10 6 19 0M7 27c5-6 10 6 15 0s10 6 19 0M7 37c5-6 10 6 15 0s10 6 19 0"/>',
  volcano:'<path d="m6 40 12-24 6 8 6-8 12 24Z"/><path d="M24 7c-4 5 4 5 0 10M31 4c-3 4 3 4 0 8"/>',
  satellite:'<path d="m19 19 10 10M15 10l8 8-8 8-8-8Z M33 30l8 8-8 8-8-8Z M24 24l-6 6M30 18l-6 6"/>',
  'space-station':'<path d="M24 17v14M17 24h14M8 19l8 5-8 5M40 19l-8 5 8 5M17 9l7 8 7-8M17 39l7-8 7 8"/><rect x="18" y="18" width="12" height="12" rx="2"/>',
  'natural-event':'<circle cx="24" cy="24" r="17"/><path d="M24 12v13l8 5"/>',
  'weather-alert':'<path d="M12 33h22a8 8 0 0 0 0-16 11 11 0 0 0-21-2 9 9 0 0 0-1 18Z"/><path d="m25 20-5 8h6l-2 8 8-12h-7l2-4"/>'
 };
 let icon=kind;
 if(kind==='natural-event'){const c=(window.__ctxNaturalCategory||'').toLowerCase();icon=c.includes('fire')?'wildfire':c.includes('flood')?'flood':c.includes('volcan')?'volcano':'natural-event';}
 const path=shapes[icon]||shapes['natural-event'];
 return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" aria-hidden="true"><g fill="none" stroke="${color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">${path}</g></svg>`;
}
function assetKey(item){return `${item.kind}:${String(item.id||item.callsign||item.registration||item.name||'unknown')}`;}
function isPinned(item){return state.pinnedAssets.includes(assetKey(item));}
function togglePinned(item){const key=assetKey(item);if(isPinned(item)){state.pinnedAssets=state.pinnedAssets.filter(x=>x!==key);delete state.pinnedAssetData[key];}else{state.pinnedAssets=[...state.pinnedAssets,key];state.pinnedAssetData[key]={...item,_pinnedSnapshot:true,_stalePin:false};}LOCAL.setItem('context.pinnedAssets',JSON.stringify(state.pinnedAssets));LOCAL.setItem('context.pinnedAssetData',JSON.stringify(state.pinnedAssetData));renderMap();renderLayerControls();notify(isPinned(item)?'Asset pinned.':'Asset unpinned.');}
function classifyAircraft(item){
 const type=String(item.aircraft_type||item.typecode||item.icao_designator||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
 const desc=String(item.description||item.model||item.aircraft_model||'').toLowerCase();
 const matches=codes=>codes.includes(type);
 const knownMilitaryType=matches(['F5','F5E','F5F','F5N','F5T','NF5','KC10','KC135','KC46','K35R','K35E','B1','B1B','B2','B52','TU95','TU160','F15','F16','F18','F22','F35','F4','SU27','SU30','SU35','MIG29','MIG31','RAFALE','TYPHOON','C17','C130','C30J','A400','A124','IL76','C5M','MQ9','MQ1','RQ4','RQ7','TB2','HERO','E3','E7','E8','RC135','P8','P3','U2'])||/\b(?:northrop\s+)?f-?5(?:e|f|n|t)?\b|stratotanker|aerial refuell?ing|air.?to.?air refuell?ing|tanker aircraft/.test(desc);
 if(item.military_flag||knownMilitaryType){
  if(matches(['F5','F5E','F5F','F5N','F5T','NF5'])||/\b(?:northrop\s+)?f-?5(?:e|f|n|t)?\b/.test(desc))return'aircraftMilitaryFighter';
  if(matches(['KC10','KC135','KC46','K35R','K35E'])||/stratotanker|aerial refuell?ing|air.?to.?air refuell?ing|tanker aircraft/.test(desc))return'aircraftMilitaryOther';
  if(matches(['C17','C130','C30J','A400','A124','IL76','C5M'])||/military transport|cargo aircraft|airlift/.test(desc))return'aircraftMilitaryCargo';
  if(matches(['B1','B1B','B2','B52','TU95','TU160'])||/bomber/.test(desc))return'aircraftMilitaryBomber';
  if(matches(['F15','F16','F18','F22','F35','F4','SU27','SU30','SU35','MIG29','MIG31','RAFALE','TYPHOON'])||/fighter|interceptor/.test(desc))return'aircraftMilitaryFighter';
  if(matches(['MQ9','MQ1','RQ4','RQ7','TB2','HERO'])||/unmanned|uav|drone/.test(desc))return'aircraftMilitaryDrone';
  if(matches(['E3','E7','E8','RC135','P8','P3','U2'])||/surveillance|reconnaissance|early warning|maritime patrol|special mission/.test(desc))return'aircraftMilitaryOther';
  return'aircraftUnknown';
 }
 const category=String(item.category_code||'').toUpperCase();
 if(/^A[1-2]$/.test(category)&&!item.operator)return'aircraftPrivate';
 if(item.operator||/^[A-Z]{3,4}\d{1,5}[A-Z]?$/.test(item.callsign||''))return'aircraftCommercial';
 return'aircraftUnknown';
}
function aircraftMetadataConfidence(item){
 const registration=aircraftRegistration(item),type=item.aircraft_type||item.icao_designator||item.description||item.model;
 if(item.metadata_conflict===true)return'Incomplete / conflicting metadata';
 if(item.public_reference_confirmed===true)return'Public-reference-confirmed';
 if(item.metadata_consistent===true&&Array.isArray(item.metadata_sources)&&item.metadata_sources.length>1)return'Multiple consistent public sources';
 if(item.metadata_confidence)return String(item.metadata_confidence);
 if(!registration&&!type)return'Unidentified';
 if(String(item.source||'').toLowerCase().includes('ads-b.lol'))return type?'Source-provided by ADS-B.lol; not independently verified':'Incomplete source metadata';
 if(String(item.source||'').toLowerCase().includes('faa'))return'Official FAA registry source; United States registrations only';
 return'Incomplete / source not independently confirmed';
}
function aircraftRole(item){
 const type=String(item.aircraft_type||item.typecode||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
 const desc=String(item.description||item.model||'').toLowerCase();
 if(['KC10','KC135','KC46','K35R','K35E'].includes(type)||/stratotanker|aerial refuell?ing|air.?to.?air refuell?ing|tanker aircraft/.test(desc))return'Aerial refuelling tanker';
 const category=classifyAircraft(item);
 return ({aircraftMilitaryCargo:'Military transport / cargo',aircraftMilitaryBomber:'Bomber',aircraftMilitaryFighter:'Fighter',aircraftMilitaryDrone:'Uncrewed aircraft',aircraftMilitaryOther:'Special mission / support',aircraftCommercial:'Commercial',aircraftPrivate:'Private',aircraftUnknown:'Unknown'})[category]||'Unknown';
}
function classifyOrbitalObject(item){
 const n=String(item.name||'').toUpperCase().replace(/[_-]+/g,' '),g=String(item.group||'').toLowerCase();
 if(/\b(ISS|ZARYA|TIANGONG|CSS|SPACE STATION)\b/.test(n)||/\b(NAUKA|POISK|ZVEZDA|UNITY|DESTINY|HARMONY|TRANQUILITY|COLUMBUS|KIBO|QUEST|PIRS|RASSVET|TIANHE|WENTIAN|MENGTIAN)\b/.test(n))return'stations';
 if(/\b(CREW DRAGON|CARGO DRAGON|DRAGONFLY|DRAGON CRS|SOYUZ|PROGRESS|CYGNUS|STARLINER|SHENZHOU|TIANZHOU|HTV|KOUNOTORI|ATV|SPX \d+|SZ \d+ MODULE|SZ \d+ ORBITAL)\b/.test(n))return'spacecraft';
 if(/\b(GPS|NAVSTAR|GLONASS|GALILEO|BEIDOU|COMPASS|QZSS|IRNSS|NAVIGATION)\b/.test(n)||g==='navigation'||g==='gnss')return'navigation';
 if(/\b(GOES|NOAA|METOP|FENGYUN|HIMAWARI|METEOR|WEATHER|GPM|JPSS|SUOMI NPP|EARTH OBSERV|LANDSAT|SENTINEL|WORLDVIEW|PLEIADES|RADARSAT|SAR)\b/.test(n)||g==='weather'||['resource','sar','sarsat','argos','planet','spire'].includes(g))return'weather';
 if(/\b(STARLINK|ONEWEB|KUIPER|IRIDIUM|GLOBALSTAR|INMARSAT|INTELSAT|SES |EUTELSAT|COMMUNICATION|COMSAT|QIANFAN)\b/.test(n)||g==='communications'||['geo','starlink','oneweb','kuiper','qianfan','hulianwang','iridium-next','orbcomm','globalstar','intelsat','ses','eutelsat','telesat','other-comm','experimental','tdrss'].includes(g))return'communications';
 if(/\b(DUPLEX|HUBBLE|JWST|WEBB|TESS|KEPLER|CHANDRA|XMM NEWTON|HAYABUSA|OSIRIS REX|SCIENCE|EXPERIMENT|CUBESAT|TECHNOLOGY|DEMO)\b/.test(n)||g==='science'||g==='scientific'||g==='cubesat'||g==='geodetic'||g==='education')return'science';
 if(/\b(NROL|MILITARY|CLASSIFIED)\b/.test(n)||g==='military')return'military';
 return'other';
}
function terrestrialEventLayer(item){
 if(item?.kind==='earthquake')return'earthquakes';
 if(!['natural-event','weather-alert'].includes(item?.kind))return null;
 const categoryCode=String(item.category||item.event_type||item.eventType||'').trim().toUpperCase();
 if(categoryCode==='EQ')return'earthquakes';if(categoryCode==='TS')return'tsunamis';if(categoryCode==='FL')return'floods';if(categoryCode==='DR')return'drought';if(categoryCode==='WF')return'wildfires';if(categoryCode==='VO')return'volcanoes';if(categoryCode==='TC')return'severe-storms';
 const raw=[item.category,item.event_type,item.eventType,item.type,item.title,item.headline,item.description].filter(Boolean).join(' ').toLowerCase().replace(/[_-]+/g,' ');
 const has=pattern=>pattern.test(raw);
 if(has(/\b(earthquakes?|seismic|aftershocks?)\b/))return'earthquakes';
 if(has(/\b(tsunamis?|tidal waves?)\b/))return'tsunamis';
 if(has(/\b(floods?|inundation|storm surge|coastal flooding|flash floods?)\b/))return'floods';
 if(has(/\b(drought|dry spell|water shortage)\b/))return'drought';
 if(has(/\b(wild ?fires?|bushfires?|forest fires?|fire weather|red flag warning)\b/))return'wildfires';
 if(has(/\b(volcano(?:es|s)?|volcanic|ash plume|ashfall|lahar)\b/))return'volcanoes';
 if(has(/\b(landslides?|mudslides?|rockslides?|avalanches?|debris flows?)\b/))return'landslides';
 if(has(/\b(sea and lake ice|sea ice|lake ice|icebergs?|ice floes?)\b/))return'sea-lake-ice';
 if(has(/\b(snow|blizzard|winter storm|winter weather|snow squall|ice storm|freezing rain)\b/))return'snow';
 if(has(/\b(temperature extremes|heat wave|heatwave|heat advisory|heat warning|excessive heat|extreme heat|cold wave|cold weather|cold warning|extreme cold|wind chill|frost|freeze warning|temperature)\b/))return'temperature-extremes';
 if(has(/\b(water color|water colour|red tide|algal bloom|phytoplankton|water discoloration)\b/))return'water-color';
 if(has(/\b(dust and haze|dust storm|sandstorm|haze|dust)\b/))return'dust-haze';
 if(has(/\b(manmade|industrial accident|chemical spill|hazmat|oil spill|radiation|radiological|nuclear incident|industrial explosion|pollution event)\b/))return'manmade';
 if(has(/\b(severe storms?|tropical cyclone|cyclone|hurricane|typhoon|tornado|thunderstorm|hail|lightning|gale|wind warning|strong winds?|high winds?|wind gusts?|windstorm|heavy rain(?:fall)?|extreme rainfall|rainstorm|rain warning|monsoon|tropical disturbance|storm warning|hazardous seas|high surf|marine warning|squall|waterspout|severe weather)\b/))return'severe-storms';
 return null;
}
function temperatureExtremeKind(item){
 const raw=[item?.category,item?.event_type,item?.eventType,item?.type,item?.title,item?.headline,item?.description].filter(Boolean).join(' ').toLowerCase().replace(/[_-]+/g,' ');
 if(/\b(heat|hot|high temperatures?|maximum temperatures?|heatwave|heat wave|excessive heat|extreme heat|heat stress|warm spell|warm temperatures?|high temps?|max(?:imum)? temps?)\b/.test(raw))return'event-temperature-hot';
 if(/\b(cold|low temperatures?|minimum temperatures?|cold wave|extreme cold|wind chill|frost|freeze warning|freezing temperatures?|low temps?|min(?:imum)? temps?)\b/.test(raw))return'event-temperature-cold';
 return null;
}
function terrestrialIconKind(item){
 const key=terrestrialEventLayer(item);
 return ({snow:'event-snow',floods:'flood',drought:'event-drought',manmade:'event-manmade',tsunamis:'event-tsunami',volcanoes:'volcano',wildfires:'wildfire',landslides:'event-landslide',earthquakes:'earthquake','water-color':'event-water-colour','dust-haze':'event-dust-haze','severe-storms':'event-severe-storms','sea-lake-ice':'event-sea-lake-ice','temperature-extremes':temperatureExtremeKind(item)})[key]||null;
}
function markerKind(item){if(item.kind==='aircraft')return classifyAircraft(item);if(item.kind==='satellite'){const c=classifyOrbitalObject(item);return c==='stations'?'space-station':c==='spacecraft'?'spacecraft':c==='communications'?'satellite-communications':c==='weather'?'satellite-weather':c==='navigation'?'satellite-navigation':c==='science'?'satellite-science':c==='military'?'satellite-military':'satellite-unknown';}if(['natural-event','weather-alert','earthquake'].includes(item.kind))return terrestrialIconKind(item);return item.kind;}
function countryFlagEmoji(code){
 const value=String(code||'').trim().toUpperCase();if(!/^[A-Z]{2}$/.test(value))return'';
 return String.fromCodePoint(0x1f1e6+value.charCodeAt(0)-65,0x1f1e6+value.charCodeAt(1)-65);
}
function ensureCountryFlagIcon(code){
 const map=state.map.instance;if(!mapStyleReady(map))return null;
 const value=String(code||'').trim().toUpperCase(),emoji=countryFlagEmoji(value);if(!emoji)return null;
 const id='ctx-country-flag-'+value;if(map.hasImage(id))return id;
 const canvas=document.createElement('canvas');canvas.width=48;canvas.height=40;
 const context=canvas.getContext('2d');if(!context)return null;
 context.font='32px "Segoe UI Emoji","Noto Color Emoji",sans-serif';context.textAlign='center';context.textBaseline='middle';context.fillText(emoji,24,20);
 const pixels=context.getImageData(0,0,48,40);map.addImage(id,{width:48,height:40,data:pixels.data},{pixelRatio:2});return id;
}
function markerColorKey(item){const k=markerKind(item),layer=terrestrialEventLayer(item);if(k==='wildfire'||k==='volcano')return'#f28b35';if(k==='flood')return'#4d9ed8';if(k==='conflict-event')return'#e56a57';if(k.startsWith('aircraftMilitary')&&k!=='aircraftMilitary')return state.layerColors.aircraftMilitary||'#ef625d';return state.layerColors[layer]||state.layerColors[k]||state.layerColors[item.kind]||'#d8c16b';}
const mapIconPromises=new Map();
function ensureFallbackMapIcon(color){
 const m=state.map.instance;if(!mapStyleReady(m))return null;
 const id=`ctx-fallback-${String(color||'#d8c16b').replace('#','')}`;if(m.hasImage(id))return id;
 const raw=String(color||'#d8c16b').replace('#',''),rgb=/^[0-9a-f]{6}$/i.test(raw)?[parseInt(raw.slice(0,2),16),parseInt(raw.slice(2,4),16),parseInt(raw.slice(4,6),16)]:[216,193,107];
 const size=48,data=new Uint8Array(size*size*4),centre=(size-1)/2;
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){const d=Math.hypot(x-centre,y-centre);if(d>23.5)continue;const o=(y*size+x)*4,stroke=d>20.5;data[o]=stroke?12:rgb[0];data[o+1]=stroke?18:rgb[1];data[o+2]=stroke?13:rgb[2];data[o+3]=255;}
 m.addImage(id,{width:size,height:size,data},{pixelRatio:1});return id;
}
let approvedMapIconAtlasPromise=null;
const APPROVED_MAP_ICON_NAMES=["commercial","private","military","unknown","cargo","bomber","fighter","drone","special-mission","satellite","space-station","satellite-navigation","satellite-communications","satellite-military","satellite-science","satellite-weather","satellite-earth-observation","satellite-unknown","conflict","earthquake","wildfire","volcano","flood","spacecraft","weather","event-snow","event-drought","event-tsunami","event-landslide","event-manmade","event-water-colour","event-dust-haze","event-sea-lake-ice","event-temperature-hot","event-temperature-cold","energy-nuclear","energy-bioenergy","energy-geothermal","energy-marine","energy-solar","energy-wind","energy-hydro","energy-substations","energy-oil-fields","energy-gas-fields","energy-coal-mines","energy-refineries","energy-lng-terminals","energy-storage-facilities","ports-seaports","ports-airports","ports-border-crossings","comms-data-centres"];
const APPROVED_MAP_ICON_INDEX=Object.fromEntries(APPROVED_MAP_ICON_NAMES.map((name,index)=>[name,index]));
function registerApprovedMapIcons(){
 const m=state.map.instance;if(!mapStyleReady(m))return Promise.resolve(false);
 if(approvedMapIconAtlasPromise)return approvedMapIconAtlasPromise;
 window.__contextIconDiagnostics={status:'loading',added:[],error:null};
 approvedMapIconAtlasPromise=new Promise(resolve=>{
  const image=new Image();image.onload=()=>{
   try{
    if(image.naturalWidth!==640||image.naturalHeight!==1536)throw new Error('Approved icon atlas dimensions mismatch: expected 640x1536, received '+image.naturalWidth+'x'+image.naturalHeight);
    if(APPROVED_MAP_ICON_NAMES.length!==53)throw new Error('Approved icon register mismatch: expected 53 retained entries.');
    const canvas=document.createElement('canvas');canvas.width=image.naturalWidth;canvas.height=image.naturalHeight;const ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)throw new Error('Could not create icon atlas canvas context.');ctx.drawImage(image,0,0);
    const names=APPROVED_MAP_ICON_NAMES;
    names.forEach((name,index)=>{
     const pixels=ctx.getImageData((index%5)*128,Math.floor(index/5)*128,128,128);
     let minX=128,minY=128,maxX=-1,maxY=-1;
     for(let y=0;y<128;y++)for(let x=0;x<128;x++){const alpha=pixels.data[(y*128+x)*4+3];if(alpha>0){if(x<minX)minX=x;if(x>maxX)maxX=x;if(y<minY)minY=y;if(y>maxY)maxY=y;}}
     if(maxX<minX||maxY<minY)throw new Error('Approved icon atlas cell is empty: '+name);
     const cropWidth=maxX-minX+1,cropHeight=maxY-minY+1,scale=Math.min(88/cropWidth,88/cropHeight),drawWidth=Math.max(1,Math.round(cropWidth*scale)),drawHeight=Math.max(1,Math.round(cropHeight*scale));
     const sourceCanvas=document.createElement('canvas');sourceCanvas.width=128;sourceCanvas.height=128;const sourceContext=sourceCanvas.getContext('2d');if(!sourceContext)throw new Error('Could not create icon crop context: '+name);sourceContext.putImageData(pixels,0,0);
     const iconCanvas=document.createElement('canvas');iconCanvas.width=96;iconCanvas.height=96;const iconContext=iconCanvas.getContext('2d');if(!iconContext)throw new Error('Could not create icon output context: '+name);iconContext.imageSmoothingEnabled=true;
     iconContext.drawImage(sourceCanvas,minX,minY,cropWidth,cropHeight,Math.floor((96-drawWidth)/2),Math.floor((96-drawHeight)/2),drawWidth,drawHeight);
     const output=iconContext.getImageData(0,0,96,96),id='ctx-approved-'+name;
     if(!m.hasImage(id))m.addImage(id,{width:96,height:96,data:output.data},{pixelRatio:2});
     window.__contextIconDiagnostics.added.push(id);
    });window.__contextIconDiagnostics.status='individual-icons-added';
    window.__contextIconDiagnostics.status='complete';resolve(true);
   }catch(error){window.__contextIconDiagnostics.status='failed';window.__contextIconDiagnostics.error=error?.stack||String(error);console.warn('Approved icon atlas registration failed',error);resolve(false);}
  };image.onerror=event=>{window.__contextIconDiagnostics.status='image-error';approvedMapIconAtlasPromise=null;const detail={asset:'/assets/context-map-icons.png',stage:'atlas-image-load',error:event?.message||'Atlas image failed to load'};(window.__contextIconDiagnostics.failures||(window.__contextIconDiagnostics.failures=[])).push(detail);console.warn('Approved icon atlas could not be loaded; fallback markers remain active.',detail);resolve(false);};image.src='/assets/context-map-icons.png';
 });
 return approvedMapIconAtlasPromise;
}
function approvedIconId(kind){const aliases={'terrestrial-snow':'event-snow','terrestrial-drought':'event-drought','terrestrial-manmade':'event-manmade','terrestrial-tsunami':'event-tsunami','terrestrial-landslide':'event-landslide','terrestrial-water-color':'event-water-colour','terrestrial-water-colour':'event-water-colour','terrestrial-dust-haze':'event-dust-haze','terrestrial-sea-lake-ice':'event-sea-lake-ice','terrestrial-temperature-extremes':'event-temperature-hot','energy-oil':'energy-oil-fields','energy-gas':'energy-gas-fields','energy-coal':'energy-coal-mines','ports-land-border-crossings':'ports-border-crossings','spaceStation':'space-station','terrestrial-earthquake':'earthquake','terrestrial-flood':'flood','terrestrial-wildfire':'wildfire','terrestrial-volcano':'volcano','terrestrial-severe-storms':'weather','event-severe-storms':'weather','terrestrial-temperature-extremes':'event-temperature-hot','temperature-hot':'event-temperature-hot','temperature-cold':'event-temperature-cold','aircraftCommercial':'commercial','aircraftPrivate':'private','aircraftMilitary':'military','aircraftUnknown':'unknown','aircraftCargo':'cargo','aircraftBomber':'bomber','aircraftFighter':'fighter','aircraftDrone':'drone','aircraftSpecialMission':'special-mission','spacecraft':'spacecraft','satellite-other':'satellite-unknown','conflict-event':'conflict','earthquake':'earthquake','wildfire':'wildfire','volcano':'volcano','flood':'flood','natural-event':null,'weather-alert':'weather','terrestrial-snow':'event-snow','terrestrial-drought':'event-drought','terrestrial-tsunami':'event-tsunami','terrestrial-landslide':'event-landslide','terrestrial-manmade':'event-manmade','terrestrial-water-color':'event-water-colour','terrestrial-water-colour':'event-water-colour','terrestrial-dust-haze':'event-dust-haze','terrestrial-sea-lake-ice':'event-sea-lake-ice','terrestrial-temperature-hot':'event-temperature-hot','terrestrial-temperature-cold':'event-temperature-cold','satellite-navigation':'satellite-navigation','satellite-communications':'satellite-communications','satellite-military':'satellite-military','satellite-science':'satellite-science','satellite-weather':'satellite-weather','satellite-earth-observation':'satellite-earth-observation','satellite-unknown':'satellite-unknown'};if(kind==='natural-event')return null;let name=aliases[kind]||kind;if(kind.startsWith('aircraftMilitary')){const subtype=kind.slice('aircraftMilitary'.length).toLowerCase();name=subtype.includes('bomber')?'bomber':subtype.includes('fighter')?'fighter':subtype.includes('drone')?'drone':subtype.includes('special')||subtype.includes('other')?'special-mission':'military';}const index=APPROVED_MAP_ICON_INDEX[name];return index===undefined?null:'ctx-approved-'+APPROVED_MAP_ICON_NAMES[index];}
const TERRESTRIAL_ICON_SVGS={
 'terrestrial-snow':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#83cfe8" stroke-width="2" stroke-linecap="round"><path d="M16 3v26M4.7 9.5l22.6 13M4.7 22.5l22.6-13"/><path d="M12.5 6.5L16 10l3.5-3.5M12.5 25.5L16 22l3.5 3.5M5.5 14l4.8-1.2-1.2-4.8M21.7 24l1.2-4.8 4.8 1.2M5.5 18l4.8 1.2-1.2 4.8M21.7 8l1.2 4.8 4.8-1.2"/></g></svg>',
 'terrestrial-drought':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#e3a445" stroke-width="2" stroke-linecap="round"><circle cx="16" cy="9" r="4"/><path d="M16 1v2M16 15v2M8 9H6M26 9h-2M10.3 3.3l1.4 1.4M22.3 13.3l1.4 1.4M23.7 3.3l-1.4 1.4M9.7 13.3l-1.4 1.4M8 22c2-2 4-2 6 0s4 2 6 0 4-2 6 0M8 27c2-2 4-2 6 0s4 2 6 0 4-2 6 0"/></g></svg>',
 'terrestrial-manmade':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#d4b36b" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M4 27V16l8 5v-5l8 5V12l8 4v11zM7 16V7h4v11M22 12V5h4v9"/><path d="M7 4c-2-2 2-2 0-4M23 2c-2-2 2-2 0-4" opacity=".8"/></g></svg>',
 'terrestrial-tsunami':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#3d9fe2" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M3 25c4-5 8-5 12 0s8 5 14 0M3 19c3-4 7-4 10 0M13 19c3-5 7-6 11-2 2 2 3 4 5 4"/><path d="M21 8c4 0 7 3 7 7-3-2-6-2-9 0-2-4-1-7 2-7z"/></g></svg>',
 'terrestrial-landslide':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#b88a58" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 25l9-15 5 8 4-6 8 13z"/><path d="M6 27h23M18 7l3-3 3 3-3 3zM24 14l2-2 2 2-2 2z"/></g></svg>',
 'terrestrial-water-color':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path d="M16 3C13 9 7 15 7 21a9 9 0 0018 0c0-6-6-12-9-18z" fill="#ed4b55" stroke="#ffb1b4" stroke-width="1.5"/><path d="M10 21c3-2 6 2 9 0 1-.7 2-1 3-1" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round"/></svg>',
 'terrestrial-dust-haze':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#c5c6b9" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 19a6 6 0 010-12 8 8 0 0115 3 5 5 0 010 9zM3 24h19M7 28h21"/></g></svg>',
 'terrestrial-sea-lake-ice':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#7ccfe8" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M16 3L28 10v13l-12 6L4 23V10zM16 3v13m12-6l-12 6-12-6M16 16v13"/></g></svg>',
 'terrestrial-temperature-extremes':'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#e46a4d" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 18V6a4 4 0 018 0v12a7 7 0 11-8 0z"/><path d="M17 10v13"/><circle cx="17" cy="24" r="2.5" fill="#e46a4d" stroke="none"/><path d="M23 7h4M23 12h3"/></g></svg>'
};
const SPACECRAFT_ICON_SVG='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path d="M3 16c3-5 8-7 14-7s9 2 12 7c-3 5-6 7-12 7S6 21 3 16z" fill="#dce5e8" stroke="#17232b" stroke-width="1.5"/><path d="M5 12L2 9v14l3-3M27 12l3-3v14l-3-3" fill="#67c9d0" stroke="#17232b" stroke-width="1.2"/><circle cx="20" cy="16" r="2.7" fill="#91d6e8" stroke="#263746" stroke-width="1"/></svg>';
function spacecraftIconDataUri(){return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(SPACECRAFT_ICON_SVG);}
function terrestrialIconDataUri(kind){const svg=TERRESTRIAL_ICON_SVGS[kind];return svg?'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg):null;}
function registerTerrestrialMarkerIcon(kind){
 const m=state.map.instance,id='ctx-'+kind;if(!mapStyleReady(m))return Promise.resolve(false);if(m.hasImage(id))return Promise.resolve(true);
 const uri=terrestrialIconDataUri(kind);if(!uri)return Promise.resolve(false);
 return new Promise(resolve=>{const image=new Image();image.onload=()=>{try{if(!m.hasImage(id))m.addImage(id,image,{pixelRatio:1});resolve(true);}catch(error){console.warn('Terrestrial icon registration failed',{kind,error});resolve(false);}};image.onerror=()=>resolve(false);image.src=uri;});
}
function registerOrbitalMarkerIcon(id,kind,color){
 const m=state.map.instance,diag=window.__contextIconDiagnostics||(window.__contextIconDiagnostics={status:'active',added:[],failures:[]});
 if(!mapStyleReady(m))return Promise.resolve(false);if(m.hasImage(id))return Promise.resolve(true);
 if(mapIconPromises.has(id))return mapIconPromises.get(id).then(value=>value===true);
 const promise=registerApprovedMapIcons().then(()=>{if(m.hasImage(id))return true;const size=48,canvas=document.createElement('canvas');canvas.width=size;canvas.height=size;const ctx=canvas.getContext('2d');if(!ctx)throw new Error('Canvas 2D context unavailable');
  if(kind==='spacecraft'){ctx.save();ctx.scale(1.5,1.5);ctx.translate(16,16);ctx.rotate(-Math.PI/2);const body=ctx.createLinearGradient(0,-7,0,7);body.addColorStop(0,'#fff');body.addColorStop(.48,'#dce5e8');body.addColorStop(1,'#899aa5');ctx.shadowColor='rgba(65,190,220,.55)';ctx.shadowBlur=4;ctx.fillStyle=body;ctx.strokeStyle='#101923';ctx.lineWidth=1.35;ctx.beginPath();ctx.moveTo(-14,0);ctx.quadraticCurveTo(-12,-6.2,-5,-6.5);ctx.lineTo(7,-5.5);ctx.quadraticCurveTo(14,-4.5,15,0);ctx.quadraticCurveTo(14,4.5,7,5.5);ctx.lineTo(-5,6.5);ctx.quadraticCurveTo(-12,6.2,-14,0);ctx.closePath();ctx.fill();ctx.stroke();ctx.shadowBlur=0;ctx.fillStyle='#263746';ctx.strokeStyle='#111c28';ctx.lineWidth=.7;ctx.beginPath();ctx.ellipse(7,0,3.1,2.5,0,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.fillStyle='#91d6e8';ctx.globalAlpha=.8;ctx.beginPath();ctx.ellipse(7.6,-.65,1.4,.65,0,0,Math.PI*2);ctx.fill();ctx.globalAlpha=1;ctx.strokeStyle='#758895';ctx.lineWidth=.55;ctx.beginPath();ctx.moveTo(-5,-5.7);ctx.lineTo(-5,5.7);ctx.moveTo(-9,-4.5);ctx.lineTo(-9,4.5);ctx.stroke();ctx.fillStyle='#293744';ctx.beginPath();ctx.moveTo(-14,-4);ctx.lineTo(-10,-5.8);ctx.lineTo(-10,5.8);ctx.lineTo(-14,4);ctx.closePath();ctx.fill();ctx.strokeStyle='#dce9ed';ctx.lineWidth=.55;ctx.beginPath();ctx.moveTo(-2,-5.5);ctx.lineTo(4,-5.1);ctx.moveTo(-2,5.5);ctx.lineTo(4,5.1);ctx.stroke();ctx.restore();}
  else{const base=m.getImage('ctx-approved-satellite');if(base?.data){const source=document.createElement('canvas');source.width=base.data.width;source.height=base.data.height;const sourceContext=source.getContext('2d');if(sourceContext){sourceContext.putImageData(new ImageData(new Uint8ClampedArray(base.data.data),base.data.width,base.data.height),0,0);ctx.drawImage(source,0,0,size,size);}}else{ctx.save();ctx.translate(16,16);ctx.strokeStyle='#17212a';ctx.lineWidth=1.1;ctx.fillStyle='#bfc8d5';ctx.fillRect(-3,-4,6,8);ctx.strokeRect(-3,-4,6,8);ctx.fillStyle='#4da3e8';ctx.fillRect(-15,-5,10,10);ctx.fillRect(5,-5,10,10);ctx.strokeRect(-15,-5,10,10);ctx.strokeRect(5,-5,10,10);ctx.beginPath();ctx.moveTo(0,-4);ctx.lineTo(0,-11);ctx.moveTo(0,4);ctx.lineTo(0,11);ctx.stroke();ctx.restore();}
   if(kind==='satellite-other'){m.addImage(id,canvas,{pixelRatio:1});(diag.added||(diag.added=[])).push(id);return true;}const accents={'satellite-communications':'#4da3e8','satellite-weather':'#58bd83','satellite-navigation':'#a78bfa','satellite-science':'#e5b45b','satellite-military':'#d96a6a'};const accent=accents[kind]||color||'#bfc8d5';ctx.fillStyle='#101710';ctx.beginPath();ctx.arc(25,7,6,0,Math.PI*2);ctx.fill();ctx.fillStyle=accent;ctx.beginPath();ctx.arc(25,7,4.2,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#101710';ctx.lineWidth=1.2;ctx.beginPath();if(kind==='satellite-communications'){ctx.arc(25,7,2.1,Math.PI*1.15,Math.PI*1.85);}else if(kind==='satellite-weather'){ctx.arc(25,7,2.1,Math.PI,Math.PI*2);}else if(kind==='satellite-navigation'){ctx.moveTo(25,4);ctx.lineTo(27,10);ctx.lineTo(23,8);ctx.closePath();}else if(kind==='satellite-science'){ctx.arc(25,7,1.2,0,Math.PI*2);}else if(kind==='satellite-military'){ctx.moveTo(25,4);ctx.lineTo(28,7);ctx.lineTo(25,10);ctx.lineTo(22,7);ctx.closePath();}ctx.stroke();}
  const pixels=ctx.getImageData(0,0,size,size);m.addImage(id,{width:size,height:size,data:pixels.data},{pixelRatio:1});(diag.added||(diag.added=[])).push(id);return true;
 }).catch(error=>{const detail={kind,id,asset:kind==='spacecraft'?'generated-spacecraft-canvas':'/assets/context-map-icons.png',stage:'orbital-canvas-registration',error:error?.stack||String(error)};(diag.failures||(diag.failures=[])).push(detail);console.warn('Orbital map icon registration failed; using fallback marker',detail);return false;});
 mapIconPromises.set(id,promise);return promise;
}
function registerSvgMarkerIcon(id,kind,svg){
 const m=state.map.instance,diag=window.__contextIconDiagnostics||(window.__contextIconDiagnostics={status:'active',added:[],failures:[]});
 if(!mapStyleReady(m))return Promise.resolve(false);if(m.hasImage(id))return Promise.resolve(true);
 if(mapIconPromises.has(id))return mapIconPromises.get(id).then(value=>value===id||value===true);
 const started=performance.now();
 const promise=new Promise(resolve=>{const image=new Image();let settled=false;
  const fail=(stage,error)=>{if(settled)return;settled=true;const detail={kind,id,asset:'inline-svg',stage,error:error?.stack||String(error||'unknown'),elapsedMs:Math.round(performance.now()-started)};(diag.failures||(diag.failures=[])).push(detail);console.warn('Map marker icon registration failed; using fallback marker',detail);resolve(false);};
  image.onload=()=>{try{if(!mapStyleReady(m))return fail('map-style-not-ready','Map style changed before image registration');if(!image.naturalWidth||!image.naturalHeight)return fail('image-dimensions','Invalid SVG dimensions '+image.naturalWidth+'x'+image.naturalHeight);if(!m.hasImage(id))m.addImage(id,image,{pixelRatio:1});settled=true;(diag.added||(diag.added=[])).push(id);resolve(true);}catch(error){fail('maplibre-addImage',error);}};
  image.onerror=event=>fail('image-load-or-svg-decode',event instanceof Error?event:new Error('SVG image load/decode failed'));
  image.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);
  if(typeof image.decode==='function')image.decode().catch(error=>{if(!image.complete||!image.naturalWidth)fail('image-decode',error);});
 });mapIconPromises.set(id,promise);return promise;
}
function normaliseTerrestrialSvg(svg){
 if(typeof svg!=='string'||!svg.startsWith('<svg'))return svg;
 const end=svg.lastIndexOf('</svg>'),rootEnd=svg.indexOf('>');
 if(end<0||rootEnd<0||rootEnd>end)return svg;
 let root=svg.slice(0,rootEnd);
 if(!/\bwidth\s*=/.test(root))root+=' width="48"';
 if(!/\bheight\s*=/.test(root))root+=' height="48"';
 if(!/\bviewBox\s*=/.test(root))root+=' viewBox="0 0 32 32"';
 if(!/\bpreserveAspectRatio\s*=/.test(root))root+=' preserveAspectRatio="xMidYMid meet"';
 return root+'><g transform="translate(2 2) scale(.875)">'+svg.slice(rootEnd+1,end)+'</g>'+svg.slice(end);
}
function ensureMapIcon(kind,color,heading=0){
 const m=state.map.instance;if(!mapStyleReady(m))return Promise.resolve(null);
 const fallback=ensureFallbackMapIcon(color),id=approvedIconId(kind);if(!id)return Promise.resolve(fallback);
 if(id.startsWith('ctx-terrestrial-'))return registerSvgMarkerIcon(id,kind,normaliseTerrestrialSvg(TERRESTRIAL_ICON_SVGS[kind])).then(ok=>ok&&m.hasImage(id)?id:fallback);
 if(id.startsWith('ctx-orbital-'))return registerOrbitalMarkerIcon(id,kind,color).then(()=>m.hasImage(id)?id:fallback);
 if(m.hasImage(id))return Promise.resolve(id);if(mapIconPromises.has(id))return mapIconPromises.get(id);
 const promise=registerApprovedMapIcons().then(()=>m.hasImage(id)?id:fallback).catch(error=>{const d=window.__contextIconDiagnostics||(window.__contextIconDiagnostics={failures:[]});(d.failures||(d.failures=[])).push({kind,id,asset:'/assets/context-map-icons.png',stage:'atlas-registration',error:error?.stack||String(error)});console.warn('Approved map icon unavailable; using fallback marker',{kind,id,asset:'/assets/context-map-icons.png',stage:'atlas-registration',error});return fallback;});
 mapIconPromises.set(id,promise);return promise;
}
const MAP_CLUSTER_GROUPS=[{"id":"earthquake","source":"context-event-cluster-earthquake","event":true,"kind":"earthquake","icon":"ctx-approved-earthquake","color":"#f69d09"},{"id":"conflict","source":"context-event-cluster-conflict","event":true,"kind":"conflict-event","icon":"ctx-approved-conflict","color":"#e43233"},{"id":"severe-storms","source":"context-event-cluster-severe-storms","event":true,"kind":"event-severe-storms","icon":"ctx-approved-weather","color":"#2b63ea"},{"id":"wildfire","source":"context-event-cluster-wildfire","event":true,"kind":"wildfire","icon":"ctx-approved-wildfire","color":"#ee641c"},{"id":"volcano","source":"context-event-cluster-volcano","event":true,"kind":"volcano","icon":"ctx-approved-volcano","color":"#e47405"},{"id":"flood","source":"context-event-cluster-flood","event":true,"kind":"flood","icon":"ctx-approved-flood","color":"#2963ea"},{"id":"terrestrial-snow","source":"context-event-cluster-terrestrial-snow","event":true,"kind":"event-snow","icon":"ctx-approved-event-snow","color":"#44befa"},{"id":"terrestrial-drought","source":"context-event-cluster-terrestrial-drought","event":true,"kind":"event-drought","icon":"ctx-approved-event-drought","color":"#bc5e16"},{"id":"terrestrial-manmade","source":"context-event-cluster-terrestrial-manmade","event":true,"kind":"event-manmade","icon":"ctx-approved-event-manmade","color":"#54728c"},{"id":"terrestrial-tsunami","source":"context-event-cluster-terrestrial-tsunami","event":true,"kind":"event-tsunami","icon":"ctx-approved-event-tsunami","color":"#1947d0"},{"id":"terrestrial-landslide","source":"context-event-cluster-terrestrial-landslide","event":true,"kind":"event-landslide","icon":"ctx-approved-event-landslide","color":"#8b4817"},{"id":"terrestrial-water-color","source":"context-event-cluster-terrestrial-water-color","event":true,"kind":"event-water-colour","icon":"ctx-approved-event-water-colour","color":"#e42022"},{"id":"terrestrial-dust-haze","source":"context-event-cluster-terrestrial-dust-haze","event":true,"kind":"event-dust-haze","icon":"ctx-approved-event-dust-haze","color":"#9c5121"},{"id":"terrestrial-sea-lake-ice","source":"context-event-cluster-terrestrial-sea-lake-ice","event":true,"kind":"event-sea-lake-ice","icon":"ctx-approved-event-sea-lake-ice","color":"#82d2f7"},{"id":"temperature-hot","source":"context-event-cluster-temperature-hot","event":true,"kind":"event-temperature-hot","icon":"ctx-approved-event-temperature-hot","color":"#d4362f"},{"id":"temperature-cold","source":"context-event-cluster-temperature-cold","event":true,"kind":"event-temperature-cold","icon":"ctx-approved-event-temperature-cold","color":"#2e6fcf"},{"id":"aircraft-commercial","source":"context-asset-cluster-commercial","event":false,"kind":"aircraft","icon":"ctx-approved-commercial","color":"#1ea951"},{"id":"aircraft-private","source":"context-asset-cluster-private","event":false,"kind":"aircraft","icon":"ctx-approved-private","color":"#8340eb"},{"id":"aircraft-military","source":"context-asset-cluster-military","event":false,"kind":"aircraft","icon":"ctx-approved-military","color":"#da2c2d"},{"id":"aircraft-unknown","source":"context-asset-cluster-unknown","event":false,"kind":"aircraft","icon":"ctx-approved-unknown","color":"#f2b330"},{"id":"space-station","source":"context-asset-cluster-station","event":false,"kind":"satellite","icon":"ctx-approved-space-station","color":"#e49b20"},{"id":"satellite-communications","source":"context-asset-cluster-communications","event":false,"kind":"satellite","icon":"ctx-approved-satellite-communications","color":"#2a69dd"},{"id":"satellite-weather","source":"context-asset-cluster-weather","event":false,"kind":"satellite","icon":"ctx-approved-satellite-weather","color":"#148bc8"},{"id":"satellite-navigation","source":"context-asset-cluster-navigation","event":false,"kind":"satellite","icon":"ctx-approved-satellite-navigation","color":"#7e3de8"},{"id":"satellite-science","source":"context-asset-cluster-science","event":false,"kind":"satellite","icon":"ctx-approved-satellite-science","color":"#4337c2"},{"id":"satellite-military","source":"context-asset-cluster-military-space","event":false,"kind":"satellite","icon":"ctx-approved-satellite-military","color":"#d92d30"},{"id":"spacecraft","source":"context-asset-cluster-spacecraft","event":false,"kind":"satellite","icon":"ctx-approved-spacecraft","color":"#c8d6e0"},{"id":"satellite-unknown","source":"context-asset-cluster-unknown-space","event":false,"kind":"satellite","icon":"ctx-approved-satellite-unknown","color":"#f1549f"}]
const EVENT_COMPOSITE_GROUPS=MAP_CLUSTER_GROUPS.filter(group=>group.event&&group.kind!=='conflict-event');
const ORBITAL_COMPOSITE_GROUPS=MAP_CLUSTER_GROUPS.filter(group=>!group.event&&group.kind==='satellite');

function mapClusterGroupKey(item,iconKind){
 if(item.kind==='aircraft')return iconKind==='aircraftPrivate'?'aircraft-private':iconKind.startsWith('aircraftMilitary')?'aircraft-military':iconKind==='aircraftCommercial'?'aircraft-commercial':'aircraft-unknown';
 if(item.kind==='satellite')return iconKind==='space-station'?'space-station':iconKind||'satellite-unknown';
 if(item.kind==='conflict-event')return'conflict';
 if(['earthquake','natural-event','weather-alert'].includes(item.kind)){
  const key=terrestrialEventLayer(item);
  if(key==='earthquakes')return'earthquake';if(key==='floods')return'flood';if(key==='wildfires')return'wildfire';if(key==='volcanoes')return'volcano';if(key==='severe-storms')return'severe-storms';
  if(key==='snow')return'terrestrial-snow';if(key==='drought')return'terrestrial-drought';if(key==='manmade')return'terrestrial-manmade';if(key==='tsunamis')return'terrestrial-tsunami';if(key==='landslides')return'terrestrial-landslide';if(key==='water-color')return'terrestrial-water-color';if(key==='dust-haze')return'terrestrial-dust-haze';if(key==='sea-lake-ice')return'terrestrial-sea-lake-ice';
  if(key==='temperature-extremes')return iconKind==='event-temperature-hot'?'temperature-hot':iconKind==='event-temperature-cold'?'temperature-cold':null;
 }
 return null;
}
let navalIconManifestPromise=null,navalMapRequestKey=null,navalMapRefreshPromise=null,navalMapRefreshPending=false,navalMapLastFetchedAt=0,navalCatalogueCache=null;
const navalIconPromises=new Map();
function ensureMapFeatureLayers(){const m=state.map.instance;if(!mapStyleReady(m))return;
 if(!m.getSource('context-event-points'))m.addSource('context-event-points',{type:'geojson',data:{type:'FeatureCollection',features:[]},cluster:false});
 if(!m.getLayer('context-event-dots'))m.addLayer({id:'context-event-dots',type:'circle',source:'context-event-points',filter:['!', ['has','point_count']],paint:{'circle-radius':0,'circle-opacity':0,'circle-stroke-width':0}});
 if(!m.getLayer('context-event-symbol'))m.addLayer({id:'context-event-symbol',type:'symbol',source:'context-event-points',filter:['all',['!', ['has','point_count']],['has','icon']],layout:{'icon-image':['get','icon'],'icon-size':mapIconSizeExpression(),'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':2}});
 if(!m.getSource('context-asset-points'))m.addSource('context-asset-points',{type:'geojson',data:{type:'FeatureCollection',features:[]},cluster:false});
if(!m.getLayer('context-asset-dots'))m.addLayer({id:'context-asset-dots',type:'circle',source:'context-asset-points',filter:['!', ['has','point_count']],paint:{'circle-color':['get','color'],'circle-radius':0,'circle-opacity':0,'circle-stroke-width':0}});
 if(!m.getLayer('context-asset-symbol'))m.addLayer({id:'context-asset-symbol',type:'symbol',source:'context-asset-points',filter:['has','icon'],layout:{'icon-image':['get','icon'],'icon-size':mapIconSizeExpression(),'icon-rotate':['get','heading'],'icon-rotation-alignment':'map','icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':2}});
 if(!m.getLayer('context-asset-country-flag'))m.addLayer({id:'context-asset-country-flag',type:'symbol',source:'context-asset-points',filter:['all',['has','flag_icon'],['!=',['get','flag_icon'],'']],layout:{'icon-image':['get','flag_icon'],'icon-size':scaleZoomCurve(mapIconSizeExpression(),.48),'icon-offset':[1.15,-1.0],'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':0}});
 if(!m.getSource('naval-assets')){m.addSource('naval-assets',{type:'geojson',data:{type:'FeatureCollection',features:[]}});navalMapRequestKey=null;navalIconPromises.clear();navalIconManifestPromise=null;}
 if(!m.getSource('naval-formation-clusters'))m.addSource('naval-formation-clusters',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
 if(!m.getLayer('naval-assets-symbol'))m.addLayer({id:'naval-assets-symbol',type:'symbol',source:'naval-assets',filter:['has','icon_id'],layout:{'icon-image':['get','icon_id'],'icon-size':mapIconSizeExpression(),'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':2}});
 if(!m.getLayer('naval-assets-country-flag'))m.addLayer({id:'naval-assets-country-flag',type:'symbol',source:'naval-assets',filter:['all',['has','flag_icon'],['!=',['get','flag_icon'],'']],layout:{'icon-image':['get','flag_icon'],'icon-size':scaleZoomCurve(mapIconSizeExpression(),.48),'icon-offset':[1.15,-1.0],'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':0}});
 if(!m.getLayer('naval-formation-clusters-circle'))m.addLayer({id:'naval-formation-clusters-circle',type:'circle',source:'naval-formation-clusters',paint:{'circle-color':'#090d0b','circle-opacity':0,'circle-stroke-color':'#d8bd70','circle-stroke-width':2,'circle-radius':scaleZoomCurve(mapClusterIconSizeExpression(),38)}});
 if(!m.getLayer('naval-formation-clusters-symbol'))m.addLayer({id:'naval-formation-clusters-symbol',type:'symbol',source:'naval-formation-clusters',layout:{'icon-image':['get','icon_id'],'icon-size':mapClusterIconSizeExpression(),'icon-offset':[0,-.35],'icon-allow-overlap':true,'icon-ignore-placement':true}});
 if(!m.getLayer('naval-formation-clusters-count'))m.addLayer({id:'naval-formation-clusters-count',type:'symbol',source:'naval-formation-clusters',layout:{'text-field':['to-string',['get','count']],'text-size':11,'text-offset':[0,1.15],'text-allow-overlap':true,'text-ignore-placement':true},paint:{'text-color':'#f6f0dc','text-halo-color':'#080b09','text-halo-width':1.5}});

 const addCompositeClusterSource=(sourceId,groups,strokeColor,maxZoom,clusterRadius=48)=>{
  const clusterProperties=Object.fromEntries(groups.map(group=>[group.id,['+', ['case',['==',['get','clusterCategory'],group.id],1,0]]]));
  if(!m.getSource(sourceId))m.addSource(sourceId,{type:'geojson',data:{type:'FeatureCollection',features:[]},cluster:true,clusterRadius,clusterMaxZoom:maxZoom,clusterProperties});
  const activeFlags=groups.map(group=>['case',['>', ['get',group.id],0],1,0]);
  const activeCount=activeFlags.length===1?activeFlags[0]:['+',...activeFlags];
  const strokeCases=[];
  for(const group of groups){
   const onlyThis=['all',['>', ['get',group.id],0],...groups.filter(other=>other.id!==group.id).map(other=>['==',['get',other.id],0])];
   strokeCases.push(onlyThis,group.color);
  }
  strokeCases.push(strokeColor);
  const strokeExpression=['case',...strokeCases];
  if(!m.getLayer(sourceId+'-circles'))m.addLayer({id:sourceId+'-circles',type:'circle',source:sourceId,filter:['has','point_count'],paint:{'circle-color':'#080b08','circle-opacity':0,'circle-stroke-color':strokeExpression,'circle-stroke-opacity':1,'circle-stroke-width':2.5,'circle-radius':['step',['get','point_count'],34,10,38,50,42,200,46]}});
  else m.setPaintProperty(sourceId+'-circles','circle-stroke-color',strokeExpression);
  groups.forEach((group,index)=>{
   const column=index%4,row=Math.floor(index/4),offset=[Math.round((column-1.5)*10),Math.round((row-1.5)*10)-7];
   const mixedLayerId=sourceId+'-icon-'+group.id,singleLayerId=sourceId+'-single-'+group.id;
   const singleFilter=['all',['has','point_count'],['>', ['get',group.id],0],...groups.filter(other=>other.id!==group.id).map(other=>['==',['get',other.id],0])];
   const mixedFilter=['all',['has','point_count'],['>', ['get',group.id],0],['>',activeCount,1]];
   if(!m.getLayer(singleLayerId))m.addLayer({id:singleLayerId,type:'symbol',source:sourceId,filter:singleFilter,layout:{'icon-image':group.icon,'icon-size':mapClusterIconSizeExpression(),'icon-offset':[0,-.58],'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':0}});
   if(!m.getLayer(mixedLayerId))m.addLayer({id:mixedLayerId,type:'symbol',source:sourceId,filter:mixedFilter,layout:{'icon-image':group.icon,'icon-size':mapClusterIconSizeExpression(),'icon-offset':offset,'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':0}});
  });
  const fallbackIcon=sourceId.includes('event')?'ctx-approved-event-manmade':'ctx-approved-satellite-unknown';
  const fallbackLayer=sourceId+'-fallback-icon';
  if(m.hasImage(fallbackIcon)&&!m.getLayer(fallbackLayer))m.addLayer({id:fallbackLayer,type:'symbol',source:sourceId,filter:['all',['has','point_count'],['==',activeCount,0]],layout:{'icon-image':fallbackIcon,'icon-size':mapClusterIconSizeExpression(),'icon-offset':[0,-.58],'icon-allow-overlap':true,'icon-ignore-placement':true}});
  if(!m.getLayer(sourceId+'-count'))m.addLayer({id:sourceId+'-count',type:'symbol',source:sourceId,filter:['has','point_count'],layout:{'text-field':['to-string',['get','point_count']],'text-size':['interpolate',['linear'],['zoom'],1,10,10,12,16,14],'text-font':['Noto Sans Bold'],'text-offset':[0,2.25],'text-allow-overlap':true},paint:{'text-color':'#f5f5f0','text-halo-color':'#080b08','text-halo-width':1.3}});
  if(!m.getLayer(sourceId+'-individual'))m.addLayer({id:sourceId+'-individual',type:'symbol',source:sourceId,filter:['all',['!', ['has','point_count']],['has','icon']],layout:{'icon-image':['get','icon'],'icon-size':mapIconSizeExpression(),'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':2}});
 };
 addCompositeClusterSource('context-event-cluster-composite',EVENT_COMPOSITE_GROUPS,'#d8c16b',10,28);
 addCompositeClusterSource('context-asset-cluster-orbital-composite',ORBITAL_COMPOSITE_GROUPS,'#b9cbd8',8);
 for(const group of MAP_CLUSTER_GROUPS){
  if(EVENT_COMPOSITE_GROUPS.some(item=>item.id===group.id)||ORBITAL_COMPOSITE_GROUPS.some(item=>item.id===group.id))continue;
  if(!m.getSource(group.source))m.addSource(group.source,{type:'geojson',data:{type:'FeatureCollection',features:[]},cluster:true,clusterRadius:group.event?28:48,clusterMaxZoom:group.event&&group.kind!=='conflict-event'?10:group.kind==='aircraft'||group.kind==='satellite'?7:6});
  if(!m.getLayer(group.source+'-circles'))m.addLayer({id:group.source+'-circles',type:'circle',source:group.source,filter:['has','point_count'],paint:{'circle-color':group.color,'circle-opacity':0,'circle-stroke-color':group.color,'circle-stroke-opacity':1,'circle-stroke-width':2.5,'circle-radius':['step',['get','point_count'],32,10,36,50,40,200,44]}});
  const eventCompositeGroups=EVENT_COMPOSITE_GROUPS;
  const eventCompositeIndex=eventCompositeGroups.findIndex(item=>item.id===group.id);
  const angle=eventCompositeIndex<0?0:(eventCompositeIndex/eventCompositeGroups.length)*Math.PI*2;
  const eventOffset=eventCompositeIndex<0?[0,-11]:[Math.round(Math.cos(angle)*18),Math.round(Math.sin(angle)*18)-8];
  const eventCountOffset=eventCompositeIndex<0?[0,1.45]:[eventOffset[0],eventOffset[1]+18];
  if(!m.getLayer(group.source+'-icon'))m.addLayer({id:group.source+'-icon',type:'symbol',source:group.source,filter:['has','point_count'],layout:{'icon-image':group.icon,'icon-size':mapClusterIconSizeExpression(),'icon-offset':eventOffset,'icon-allow-overlap':true,'icon-ignore-placement':true}});
  if(!m.getLayer(group.source+'-count'))m.addLayer({id:group.source+'-count',type:'symbol',source:group.source,filter:['has','point_count'],layout:{'text-field':['to-string',['get','point_count']],'text-size':['interpolate',['linear'],['zoom'],1,11,10,13,16,15],'text-font':['Noto Sans Bold'],'text-offset':eventCountOffset,'text-allow-overlap':true},paint:{'text-color':'#f5f5f0','text-halo-color':'#080b08','text-halo-width':1.2}});
  if(!m.getLayer(group.source+'-individual'))m.addLayer({id:group.source+'-individual',type:'symbol',source:group.source,filter:['all',['!', ['has','point_count']],['has','icon']],layout:{'icon-image':['get','icon'],'icon-size':mapIconSizeExpression(),'icon-rotate':['get','heading'],'icon-rotation-alignment':'map','icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':2}});

 }
 if(state.map.mapClickHandlersBound)return;state.map.mapClickHandlersBound=true;window.__contextClusterClickDebug={clicks:0,hits:0,leafCount:0,error:null,registered:true};
 const inspectCluster = (sourceId, layerId, e) => {
  const isEventCluster=sourceId==='context-event-cluster-composite'||(sourceId.startsWith('context-event-cluster-')&&sourceId!=='context-event-cluster-conflict');
  const candidateLayers=[layerId,sourceId+'-count'].filter(id=>m.getLayer(id));
  let candidates=[...(e.features||[]),...m.queryRenderedFeatures(e.point,{layers:candidateLayers})];
  let feature=candidates.find(f=>f?.properties&&f.properties.cluster_id!==undefined);
  if(!feature)return;
  let clusters=[feature];
  if(isEventCluster&&sourceId!=='context-event-cluster-composite'){
   const eventLayers=MAP_CLUSTER_GROUPS.filter(group=>group.event&&group.kind!=='conflict-event').flatMap(group=>[group.source+'-circles',group.source+'-icon',group.source+'-count']).filter(id=>m.getLayer(id));
   const x=Number(e.point?.x)||0,y=Number(e.point?.y)||0;
   const nearby=m.queryRenderedFeatures([[x-38,y-38],[x+38,y+38]],{layers:eventLayers});
   const unique=new Map();
   for(const item of [...candidates,...nearby]){
    const src=item.layer?.source;if(!src||!item.properties||item.properties.cluster_id===undefined)continue;
    unique.set(src+':'+item.properties.cluster_id,item);
   }
   clusters=[...unique.values()];if(!clusters.length)clusters=[feature];
  }
  const leafTasks=clusters.map(cluster=>{
   const srcId=cluster.layer?.source||sourceId,src=m.getSource(srcId),id=cluster.properties.cluster_id,count=Number(cluster.properties.point_count)||0;
   return (async()=>{if(!src)return[];const leaves=[];for(let offset=0;offset<count;offset+=500){const limit=Math.min(500,count-offset);const batch=await new Promise((resolve,reject)=>{try{const result=src.getClusterLeaves(id,limit,offset);if(result&&typeof result.then==='function')result.then(resolve).catch(reject);else src.getClusterLeaves(id,limit,offset,(error,items)=>error?reject(error):resolve(items||[]));}catch(error){reject(error);}});leaves.push(...batch);if(batch.length<limit)break;}return leaves;})();
  });
  Promise.all(leafTasks).then(leafGroups=>{
   const count=clusters.reduce((sum,item)=>sum+(Number(item.properties.point_count)||0),0);
   const leaves=leafGroups.flat(),seen=new Set(),items=[];
   for(const leaf of leaves){const item=state.mapItemsByKey.get(leaf.properties.key);if(!item)continue;const key=assetKey(item);if(seen.has(key))continue;seen.add(key);items.push(item);}
   if(window.__contextClusterClickDebug){window.__contextClusterClickDebug.leafCount=items.length;window.__contextClusterClickDebug.compositeSources=clusters.map(item=>item.layer?.source);}
   const counts={};
   for(const item of items){
    const label=isEventCluster?(TERRESTRIAL_LABELS[terrestrialEventLayer(item)]||item.category||item.event_type||item.kind):item.kind==='aircraft'?classifyAircraft(item):item.kind==='satellite'?markerKind(item):item.kind;
    counts[label]=(counts[label]||0)+1;
   }
   const breakdown=Object.entries(counts).map(([key,n])=>'<div class="cluster-breakdown-row"><span>'+escapeHTML(String(key).replace(/-/g,' '))+'</span><b>'+n+'</b></div>').join('');
   if(isEventCluster){
    const coords=items.map(item=>({lat:Number(item.lat),lon:Number(item.lon)})).filter(point=>Number.isFinite(point.lat)&&Number.isFinite(point.lon));
    const range=values=>values.length?Math.min(...values).toFixed(2)+'–'+Math.max(...values).toFixed(2):'Not supplied';
    const magnitudes=items.map(item=>Number(item.magnitude)).filter(Number.isFinite),severities=items.map(item=>Number(item.severity)).filter(Number.isFinite);
    const times=items.map(item=>{const value=item.time||item.timestamp||item.date||item.startTime||'',numeric=Number(value);return Number.isFinite(numeric)&&numeric>0?numeric*(numeric<1e12?1000:1):new Date(value).getTime();}).filter(Number.isFinite);
    const geo=coords.length?'Lat '+range(coords.map(point=>point.lat))+' · Lon '+range(coords.map(point=>point.lon)):'Geographic detail unavailable';
    const time=times.length?new Date(Math.min(...times)).toLocaleString()+' – '+new Date(Math.max(...times)).toLocaleString():'Time range unavailable';
    const typeCount=Object.keys(counts).length,records=items.map((item,index)=>'<button type="button" class="cluster-record" data-cluster-index="'+index+'"><span>'+escapeHTML(eventTitle(item)||item.title||item.name||item.kind)+'</span><small>'+escapeHTML(TERRESTRIAL_LABELS[terrestrialEventLayer(item)]||item.category||item.kind)+'</small></button>').join('');
    const html='<div class="cluster-inspector"><b>Composite terrestrial cluster · '+count+' records · '+typeCount+' event types</b><div class="cluster-breakdown">'+breakdown+'</div><p>'+escapeHTML(geo)+'</p><p>Magnitude range: '+escapeHTML(range(magnitudes))+'</p><p>Numeric severity range: '+escapeHTML(range(severities))+'</p><p>Time range: '+escapeHTML(time)+'</p><div class="cluster-record-list">'+(records||'<small>Individual event records are unavailable.</small>')+'</div>'+(items.length<count?'<small>Summary based on '+items.length+' of '+count+' records.</small>':'')+'</div>';
    const popup=new maplibregl.Popup({closeButton:true,maxWidth:'380px'}).setLngLat(feature.geometry.coordinates).setHTML(html);
    popup.addTo(m);popup.getElement().querySelectorAll('[data-cluster-index]').forEach(button=>button.addEventListener('click',event=>{event.preventDefault();event.stopPropagation();const item=items[Number(button.dataset.clusterIndex)];if(!item)return;popup.remove();openEventReport(item);}));
    return;
   }
   const records=items.map((item,index)=>'<button type="button" class="cluster-record" data-cluster-index="'+index+'"><span>'+escapeHTML(eventTitle(item)||item.name||item.callsign||item.kind)+'</span><small>'+escapeHTML(item.kind==='aircraft'?(item.callsign||item.registration||'Aircraft'):item.kind)+'</small></button>').join('');
   const popup=new maplibregl.Popup({closeButton:true,maxWidth:'340px'}).setLngLat(feature.geometry.coordinates).setHTML('<div class="cluster-inspector"><b>'+count+' records in cluster</b><div class="cluster-breakdown">'+breakdown+'</div><div class="cluster-record-list">'+(records||'<small>No individual records available.</small>')+'</div><small>Showing up to 30 of '+count+' records.</small></div>');
   popup.addTo(m);popup.getElement().querySelectorAll('[data-cluster-index]').forEach(button=>button.addEventListener('click',event=>{event.preventDefault();event.stopPropagation();const item=items[Number(button.dataset.clusterIndex)];if(!item)return;popup.remove();requestAnimationFrame(()=>{if(['conflict-event','earthquake','natural-event','weather-alert'].includes(item.kind))openEventReport(item);else showItem(item);});}));
  }).catch(error=>{if(window.__contextClusterClickDebug)window.__contextClusterClickDebug.error=String(error);});
 };


 if(!state.map.navalHandlersBound){
  m.on('click','naval-assets-symbol',event=>{const feature=event.features&&event.features[0];if(feature)showNavalVesselPopup(feature.properties,feature.geometry.coordinates);});
  m.on('click','naval-formation-clusters-symbol',event=>{const feature=event.features&&event.features[0];if(feature)showNavalFormationPopup(feature.properties,event.lngLat);});
  m.on('click','naval-formation-clusters-count',event=>{const feature=event.features&&event.features[0];if(feature)showNavalFormationPopup(feature.properties,event.lngLat);});
  for(const layer of ['naval-assets-symbol','naval-formation-clusters-symbol','naval-formation-clusters-count']){m.on('mouseenter',layer,()=>{m.getCanvas().style.cursor='pointer';});m.on('mouseleave',layer,()=>{m.getCanvas().style.cursor=state.map.mode==='radius'?'crosshair':'grab';});}
  m.on('moveend',()=>{refreshNavalMapLayer().catch(error=>console.warn('Naval viewport refresh failed:',error));});
  state.map.navalHandlersBound=true;
 }
 m.on('click',e=>{const debug=window.__contextClusterClickDebug;if(debug)debug.clicks++;const layers=[...MAP_CLUSTER_GROUPS.flatMap(group=>[group.source+'-circles',group.source+'-icon',group.source+'-count']), 'context-event-cluster-composite-circles','context-event-cluster-composite-count','context-asset-cluster-orbital-composite-circles','context-asset-cluster-orbital-composite-count',...EVENT_COMPOSITE_GROUPS.map(group=>'context-event-cluster-composite-icon-'+group.id),...ORBITAL_COMPOSITE_GROUPS.map(group=>'context-asset-cluster-orbital-composite-icon-'+group.id)].filter(id=>m.getLayer(id));const hits=m.queryRenderedFeatures(e.point,{layers});if(debug)debug.hits=hits.length;const feature=hits.find(f=>f?.properties&&f.properties.cluster_id!==undefined);if(!feature)return;const sourceId=feature.layer?.source;if(debug)debug.layer=feature.layer?.id;inspectCluster(sourceId,feature.layer?.id,{point:e.point,features:[feature]});});
 for(const layer of [...MAP_CLUSTER_GROUPS.flatMap(group=>[group.source+'-circles',group.source+'-icon',group.source+'-count']), 'context-event-cluster-composite-circles','context-event-cluster-composite-count','context-asset-cluster-orbital-composite-circles','context-asset-cluster-orbital-composite-count',...EVENT_COMPOSITE_GROUPS.map(group=>'context-event-cluster-composite-icon-'+group.id),...ORBITAL_COMPOSITE_GROUPS.map(group=>'context-asset-cluster-orbital-composite-icon-'+group.id)]){if(!m.getLayer(layer))continue;m.on('mouseenter',layer,()=>{m.getCanvas().style.cursor='pointer';});m.on('mouseleave',layer,()=>{m.getCanvas().style.cursor=state.map.mode==='radius'?'crosshair':'grab';});}
 for(const [sourceId,kind] of [['context-event-cluster-composite','event'],['context-asset-cluster-orbital-composite','orbital']]){const layer=sourceId+'-individual';if(m.getLayer(layer)){m.on('click',layer,e=>{const feature=m.queryRenderedFeatures(e.point,{layers:[layer]})[0];const item=feature&&state.mapItemsByKey.get(feature.properties.key);if(item){if(kind==='event')openEventReport(item);else showItem(item);}});m.on('mouseenter',layer,()=>{m.getCanvas().style.cursor='pointer';});m.on('mouseleave',layer,()=>{m.getCanvas().style.cursor=state.map.mode==='radius'?'crosshair':'grab';});}}
 for(const layer of MAP_CLUSTER_GROUPS.map(group=>group.source+'-individual')){m.on('click',layer,e=>{const f=m.queryRenderedFeatures(e.point,{layers:[layer]})[0];if(!f)return;const item=state.mapItemsByKey.get(f.properties.key);if(!item)return;if(['conflict-event','earthquake','natural-event','weather-alert'].includes(item.kind))openEventReport(item);else showItem(item);});m.on('mouseenter',layer,()=>{m.getCanvas().style.cursor='pointer';});m.on('mouseleave',layer,()=>{m.getCanvas().style.cursor=state.map.mode==='radius'?'crosshair':'grab';});}
}
function renderMapMarkers(){
 const m=state.map.instance;if(!m||!state.map.loaded)return;
 if(!mapStyleReady(m)){
  if(!state.map.markerRenderRetryScheduled){state.map.markerRenderRetryScheduled=true;m.once('idle',()=>{state.map.markerRenderRetryScheduled=false;renderMap();});}
  return;
 }
 
 ensureMapFeatureLayers();const liveItems=Object.values(state.feeds).flat();
 let pinnedSnapshotChanged=false;for(const item of liveItems){if(isPinned(item)){const key=assetKey(item),next={...item,_pinnedSnapshot:true,_stalePin:false},previous=state.pinnedAssetData[key];if(!previous||JSON.stringify(previous)!==JSON.stringify(next)){state.pinnedAssetData[key]=next;pinnedSnapshotChanged=true;}}}
 if(pinnedSnapshotChanged)LOCAL.setItem('context.pinnedAssetData',JSON.stringify(state.pinnedAssetData));
 const snapshots=Object.values(state.pinnedAssetData||{}).filter(x=>!liveItems.some(l=>assetKey(l)===assetKey(x))).map(x=>({...x,_stalePin:true}));
 const eventFeatures=[],assetFeatures=[],clusterFeatures=new Map(MAP_CLUSTER_GROUPS.map(group=>[group.id,[]])),itemsByKey=new Map(),all=[...liveItems,...snapshots];
 for(const item of all){
  const pinned=isPinned(item);if(item._stalePin&&!pinned)continue;const kind=item.kind;
  const eventLayer=terrestrialEventLayer(item),layerKey=eventLayer||kind;if(!pinned&&!state.layerEnabled[layerKey])continue;if(['natural-event','weather-alert','earthquake'].includes(kind)&&!eventLayer){window.__contextUnmappedTerrestrialEvents=(window.__contextUnmappedTerrestrialEvents||0)+1;continue;}if(state.onlyPinned&&['aircraft','satellite'].includes(kind)&&!pinned)continue;
  const lat=Number(item.lat),lon=Number(item.lon);if(!Number.isFinite(lat)||!Number.isFinite(lon)||Math.abs(lat)>90||Math.abs(lon)>180)continue;
  const mk=markerKind(item);if(!mk){window.__contextUnmappedTerrestrialEvents=(window.__contextUnmappedTerrestrialEvents||0)+1;continue;}if(kind==='aircraft'&&!state.aircraftFilters[mk.startsWith('aircraftMilitary')?'military':mk==='aircraftCommercial'?'commercial':mk==='aircraftPrivate'?'private':'unknown'])continue;if(kind==='aircraft'&&mk.startsWith('aircraftMilitary')&&mk!=='aircraftMilitary'){const subtype=mk==='aircraftMilitaryCargo'?'cargo':mk==='aircraftMilitaryBomber'?'bomber':mk==='aircraftMilitaryFighter'?'fighter':mk==='aircraftMilitaryDrone'?'drone':'other';if(!state.militaryAircraftFilters[subtype])continue;}if(kind==='satellite'&&!state.orbitalTypes[classifyOrbitalObject(item)])continue;
  const color=markerColorKey(item),key=assetKey(item),iconKind=mk;itemsByKey.set(key,item);
  const clusterKey=mapClusterGroupKey(item,iconKind);const properties={key,kind,color,iconKind,icon:approvedIconId(iconKind),clusterCategory:clusterKey||'',heading:kind==='aircraft'&&mk!=='aircraftUnknown'?Number(item.track)||0:0,pinned:pinned?1:0,stale:item._stalePin?1:0,title:eventTitle(item),operatingCountryCode:kind==='aircraft'?String(item.operating_country_code||'').toUpperCase():'',registrationCountry:kind==='aircraft'?String(item.registration_country||''):''};
  const feature={type:'Feature',id:key,properties,geometry:{type:'Point',coordinates:[lon,lat]}};
  if(['aircraft','satellite'].includes(kind))assetFeatures.push(feature);else eventFeatures.push(feature);if(clusterKey&&clusterFeatures.has(clusterKey))clusterFeatures.get(clusterKey).push(feature);
 }
 state.mapItemsByKey=itemsByKey;
 const renderSeq=++state.mapRenderSeq,allFeatures=[...eventFeatures,...assetFeatures];
 window.__contextRenderDebug={renderSeq,eventFeatureCount:eventFeatures.length,assetFeatureCount:assetFeatures.length,feedCount:liveItems.length,iconKinds:allFeatures.map(f=>f.properties.iconKind),iconJobsCompleted:0,iconJobsTotal:allFeatures.length,stage:'prepared'};
 const applyFeatures=()=>{if(renderSeq!==state.mapRenderSeq||!state.map.instance||!mapStyleReady(state.map.instance))return;const ev=m.getSource('context-event-points'),as=m.getSource('context-asset-points');if(ev)ev.setData({type:'FeatureCollection',features:[]});if(as)as.setData({type:'FeatureCollection',features:[]});for(const group of MAP_CLUSTER_GROUPS){if(EVENT_COMPOSITE_GROUPS.some(item=>item.id===group.id)||ORBITAL_COMPOSITE_GROUPS.some(item=>item.id===group.id))continue;const source=m.getSource(group.source);if(source)source.setData({type:'FeatureCollection',features:clusterFeatures.get(group.id)||[]});}const eventComposite=m.getSource('context-event-cluster-composite'),orbitalComposite=m.getSource('context-asset-cluster-orbital-composite');if(eventComposite)eventComposite.setData({type:'FeatureCollection',features:EVENT_COMPOSITE_GROUPS.flatMap(group=>clusterFeatures.get(group.id)||[])});if(orbitalComposite)orbitalComposite.setData({type:'FeatureCollection',features:ORBITAL_COMPOSITE_GROUPS.flatMap(group=>clusterFeatures.get(group.id)||[])});window.__contextRenderDebug.clusterGroupCounts=Object.fromEntries(MAP_CLUSTER_GROUPS.map(group=>[group.id,(clusterFeatures.get(group.id)||[]).length]));const aircraftReturned=Number(state.aircraftLastReturnedCount??state.feeds.aircraft?.length??0),aircraftPlotted=assetFeatures.filter(feature=>feature.properties.kind==='aircraft'&&!feature.properties.stale).length;window.__contextRenderDebug.aircraftReturned=aircraftReturned;window.__contextRenderDebug.aircraftPlotted=aircraftPlotted;$('aircraft-map-render-status').textContent=`Map markers: ${aircraftPlotted} plotted / ${aircraftReturned} returned.`;$('mapped-count').textContent=fmt(allFeatures.length);renderMapLegend();};
 window.__contextRenderDebug.stage='approved-icons-loading';
 const iconKinds=[...new Set(allFeatures.map(feature=>feature.properties.iconKind))];
 const iconJobs=iconKinds.map(async kind=>{const color=allFeatures.find(feature=>feature.properties.iconKind===kind)?.properties.color||'#d8c16b';try{return[kind,await ensureMapIcon(kind,color,0)];}catch(error){console.warn('Individual map icon failed; using fallback marker',{kind,asset:kind.startsWith('terrestrial-')?'inline-svg':kind.startsWith('aircraftMilitary')?'military-svg':'approved-atlas',stage:'icon-job',error:error?.stack||String(error)});return[kind,ensureFallbackMapIcon(color)];}});
 Promise.all(iconJobs).then(results=>{if(renderSeq!==state.mapRenderSeq||!state.map.instance||!mapStyleReady(state.map.instance))return;const icons=new Map(results);for(const feature of allFeatures)feature.properties.icon=icons.get(feature.properties.iconKind)||null;for(const feature of assetFeatures){const code=feature.properties.operatingCountryCode;if(code){try{const flag=ensureCountryFlagIcon(code);if(flag)feature.properties.flag_icon=flag;}catch(error){console.warn('Operating-country flag image could not be prepared',code,error);}}}window.__contextRenderDebug.iconJobsCompleted=iconKinds.length;applyFeatures();window.__contextRenderDebug.stage='approved-icons-applied';}).catch(error=>{window.__contextRenderDebug.stage='icon-preparation-failed';window.__contextRenderDebug.error=error?.stack||String(error);console.warn('Map icon preparation failed',error);});
}

function renderMapLegend(){const host=$('map-legend');if(!host)return;const current=[];if(state.layerEnabled['conflict-event']&&state.feeds['conflict-event']?.length)current.push(['conflict-event','Conflict Records',['conflict']]);const eventIcons={earthquakes:['earthquake'],floods:['flood'],volcanoes:['volcano'],wildfires:['wildfire'],'severe-storms':['weather'],snow:['event-snow'],drought:['event-drought'],manmade:['event-manmade'],tsunamis:['event-tsunami'],landslides:['event-landslide'],'water-color':['event-water-colour'],'dust-haze':['event-dust-haze'],'sea-lake-ice':['event-sea-lake-ice'],'temperature-extremes':['event-temperature-hot','event-temperature-cold']};for(const layer of TERRESTRIAL_LAYERS){if(state.layerEnabled[layer.key]&&Object.values(state.feeds).flat().some(item=>terrestrialEventLayer(item)===layer.key))current.push([layer.key,layer.label,eventIcons[layer.key]||[layer.icon]]);}if(state.layerEnabled.aircraft&&state.feeds.aircraft?.length)current.push(['aircraft','Aircraft',['commercial','private','military','unknown']]);if(state.layerEnabled.satellite&&state.feeds.satellite?.length)current.push(['satellite','Tracked Orbital Objects',['satellite','space-station','spacecraft']]);const sprite=name=>{const i=APPROVED_MAP_ICON_INDEX[name];return Number.isInteger(i)?'<i class="map-legend-approved-icon" style="background-position:-'+(i%5)*18+'px -'+Math.floor(i/5)*18+'px"></i>':'';};host.innerHTML=current.slice(0,17).map(([key,label,icons])=>'<span class="map-legend-entry"><span class="map-legend-approved-icons">'+icons.map(sprite).join('')+'</span><span>'+escapeHTML(label)+'</span></span>').join('');}
function renderNaturalGeometry(){const m=state.map.instance;if(!mapStyleReady(m))return;const features=[];for(const item of state.feeds['natural-event']||[]){const layer=terrestrialEventLayer(item),g=item.geometry;if(!layer||!state.layerEnabled[layer]||!g||!g.type||!g.coordinates||!['Polygon','MultiPolygon'].includes(g.type))continue;features.push({type:'Feature',properties:{id:item.id,title:item.title,category:item.category},geometry:{type:g.type,coordinates:g.coordinates}});}const data={type:'FeatureCollection',features};if(!m.getSource('context-natural-geometry'))m.addSource('context-natural-geometry',{type:'geojson',data});else m.getSource('context-natural-geometry').setData(data);const color=state.layerColors['natural-event']||'#5bc58c';if(!m.getLayer('context-natural-fill'))m.addLayer({id:'context-natural-fill',type:'fill',source:'context-natural-geometry',paint:{'fill-color':color,'fill-opacity':0.17}});if(!m.getLayer('context-natural-line'))m.addLayer({id:'context-natural-line',type:'line',source:'context-natural-geometry',paint:{'line-color':color,'line-width':2,'line-opacity':0.95}});for(const id of ['context-natural-fill','context-natural-line']){m.setPaintProperty(id,id.endsWith('fill')?'fill-color':'line-color',color);m.setLayoutProperty(id,'visibility',features.length?'visible':'none');}}
let mapRenderFrame=0;
function renderMap(){updateTrackingControl();if(mapRenderFrame)return;mapRenderFrame=requestAnimationFrame(()=>{mapRenderFrame=0;renderMapMarkers();renderNaturalGeometry();updateCircles();});}
let mapPlaceLookupTimer=null;function updateMapCentre(lat,lon,move=false){state.map.lat=clamp(Number(lat),-85,85);state.map.lon=normalizeLon(Number(lon));state.lastMapPoint={lat:state.map.lat,lon:state.map.lon};$('map-coords').textContent=`LAT ${state.map.lat.toFixed(4)} · LON ${state.map.lon.toFixed(4)}`;$('map-center-readout').textContent=`${state.map.lat.toFixed(5)}° · ${state.map.lon.toFixed(5)}°`;$('map-center-detail').textContent=`Latitude ${state.map.lat.toFixed(5)}° · Longitude ${state.map.lon.toFixed(5)}° · Zoom ${state.map.instance?state.map.instance.getZoom().toFixed(1):state.map.zoom} · EPSG:3857`;if(!move){clearTimeout(mapPlaceLookupTimer);mapPlaceLookupTimer=setTimeout(async()=>{try{const d=await getJSON('/api/geocode/reverse?lat='+encodeURIComponent(state.map.lat)+'&lon='+encodeURIComponent(state.map.lon)+'&zoom=10');if(d&&typeof d==='object'){const a=d.address||{},place=d.name||[a.city||a.town||a.village||a.county,a.state,a.country].filter(Boolean).join(', ');if(place&&!state.map.selectedAssetKey)$('map-center-detail').textContent=`${place} · ${state.map.lat.toFixed(5)}°, ${state.map.lon.toFixed(5)}° · Zoom ${state.map.instance?.getZoom().toFixed(1)||state.map.zoom}`;}}catch{}},1400);}
 if(move&&state.map.instance)state.map.instance.easeTo({center:[state.map.lon,state.map.lat],duration:900});}
let mapNavigationSequence=0;function navigateMapTo(lat,lon,zoom=7,label='Selected location'){const targetLat=clamp(Number(lat),-85,85),targetLon=normalizeLon(Number(lon)),targetZoom=clamp(Number(zoom)||7,1,16),m=state.map.instance;if(!Number.isFinite(Number(lat))||!Number.isFinite(Number(lon))||Math.abs(Number(lat))>90||Math.abs(Number(lon))>180){notify('The selected record does not contain valid geographic coordinates.');return false;}const sequence=++mapNavigationSequence;state.map.lat=targetLat;state.map.lon=targetLon;state.lastMapPoint={lat:targetLat,lon:targetLon};switchView('overview');const fly=()=>{if(sequence!==mapNavigationSequence||!m)return;$('maplibre-map')?.scrollIntoView({behavior:'smooth',block:'center'});requestAnimationFrame(()=>requestAnimationFrame(()=>{if(sequence!==mapNavigationSequence)return;mapSize();m.stop();m.flyTo({center:[targetLon,targetLat],zoom:targetZoom,duration:850,essential:true});}));};if(m){if(m.loaded())fly();else m.once('load',fly);}updateMapCentre(targetLat,targetLon,false);const detail=$('map-center-detail');if(detail)detail.textContent=`${label} · ${targetLat.toFixed(5)}°, ${targetLon.toFixed(5)}° · Zoom ${targetZoom.toFixed(1)}`;return true;}
function setMapCenter(lat,lon){return navigateMapTo(lat,lon,Math.max(7,state.map.instance?.getZoom()||7));}
function setMapMode(mode){state.map.mode=mode;document.querySelectorAll('.tool-btn[data-tool]').forEach(b=>b.classList.toggle('active',b.dataset.tool===mode));$('maplibre-map').style.cursor=mode==='radius'?'crosshair':'grab';if(state.map.instance){if(mode==='radius')state.map.instance.dragPan.disable();else state.map.instance.dragPan.enable();}notify(mode==='radius'?'Radius tool active: drag on the map to draw a circle.':'Pan mode active.');}
function unitToKm(value,unit){const n=Number(value);if(!Number.isFinite(n)||n<=0)throw new Error('Enter a radius greater than zero.');return unit==='mi'?n*1.609344:unit==='m'?n/1000:n;}
function createCircle(lat,lon,km){state.circles.push({lat:Number(lat),lon:Number(lon),radiusKm:km});persistMapSettings();updateCircles();const area=circleAreaKm2(km);const detail=`Radius ${number(km,2)} km · diameter ${number(2*km,2)} km · spherical area estimate ${number(area,2)} km²`;$('map-center-detail').textContent=detail;notify(`Circle added · ${detail}`);}
function exportCoordinatePoint(lon,lat,format){const pointName='Context coordinate';let content,type,filename;if(format==='geojson'){content=JSON.stringify({type:'Feature',properties:{name:pointName,longitude:lon,latitude:lat},geometry:{type:'Point',coordinates:[lon,lat]}},null,2);type='application/geo+json';filename='context-coordinate.geojson';}else{content='<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>'+pointName+'</name><Point><coordinates>'+lon+','+lat+',0</coordinates></Point></Placemark></Document></kml>';type='application/vnd.google-earth.kml+xml';filename='context-coordinate.kml';}const blob=new Blob([content],{type}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notify('Coordinate exported as '+format.toUpperCase()+'.');}
function exportCircles(format){if(!state.circles.length){notify('There are no radius circles to export.');return;}let content,type,filename;if(format==='geojson'){const geo={type:'FeatureCollection',features:state.circles.map((c,i)=>({type:'Feature',properties:{name:`Context radius ${i+1}`,radius_km:c.radiusKm,diameter_km:c.radiusKm*2,area_km2:circleAreaKm2(c.radiusKm)},geometry:{type:'Polygon',coordinates:[circleCoords(c)]}}))};content=JSON.stringify(geo,null,2);type='application/geo+json';filename='context-radius-circles.geojson';}else{const p=state.circles.map((c,i)=>{const ring=circleCoords(c);return`<Placemark><name>Context radius ${i+1}</name><description>Radius ${c.radiusKm.toFixed(3)} km</description><Polygon><outerBoundaryIs><LinearRing><coordinates>${ring.map(x=>`${x[0]},${x[1]},0`).join(' ')}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>`;}).join('');content=`<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>${p}</Document></kml>`;type='application/vnd.google-earth.kml+xml';filename='context-radius-circles.kml';}const blob=new Blob([content],{type}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.click();URL.revokeObjectURL(url);}
let gibsAvailableDatePromise=null;
async function resolveGibsAvailableDate(){
 if(state.map.gibsDate)return state.map.gibsDate;
 if(gibsAvailableDatePromise)return gibsAvailableDatePromise;
 gibsAvailableDatePromise=(async()=>{
  const root='https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/',product='VIIRS_SNPP_CorrectedReflectance_TrueColor',matrix='GoogleMapsCompatible_Level9';
  const failures=[],today=new Date().toISOString().slice(0,10),start=new Date(Date.now()-60*86400000).toISOString().slice(0,10);
  // Ask GIBS for the actual available time domain. A rolling list of guessed dates
  // can repeatedly request dates outside a product's published temporal domain.
  const domainUrl=`${root}1.0.0/${product}/default/${matrix}/all/${start}--${today}.xml`;
  state.map.gibsDomainUrl=domainUrl;
  let availableDays=[];
  try{
   const response=await fetchMapResource(domainUrl,{mode:'cors',credentials:'omit'},15000);
   if(!response.ok)throw new Error('DescribeDomains HTTP '+response.status);
   const xml=new DOMParser().parseFromString(await response.text(),'application/xml');
   if(xml.querySelector('parsererror'))throw new Error('NASA DescribeDomains returned invalid XML.');
   const domains=[...xml.getElementsByTagName('*')].filter(node=>node.localName==='Domain').map(node=>node.textContent.trim()).filter(Boolean);
   for(const domain of domains)for(const period of domain.split(',')){
    const parts=period.trim().split('/');if(parts.length===3&&/^P1D$/i.test(parts[2])){
     const from=new Date(parts[0]+'T00:00:00Z'),to=new Date(parts[1]+'T00:00:00Z');if(!Number.isNaN(from.getTime())&&!Number.isNaN(to.getTime()))for(let d=to;d>=from&&availableDays.length<90;d=new Date(d.getTime()-86400000))availableDays.push(d.toISOString().slice(0,10));
    }else if(/^\d{4}-\d{2}-\d{2}$/.test(period.trim()))availableDays.push(period.trim());
   }
   availableDays=[...new Set(availableDays)].sort().reverse();
   state.map.gibsAvailableDates=availableDays.slice(0,90);
  }catch(error){failures.push('DescribeDomains: '+(error?.message||String(error)));}
  // Probe a tile at the current map centre, not a hard-coded tile on the other
  // side of the world. This validates the chosen date and the visible viewport.
  const m=state.map.instance,center=m?.getCenter?.()||{lng:18,lat:5},z=1,n=2**z;
  const x=Math.max(0,Math.min(n-1,Math.floor((center.lng+180)/360*n))),lat=Math.max(-85.05112878,Math.min(85.05112878,center.lat));
  const y=Math.max(0,Math.min(n-1,Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*n)));
  for(const day of availableDays.slice(0,14)){
   const url=`${root}${product}/default/${day}/${matrix}/${z}/${y}/${x}.jpg`;state.map.gibsProbeUrl=url;
   try{const result=await cacheMapDependency(url);if(result.downloaded||result.reused){state.map.gibsProduct=product;state.map.gibsMatrixSet=matrix;state.map.gibsFormat='jpg';state.map.gibsDate=day;state.map.satelliteOverlayError=null;return day;}}
   catch(error){failures.push(day+': '+(error?.message||String(error)));}
  }
  // GIBS default time is authoritative when DescribeDomains is unavailable or
  // the latest dates have no coverage at the current viewport tile.
  const defaultViirs=`${root}${product}/default/${matrix}/${z}/${y}/${x}.jpg`;state.map.gibsProbeUrl=defaultViirs;
  try{const result=await cacheMapDependency(defaultViirs);if(result.downloaded||result.reused){state.map.gibsProduct=product;state.map.gibsMatrixSet=matrix;state.map.gibsFormat='jpg';state.map.gibsDate='default';state.map.satelliteOverlayError=null;return'default';}}
  catch(error){failures.push('default VIIRS: '+(error?.message||String(error)));}
  const blueMarble=`${root}BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/${z}/${y}/${x}.jpeg`;state.map.gibsProbeUrl=blueMarble;
  try{const result=await cacheMapDependency(blueMarble);if(result.downloaded||result.reused){state.map.gibsProduct='BlueMarble_NextGeneration';state.map.gibsMatrixSet='GoogleMapsCompatible_Level8';state.map.gibsFormat='jpeg';state.map.gibsDate='default';state.map.satelliteOverlayError=null;return'default';}}
  catch(error){failures.push('Blue Marble fallback: '+(error?.message||String(error)));}
  throw new Error('NASA GIBS has no usable VIIRS or Blue Marble tile for the current viewport. '+failures.join(' | '));
 })();
 try{return await gibsAvailableDatePromise;}catch(error){gibsAvailableDatePromise=null;state.map.satelliteOverlayError=error?.message||String(error);throw error;}
}
function addRasterOverlays(){
 const m=state.map.instance,style=m?.getStyle?.();if(!mapStyleReady(m)||!style?.layers?.length)return;
 const layers=style.layers||[];
 state.map.satelliteHiddenLayers=state.map.satelliteHiddenLayers||{};
 if(state.map.satellite){
  for(const layer of layers){if(layer.type!=='fill'||layer.id.startsWith('context-')||layer.id.startsWith('infra-'))continue;if(!(layer.id in state.map.satelliteHiddenLayers))state.map.satelliteHiddenLayers[layer.id]=m.getLayoutProperty(layer.id,'visibility')||'visible';try{m.setLayoutProperty(layer.id,'visibility','none');}catch{}}
 }else{
  for(const [id,visibility] of Object.entries(state.map.satelliteHiddenLayers)){if(m.getLayer(id)){try{m.setLayoutProperty(id,'visibility',visibility);}catch{}}}
  state.map.satelliteHiddenLayers={};
 }
 const anchor=layers.find(x=>x.type==='line')?.id||layers.find(x=>x.type==='symbol')?.id||layers.find(x=>x.id==='context-circle-fill'||x.id.startsWith('infra-'))?.id;
 const remove=(layer,source)=>{if(m.getLayer(layer))m.removeLayer(layer);if(m.getSource(source))m.removeSource(source);};
 if(!state.map.satellite)remove('context-nasa-satellite-layer','context-nasa-satellite');
 if(!state.map.bathymetry)remove('context-gebco-layer','context-gebco');
 if(!state.map.terrain){remove('context-hillshade','context-dem-hillshade');if(m.getSource('context-dem-terrain'))m.removeSource('context-dem-terrain');try{m.setTerrain(null);}catch{}}
 if(state.map.satellite&&!m.getSource('context-nasa-satellite')){
  const addNasaSource=day=>{if(!state.map.satellite||m!==state.map.instance||!mapStyleReady(m)||m.getSource('context-nasa-satellite'))return;const product=state.map.gibsProduct||'VIIRS_SNPP_CorrectedReflectance_TrueColor',matrix=state.map.gibsMatrixSet||'GoogleMapsCompatible_Level9',format=state.map.gibsFormat||'jpg',timePath=product==='BlueMarble_NextGeneration'?'':`${day}/`,maxZoom=matrix==='GoogleMapsCompatible_Level8'?8:9;m.addSource('context-nasa-satellite',{type:'raster',tiles:[`ctxcache://tile/https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${product}/default/${timePath}${matrix}/{z}/{y}/{x}.${format}`],tileSize:256,minzoom:1,maxzoom:maxZoom,attribution:'NASA GIBS'});m.addLayer({id:'context-nasa-satellite-layer',type:'raster',source:'context-nasa-satellite',paint:{'raster-opacity':1}},anchor);const center=m.getCenter(),z=Math.min(maxZoom,Math.max(1,Math.floor(m.getZoom()))),n=2**z,lat=Math.max(-85.05112878,Math.min(85.05112878,center.lat)),x=Math.max(0,Math.min(n-1,Math.floor((center.lng+180)/360*n))),y=Math.max(0,Math.min(n-1,Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*n))),tileUrl=`https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${product}/default/${timePath}${matrix}/${z}/${y}/${x}.${format}`;state.map.satelliteViewportTileUrl=tileUrl;cacheMapDependency(tileUrl).then(()=>{state.map.satelliteViewportTileLoaded=true;}).catch(error=>{state.map.satelliteOverlayError=error?.message||String(error);console.warn('NASA GIBS viewport tile prefetch failed',error);});};
  if(state.map.gibsDate)addNasaSource(state.map.gibsDate);else resolveGibsAvailableDate().then(addNasaSource).catch(error=>{console.warn('NASA GIBS imagery unavailable',error);if(state.map.satellite)notify('NASA satellite imagery is unavailable: '+(error?.message||'no recent image date was found.'));});
 }
 if(state.map.bathymetry&&!m.getSource('context-gebco')){m.addSource('context-gebco',{type:'raster',tiles:['ctxcache://tile/https://wms.gebco.net/mapserv?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=gebco_latest_3&STYLES=&FORMAT=image/jpeg&SRS=EPSG:3857&WIDTH=256&HEIGHT=256&BBOX={bbox-epsg-3857}'],tileSize:256,attribution:'GEBCO_2026 Grid · GEBCO Compilation Group · BODC'});m.addLayer({id:'context-gebco-layer',type:'raster',source:'context-gebco',paint:{'raster-opacity':0.82}},anchor);}
 if(state.map.terrain&&!m.getSource('context-dem-hillshade')){m.addSource('context-dem-hillshade',{type:'raster-dem',tiles:['ctxcache://tile/https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png'],tileSize:256,maxzoom:15,encoding:'terrarium',attribution:'Mapzen Terrain Tiles · SRTM / 3DEP / GMTED / ETOPO1'});m.addLayer({id:'context-hillshade',type:'hillshade',source:'context-dem-hillshade',paint:{'hillshade-exaggeration':0.55,'hillshade-shadow-color':'#171b16','hillshade-highlight-color':'#c9bd9c','hillshade-accent-color':'#8c967b'}},anchor);}
}
function applyMapLanguage(){const m=state.map.instance;if(!mapStyleReady(m))return;const lang=state.map.language||'en';for(const layer of m.getStyle().layers||[]){if(layer.type!=='symbol'||!layer.layout?.['text-field'])continue;const original=JSON.stringify(layer.layout['text-field']);if(!/name(?=[:_"])/i.test(original))continue;const nonLatin=/name:nonlatin|name_nonlatin/i.test(original);if(lang==='en'&&nonLatin){try{m.setLayoutProperty(layer.id,'visibility','none');}catch{}continue;}let field;if(lang==='local')field=['coalesce',['get','name'],['get','name:latin'],['get','name:en']];else field=['coalesce',['get',`name:${lang}`],['get','name:latin'],['get','name:en'],['get','name']];try{m.setLayoutProperty(layer.id,'text-field',field);if(nonLatin&&lang!=='en')m.setLayoutProperty(layer.id,'visibility','visible');}catch{}}}
function applyMapLanguageWhenReady(map=state.map.instance){if(!map||map!==state.map.instance)return;let attempts=0;const apply=()=>{if(map!==state.map.instance)return;if(!mapStyleReady(map)){if(attempts++<80)setTimeout(apply,50);return;}applyMapLanguage();map.triggerRepaint();if(attempts++<3)setTimeout(()=>{if(map===state.map.instance&&mapStyleReady(map)){applyMapLanguage();map.triggerRepaint();}},120*attempts);};requestAnimationFrame(()=>requestAnimationFrame(apply));}
function changeMapLanguage(language){const allowed=['en','local','ar','fr','es','de','ru','zh','ja'];state.map.language=allowed.includes(language)?language:'local';LOCAL.setItem('context.mapLanguage',state.map.language);const select=$('map-language');if(select)select.value=state.map.language;const map=state.map.instance;if(map&&mapStyleReady(map)){requestAnimationFrame(()=>{if(map===state.map.instance&&mapStyleReady(map))applyMapLanguage();else map.once('idle',applyMapLanguage);});}}
function install3DBuildings(){
 const m=state.map.instance;if(!mapStyleReady(m)||state.map.viewMode!=='buildings')return false;
 const style=m.getStyle(),layers=style.layers||[],sources=Object.entries(style.sources||{});
 const existing=layers.some(layer=>layer.type==='fill-extrusion'&&(layer['source-layer']==='building'||String(layer.id||'').includes('building')));
 if(!existing&&!m.getLayer('context-3d-buildings')){
  const entry=sources.find(([id,source])=>source.type==='vector'&&((source.url||'').includes('tiles.openfreemap.org')||(source.tiles||[]).some(url=>url.includes('tiles.openfreemap.org'))));
  if(!entry){state.map.threeDBuildingsStatus='No compatible OpenFreeMap vector building source in this style.';return false;}
  const sourceId=entry[0],labelId=layers.find(layer=>layer.type==='symbol'&&layer.layout&&layer.layout['text-field'])?.id;
  const buildingLayer={id:'context-3d-buildings',type:'fill-extrusion',source:sourceId,'source-layer':'building',minzoom:13,filter:['!=',['get','hide_3d'],true],paint:{'fill-extrusion-color':'#92998f','fill-extrusion-height':['interpolate',['linear'],['zoom'],13,0,14,['coalesce',['get','render_height'],['get','height'],0]],'fill-extrusion-base':['coalesce',['get','render_min_height'],['get','min_height'],0],'fill-extrusion-opacity':0.82}};
  if(labelId)m.addLayer(buildingLayer,labelId);else m.addLayer(buildingLayer);
 }
 state.map.threeDBuildingsStatus=existing||m.getLayer('context-3d-buildings')?'3D building extrusion layer available; visible from zoom 13 where height data exists.':'3D building layer could not be installed.';
 if(m.getPitch()<40)m.easeTo({pitch:55,duration:650});
 return true;
}
function installMapSources(){const m=state.map.instance;if(!mapStyleReady(m))return;addRasterOverlays();install3DBuildings();addCircleLayers();registerApprovedMapIcons().finally(()=>{if(m!==state.map.instance||!mapStyleReady(m))return;ensureMapFeatureLayers();for(const [key,fc] of Object.entries(state.infrastructure)){if(!fc)continue;addInfrastructureLayers(key,fc,false);}applyMapLanguageWhenReady(m);renderMap();});}
window.__contextStylePerformance={samples:[],longTasks:[],visited:new Set()};
try{if('PerformanceObserver'in window){const observer=new PerformanceObserver(list=>{for(const entry of list.getEntries()){window.__contextStylePerformance.longTasks.push({durationMs:entry.duration,startTime:entry.startTime});if(window.__contextStylePerformance.longTasks.length>100)window.__contextStylePerformance.longTasks.shift();}});observer.observe({entryTypes:['longtask']});}}catch{}
let mapStyleTransition=Promise.resolve(),mapStyleDebounceTimer=null,mapStyleDebounceResolve=null;
function setMapStyle(style){
 if(mapStyleDebounceTimer)clearTimeout(mapStyleDebounceTimer);
 if(mapStyleDebounceResolve){mapStyleDebounceResolve();mapStyleDebounceResolve=null;}
 return new Promise(resolve=>{mapStyleDebounceResolve=resolve;mapStyleDebounceTimer=setTimeout(()=>{mapStyleDebounceTimer=null;if(mapStyleDebounceResolve===resolve)mapStyleDebounceResolve=null;Promise.resolve(applyMapStyle(style)).finally(resolve);},140);});
}
async function applyMapStyle(style){
 const m=state.map.instance;if(!m||!MAP_STYLES[style])return;const seq=++state.map.styleRequestSeq;
 mapStyleTransition=mapStyleTransition.catch(()=>{}).then(async()=>{
  if(seq!==state.map.styleRequestSeq||style===state.map.style)return;
  const transitionStarted=performance.now(),fromStyle=state.map.style,warm=window.__contextStylePerformance.visited.has(style);window.__contextStylePerformance.visited.add(style);
  const baseStyle=style==='satellite'?'dark':style;const previousBase=state.map.style==='satellite'?'dark':state.map.style;
  const camera={center:m.getCenter().toArray(),zoom:m.getZoom(),bearing:m.getBearing(),pitch:m.getPitch()};
  state.map.style=style;state.map.satellite=style==='satellite';LOCAL.setItem('context.mapStyle',style);LOCAL.setItem('context.satelliteImagery',JSON.stringify(state.map.satellite));$('map-style').value=style;
  if(baseStyle===previousBase){addRasterOverlays();window.__contextStylePerformance.samples.push({from:fromStyle,to:style,durationMs:performance.now()-transitionStarted,warm,baseStyleUnchanged:true});return;}
  state.map.styleDefinitionReady=false;
  $('map-loading').classList.remove('hidden');$('map-loading').textContent='Loading '+style+' map…';
  await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error('Map style load timed out after 30 seconds.')),30000);m.once('style.load',()=>{clearTimeout(timer);resolve();});try{m.setStyle(MAP_STYLES[baseStyle],{diff:true});}catch(error){clearTimeout(timer);reject(error);}});
  if(seq!==state.map.styleRequestSeq)return;state.map.loaded=true;window.__contextStylePerformance.samples.push({from:fromStyle,to:style,durationMs:performance.now()-transitionStarted,warm,baseStyleUnchanged:false});
  m.jumpTo({center:camera.center,zoom:camera.zoom,bearing:camera.bearing,pitch:state.map.viewMode==='buildings'?Math.max(45,camera.pitch):camera.pitch});
  applyMapViewMode(state.map.viewMode,false);applyMapLanguageWhenReady(m);$('map-loading').classList.add('hidden');
 }).catch(error=>{window.__contextStylePerformance.samples.push({to:style,durationMs:null,error:String(error)});console.error('Map style transition failed',error);$('map-loading').classList.add('hidden');notify('Map style could not be applied: '+error.message);});return mapStyleTransition;
}
function applyMapViewMode(mode,save=true){
 const transitionStarted=performance.now();
 const m=state.map.instance;if(!['default','globe'].includes(mode))mode='default';
 const previous=state.map.viewMode;if(m&&previous!=='buildings'&&mode==='buildings')state.map.pre3dPitch=m.getPitch();
 state.map.viewMode=mode;state.map.globe=mode==='globe';if(save){LOCAL.setItem('context.mapViewMode',mode);}
 if(m){try{m.setProjection({type:state.map.globe?'globe':'mercator'});}catch{try{m.setProjection(state.map.globe?'globe':'mercator');}catch{}}
  if(m.getLayer('context-3d-buildings'))m.removeLayer('context-3d-buildings');const pitch=mode==='globe'?0:(state.map.pre3dPitch??0);if(Math.abs(m.getPitch()-pitch)>0.5)m.jumpTo({pitch});m.triggerRepaint();
 }
 const select=$('map-orientation');if(select)select.value=mode;
 if(window.__contextStylePerformance)window.__contextStylePerformance.samples.push({type:'projection',mode,durationMs:performance.now()-transitionStarted});
 state.map.threeDBuildingsStatus=mode==='buildings'?'3D building extrusion enabled where source data exists.':'3D buildings disabled.';
}
function setMapViewMode(mode){applyMapViewMode(mode,true);notify(mode==='buildings'?'3D Buildings view enabled.':mode==='globe'?'Globe projection enabled.':'Default map orientation enabled.');}
function setMapOverlay(overlay){
 if(!['none','terrain','bathymetry'].includes(overlay))overlay='none';
 state.map.terrain=overlay==='terrain';state.map.bathymetry=overlay==='bathymetry';
 LOCAL.setItem('context.mapOverlay',overlay);LOCAL.setItem('context.satelliteImagery',JSON.stringify(state.map.satellite));LOCAL.setItem('context.terrain',JSON.stringify(state.map.terrain));LOCAL.setItem('context.bathymetry',JSON.stringify(state.map.bathymetry));
 const select=$('map-overlay');if(select)select.value=overlay;const map=state.map.instance;if(mapStyleReady(map))addRasterOverlays();
 notify(overlay==='none'?'Map overlays disabled.':overlay==='terrain'?'Terrain shading overlay enabled.':'GEBCO depth/elevation overlay enabled.');
}
const INFRA_GLYPHS={airports:'✈',seaports:'⚓','power-plants':'⚡',substations:'▦',renewables:'☼',pipelines:'◆','oil-facilities':'▤','fuel-stations':'⛽','submarine-cables':'≋','cable-landings':'⚓','fibre-networks':'⌁','internet-exchanges':'⇄','data-centres':'▣','telecom-sites':'⌖','ports-airports':'✈','ports-seaports':'⚓','ports-border-crossings':'⇄','ports-spaceports':'🚀','energy-wind':'✦','energy-solar':'☼','energy-hydro':'≈','energy-bioenergy':'♻','energy-geothermal':'♨','energy-marine':'≋','energy-oil':'▤','energy-gas':'◉','energy-coal':'◆','energy-nuclear':'☢','energy-refineries':'⚗','energy-substations':'▦','energy-lng-terminals':'◈','energy-storage-facilities':'▣','comms-data-centres':'▣'};
function mapIconSizeExpression(){return ['interpolate',['linear'],['zoom'],1,.72,3,.88,6,1.08,10,1.32,15,1.55];}
function mapClusterIconSizeExpression(){return ['interpolate',['linear'],['zoom'],1,.36,8,.40,16,.44];}
// MapLibre rejects ['*', zoomCurve, k]: a zoom curve must stay top level, so scale its outputs.
function scaleZoomCurve(curve,factor){return curve.map((value,index)=>index>3&&index%2===0?Number((value*factor).toFixed(4)):value);}
let spaceportRocketIconPromise=null;
function registerSpaceportRocketIcon(){
 const m=state.map.instance;if(!m)return Promise.resolve(false);
 const id='ctx-spaceport-rocket';if(m.hasImage(id))return Promise.resolve(true);
 if(spaceportRocketIconPromise)return spaceportRocketIconPromise;
 spaceportRocketIconPromise=new Promise(resolve=>{
  const image=new Image();
  image.onload=()=>{try{if(!m.hasImage(id))m.addImage(id,image,{pixelRatio:image.width/48||2});resolve(m.hasImage(id));}catch(error){console.warn('Spaceport rocket image registration failed:',error);resolve(false);}};
  image.onerror=()=>{console.warn('Spaceport rocket SVG could not be loaded; using the text-glyph fallback.');resolve(false);};
  image.src='/assets/icons/ports-spaceports.png';
 }).finally(()=>{spaceportRocketIconPromise=null;});
 return spaceportRocketIconPromise;
}
function ensureInfraGlyph(key,color){
 const m=state.map.instance;if(!mapStyleReady(m))return;
 const source='infra-'+key;
 if(key==='ports-spaceports'){
  if(!m.getSource(source))return;
  registerSpaceportRocketIcon().then(iconReady=>{
   if(!mapStyleReady(m)||!m.getSource(source))return;
   const layer=source+'-symbol',clusterIcon=source+'-cluster-icon',logoLayer=source+'-entity-logo',point=source+'-point';
   const pointFilter=['all',['in',['geometry-type'],['literal',['Point','MultiPoint']]],['!', ['has','point_count']]];
   const iconLayout=iconReady?{'icon-image':'ctx-spaceport-rocket','icon-size':mapIconSizeExpression(),'icon-allow-overlap':true,'icon-ignore-placement':true}:{'text-field':'🚀','text-font':['Noto Sans Bold'],'text-size':['interpolate',['linear'],['zoom'],1,17,6,20,12,24,16,28],'text-allow-overlap':true,'text-ignore-placement':true};
   if(!m.getLayer(layer))m.addLayer({id:layer,type:'symbol',source,filter:pointFilter,layout:iconLayout,paint:iconReady?{}:{'text-color':'#009B68','text-halo-color':'#080b08','text-halo-width':1.2}});
   const clusterLayout=iconReady?{'icon-image':'ctx-spaceport-rocket','icon-size':mapClusterIconSizeExpression(),'icon-offset':[0,-23],'icon-allow-overlap':true,'icon-ignore-placement':true}:{'text-field':'🚀','text-font':['Noto Sans Bold'],'text-size':['interpolate',['linear'],['zoom'],1,12,8,14,16,16],'text-offset':[0,-.5],'text-allow-overlap':true,'text-ignore-placement':true};
   if(!m.getLayer(clusterIcon))m.addLayer({id:clusterIcon,type:'symbol',source,filter:['has','point_count'],layout:clusterLayout,paint:iconReady?{}:{'text-color':'#009B68','text-halo-color':'#080b08','text-halo-width':1.1}});
   if(!m.getLayer(logoLayer))m.addLayer({id:logoLayer,type:'symbol',source,filter:['all',['in',['geometry-type'],['literal',['Point','MultiPoint']]],['!', ['has','point_count']],['has','entity_logo_id']],layout:{'icon-image':['get','entity_logo_id'],'icon-size':scaleZoomCurve(mapIconSizeExpression(),.42),'icon-allow-overlap':true,'icon-ignore-placement':true,'icon-padding':1},paint:{'icon-translate':['interpolate',['linear'],['zoom'],1,['literal',[13,-13]],15,['literal',[27,-27]]]}});
   if(m.getLayer(source+'-cluster-count'))m.moveLayer(source+'-cluster-count');
   for(const id of [layer,clusterIcon,logoLayer])m.setLayoutProperty(id,'visibility',state.layerEnabled[key]?'visible':'none');
   if(m.getLayer(point))m.setLayoutProperty(point,'visibility','none');
   const oldNeutral=source+'-neutral',oldNeutralCluster=source+'-neutral-cluster';
   if(m.getLayer(oldNeutral))m.setLayoutProperty(oldNeutral,'visibility','none');
   if(m.getLayer(oldNeutralCluster))m.setLayoutProperty(oldNeutralCluster,'visibility','none');
  }).catch(error=>console.warn('Spaceport marker registration failed:',error));
  return;
 }
 const aliases={'energy-oil':'energy-oil-fields','energy-gas':'energy-gas-fields','energy-coal':'energy-coal-mines'};
 const sprite=aliases[key]||key,id='ctx-approved-'+sprite,layer=source+'-symbol';
 registerApprovedMapIcons().then(()=>{
  if(!m||!mapStyleReady(m)||!m.getSource(source))return;
  const iconAvailable=m.hasImage(id);
  if(iconAvailable){
   const standardFilter=['all',['in',['geometry-type'],['literal',['Point','MultiPoint']]],['!', ['has','point_count']]];
   if(!m.getLayer(layer))m.addLayer({id:layer,type:'symbol',source,filter:standardFilter,layout:{'icon-image':id,'icon-size':mapIconSizeExpression(),'icon-allow-overlap':true,'icon-ignore-placement':true}});
   else m.setFilter(layer,standardFilter);
   const clusterIconLayer=source+'-cluster-icon';
   if(!m.getLayer(clusterIconLayer))m.addLayer({id:clusterIconLayer,type:'symbol',source,filter:['has','point_count'],layout:{'icon-image':id,'icon-size':mapClusterIconSizeExpression(),'icon-offset':[0,-23],'icon-allow-overlap':true,'icon-ignore-placement':true}});
   if(m.getLayer(source+'-cluster-count'))m.moveLayer(source+'-cluster-count');
   m.setLayoutProperty(clusterIconLayer,'visibility',state.layerEnabled[key]?'visible':'none');
   m.setLayoutProperty(layer,'visibility',state.layerEnabled[key]?'visible':'none');
   const point=source+'-point';if(m.getLayer(point))m.setLayoutProperty(point,'visibility','none');
  }
 }).catch(error=>console.warn('Infrastructure catalogue icon registration failed',key,error));
}

function infrastructureLineColorExpression(key){
 if(key!=='energy-pipelines')return state.layerColors[key]||'#c8a64b';
 const status=['downcase',['to-string',['coalesce',['get','asset_status'],['get','operational_status'],['get','pipeline_status'],['get','pipeline:status'],['get','status'],['get','operational'],'']]];
 return ['case',
  ['in',status,['literal',['operational','operating','active','in_service','in service','in operation','functional','open','yes','true','1']]],'#36bd73',
  ['any',['in',status,['literal',['damaged','out_of_service','out of service','not_in_service','not in service','temporarily_inactive','temporarily inactive','temporarily_out_of_service','temporarily out of service','decommissioned','disused','abandoned','under_construction','under construction','construction','inactive','offline','closed','proposed','planned','cancelled','shelved','mothballed','retired','no','false','0']]],['==',['get','disused'],'yes'],['==',['get','abandoned'],'yes'],['==',['get','construction'],'yes'],['==',['get','disused:man_made'],'pipeline'],['==',['get','abandoned:man_made'],'pipeline'],['==',['get','construction:man_made'],'pipeline']],'#ed9b42',
  '#a7aa9e'
 ];
}
// MapLibre clustered sources keep Point features only, so lines and areas get their own
// unclustered source. Areas also add one representative point for their icon and count.
function infrastructurePointData(fc){
 const features=[];
 for(const f of fc?.features||[]){
  const type=f.geometry?.type;
  if(type==='Point'){features.push(f);continue;}
  if(type!=='Polygon'&&type!=='MultiPolygon')continue;
  const rings=type==='Polygon'?[f.geometry.coordinates[0]]:f.geometry.coordinates.map(p=>p[0]);
  let best=null,bestArea=-1;
  for(const ring of rings){
   let w=Infinity,s=Infinity,e=-Infinity,n=-Infinity;
   for(const [x,y] of ring||[]){w=Math.min(w,x);e=Math.max(e,x);s=Math.min(s,y);n=Math.max(n,y);}
   const area=(e-w)*(n-s);if(Number.isFinite(area)&&area>bestArea){bestArea=area;best=[(w+e)/2,(s+n)/2];}
  }
  if(best)features.push({type:'Feature',properties:{...f.properties,source_geometry_type:type},geometry:{type:'Point',coordinates:best}});
 }
 return{type:'FeatureCollection',features};
}
function infrastructureShapeData(fc){return{type:'FeatureCollection',features:(fc?.features||[]).filter(f=>f.geometry&&f.geometry.type!=='Point')};}
function ensureInfrastructureInteractionHandlers(map){
 if(!map||map.__contextInfrastructureInteractionsBound)return;map.__contextInfrastructureInteractionsBound=true;
 const interactiveLayers=()=>((map.getStyle()?.layers)||[]).filter(layer=>String(layer.id).startsWith('infra-')&&map.getLayoutProperty(layer.id,'visibility')!=='none').map(layer=>layer.id);
 const restoreCursor=()=>{if(map.getCanvas())map.getCanvas().style.cursor=state.map.mode==='radius'?'crosshair':'grab';};
 map.on('mousemove',event=>{try{const layers=interactiveLayers();const hits=layers.length?map.queryRenderedFeatures(event.point,{layers}):[];map.getCanvas().style.cursor=hits.length?'pointer':(state.map.mode==='radius'?'crosshair':'grab');}catch{restoreCursor();}});
 map.on('mouseleave',restoreCursor);
}
function addInfrastructureLayers(key,fc,replace=true){
 const m=state.map.instance;if(!mapStyleReady(m))return;state.infrastructure[key]=fc;
 const sourceId=`infra-${key}`,color=state.layerColors[key]||defaultLayerColors[key]||'#c8a64b',ringColor=ICON_RING_COLORS[key]||defaultLayerColors[key]||color,opacity=Number(state.layerOpacity[key]??.85);
 if(m.getSource(sourceId)){if(replace)m.getSource(sourceId).setData(infrastructurePointData(fc));}
 else m.addSource(sourceId,{type:'geojson',data:infrastructurePointData(fc),cluster:true,clusterRadius:54,clusterMaxZoom:8});
 const shapeId=`${sourceId}-shapes`;
 if(m.getSource(shapeId)){if(replace)m.getSource(shapeId).setData(infrastructureShapeData(fc));}
 else m.addSource(shapeId,{type:'geojson',data:infrastructureShapeData(fc)});
 const lineId=`${sourceId}-line`,pointId=`${sourceId}-point`,fillId=`${sourceId}-fill`,clusterId=`${sourceId}-clusters`,clusterCountId=`${sourceId}-cluster-count`;
 if(!m.getLayer(lineId))m.addLayer({id:lineId,type:'line',source:shapeId,filter:['in',['geometry-type'],['literal',['LineString','MultiLineString']]],paint:{'line-color':infrastructureLineColorExpression(key),'line-opacity':opacity,'line-width':['interpolate',['linear'],['zoom'],1,1.6,2,2.2,6,3.1,10,4.6,16,6.5]}});
 else{m.setPaintProperty(lineId,'line-color',infrastructureLineColorExpression(key));m.setPaintProperty(lineId,'line-opacity',opacity);}
 if(!m.getLayer(fillId))m.addLayer({id:fillId,type:'fill',source:shapeId,filter:['in',['geometry-type'],['literal',['Polygon','MultiPolygon']]],paint:{'fill-color':color,'fill-opacity':opacity*.28,'fill-outline-color':color}});
 else{m.setPaintProperty(fillId,'fill-color',color);m.setPaintProperty(fillId,'fill-opacity',opacity*.28);}
 if(!m.getLayer(pointId))m.addLayer({id:pointId,type:'circle',source:sourceId,filter:['all',['in',['geometry-type'],['literal',['Point','MultiPoint']]],['!', ['has','point_count']]],paint:{'circle-radius':['interpolate',['linear'],['zoom'],4,4,12,8,16,11],'circle-color':color,'circle-stroke-color':'#10150f','circle-stroke-width':1.8,'circle-opacity':opacity}});
 if(!m.getLayer(clusterId))m.addLayer({id:clusterId,type:'circle',source:sourceId,filter:['has','point_count'],paint:{'circle-color':'#080b08','circle-opacity':0,'circle-stroke-color':ringColor,'circle-stroke-opacity':1,'circle-stroke-width':2.4,'circle-radius':['step',['get','point_count'],32,10,36,50,40,200,44]}});else m.setPaintProperty(clusterId,'circle-stroke-color',ringColor);
 if(!m.getLayer(clusterCountId))m.addLayer({id:clusterCountId,type:'symbol',source:sourceId,filter:['has','point_count'],layout:{'text-field':['to-string',['get','point_count']],'text-size':['interpolate',['linear'],['zoom'],2,10,10,12,16,14],'text-offset':[0,1.12],'text-allow-overlap':true,'text-ignore-placement':true},paint:{'text-color':'#f5f5f0','text-halo-color':'#080b08','text-halo-width':1.2}});
 const visibility=state.layerEnabled[key]?'visible':'none';for(const id of[lineId,pointId,fillId,clusterId,clusterCountId,`${sourceId}-cluster-icon`])if(m.getLayer(id))m.setLayoutProperty(id,'visibility',visibility);
 ensureInfraGlyph(key,color);
 if(key==='ports-spaceports'&&state.layerEnabled[key])resolveSpaceportMarkerLogos(fc);
 const symbolId=`${sourceId}-symbol`;if(m.getLayer(symbolId))m.setLayoutProperty(symbolId,'visibility',visibility);
 ensureInfrastructureInteractionHandlers(m);
}
function infrastructureDetailLevel(zoom=state.map.instance?.getZoom()??state.map.zoom??1){
 const z=Number(zoom)||1;
 if(z<6)return{id:'global',number:1,label:'GLOBAL OVERVIEW',description:'Global overview · cached worldwide records and global feeds; no broad live infrastructure queries.',lonStep:360,latStep:180};
 if(z<8)return{id:'regional',number:2,label:'REGIONAL DETAIL',description:'Regional detail · continent and regional OpenStreetMap tiles.',lonStep:18,latStep:12};
 return{id:'local',number:3,label:'LOCAL DETAIL',description:'Local detail · smaller high-detail OpenStreetMap tiles for the visible area.',lonStep:2.25,latStep:1.5};
}
function updateMapAcquisitionLevel(){
 const detail=infrastructureDetailLevel(),node=$('map-detail-level');window.__contextMapAcquisitionLevel=detail.id;
 if(node){node.textContent='LEVEL '+detail.number+' · '+detail.label;node.dataset.level=detail.id;node.title=detail.description;node.setAttribute('aria-label',detail.description);}
 return detail;
}
function infrastructureTileFor(center){
 const detail=infrastructureDetailLevel(),lonStep=detail.lonStep,latStep=detail.latStep;
 const west=Math.floor((center.lon+180)/lonStep)*lonStep-180,south=Math.floor((center.lat+90)/latStep)*latStep-90;
 return {west,south,east:Math.min(180,west+lonStep),north:Math.min(85,south+latStep),detail_level:detail.id};
}
function mergeInfrastructureTile(key,tileKey,fc){
 state.infraTileCache[key]=state.infraTileCache[key]||{};state.infraTileCache[key][tileKey]=fc;
 const byId=new Map();for(const collection of Object.values(state.infraTileCache[key]))for(const feature of (collection?.features||[])){const p=feature.properties||{},id=`${p.osm_type||''}:${p.osm_id||JSON.stringify(feature.geometry).slice(0,120)}`,previous=byId.get(id);if(!previous){const provenance=p.provenance||[{source:p.source||'OpenStreetMap/Overpass',osm_type:p.osm_type||'',osm_id:p.osm_id||'',source_url:p.source_url||''}];byId.set(id,{...feature,properties:{...p,source:p.source||'OpenStreetMap/Overpass',provenance,source_ids:[...new Set([...(p.source_ids||[]),p.source||'OpenStreetMap/Overpass'])]}});continue;}const oldProps=previous.properties||{},sources=[...new Set([...(oldProps.source_ids||[]),...(p.source_ids||[]),p.source||'OpenStreetMap/Overpass'])],provenance=[...(oldProps.provenance||[]),...(p.provenance||[{source:p.source||'OpenStreetMap/Overpass',osm_type:p.osm_type||'',osm_id:p.osm_id||'',source_url:p.source_url||''}])],uniqueProvenance=[...new Map(provenance.map(item=>[JSON.stringify(item),item])).values()];byId.set(id,{...previous,...feature,properties:{...oldProps,...p,source:p.source||oldProps.source||'OpenStreetMap/Overpass',source_ids:sources,provenance:uniqueProvenance}});}
 const merged={type:'FeatureCollection',features:[...byId.values()]};state.infrastructure[key]=merged;if(state.layerEnabled[key])addInfrastructureLayers(key,merged);return merged;
}
function removeDeferredInfrastructureMapLayers(){
 const map=state.map.instance;
 if(map?.isStyleLoaded()){
  const style=map.getStyle(),layers=style?.layers||[];
  for(const layer of layers){const source=String(layer.source||'');if(layer.id.startsWith('infra-')||source.startsWith('infra-')){if(map.getLayer(layer.id))map.removeLayer(layer.id);}}
  for(const sourceId of Object.keys(style?.sources||{})){if(sourceId.startsWith('infra-')&&map.getSource(sourceId))map.removeSource(sourceId);}
  for(const key of INFRA_KEYS){const imageId='ctx-infra-icon-'+key;if(map.hasImage(imageId))map.removeImage(imageId);}
 }
 state.infrastructure={};state.infraTileCache={};
}
async function preserveDeferredInfrastructureCache(){
 if(MVP_INFRASTRUCTURE_ENABLED)return{removed:0,skipped:true};
 // Keep all persistent infrastructure/geographic tile records. The core MVP only disables their display and acquisition.
 for(const key of INFRA_KEYS)state.layerEnabled[key]=false;
 persistMapSettings();
 removeDeferredInfrastructureMapLayers();
 renderLayerControls();
 renderMapLegend();
 LOCAL.setItem('context.0.7.1.infrastructure-cache-preserved','complete');
 return{removed:0,preserved:true};
}



async function restoreInfrastructureCache(){
 // Rehydrate previously deferred infrastructure caches; do not discard cached records.
 if(!MVP_INFRASTRUCTURE_ENABLED){try{await preserveDeferredInfrastructureCache();console.info('Infrastructure acquisition is disabled; existing cache records remain preserved.');}catch(error){console.error('Deferred infrastructure cache preservation failed:',error);notify('Could not preserve deferred infrastructure cache state. See diagnostics.');}await updateCacheStatus();return;}
 const records=await cacheAll(),groups={};for(const record of records){if(!String(record.key||'').startsWith('infra:')||!record.value?.geojson)continue;const parts=record.key.split(':');const key=parts[1],tileKey=parts.slice(2).join(':');if(!INFRA_KEYS.has(key))continue;(groups[key]??=[]).push({tileKey,fc:record.value.geojson,savedAt:record.savedAt||0});}
 for(const [key,rows] of Object.entries(groups)){state.infraTileCache[key]={};for(const row of rows)state.infraTileCache[key][row.tileKey]=row.fc;const byId=new Map();for(const row of rows)for(const f of row.fc.features||[]){const p=f.properties||{};byId.set(`${p.osm_type||''}:${p.osm_id||JSON.stringify(f.geometry).slice(0,120)}`,f);}state.infrastructure[key]={type:'FeatureCollection',features:[...byId.values()]};if(state.layerEnabled[key]&&state.map.loaded)addInfrastructureLayers(key,state.infrastructure[key]);}
 await updateCacheStatus();
}
function infrastructureTilesForViewport(){
 const m=state.map.instance;if(!m)return[];const detail=infrastructureDetailLevel(m.getZoom());if(detail.id==='global')return[];
 const b=m.getBounds();let west=Math.max(-180,b.getWest()),east=Math.min(180,b.getEast()),south=Math.max(-85,b.getSouth()),north=Math.min(85,b.getNorth());
 if(b.getEast()-b.getWest()>=359){west=-180;east=180;}if(east<=west){west=-180;east=180;}
 const lonStep=detail.lonStep,latStep=detail.latStep,tiles=new Map();
 const x0=Math.floor((west+180)/lonStep),x1=Math.floor((Math.min(179.999999,east)+180)/lonStep),y0=Math.floor((south+90)/latStep),y1=Math.floor((Math.min(84.999999,north)+90)/latStep);
 for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++){const tile={west:-180+x*lonStep,south:Math.max(-85,-90+y*latStep),east:Math.min(180,-180+(x+1)*lonStep),north:Math.min(85,-90+(y+1)*latStep),detail_level:detail.id};if(tile.north>tile.south&&tile.east>tile.west){const key=[tile.west,tile.south,tile.east,tile.north].map(v=>Number(v).toFixed(4)).join('_');tiles.set(key,{...tile,key});}}
 return [...tiles.values()];
}
function infrastructureTileKey(tile){
 if(tile.key)return tile.key;
 const clean=value=>Number(value).toFixed(4).replace(/\.?0+$/,'');
 return [tile.west,tile.south,tile.east,tile.north].map(clean).join('_');
}
async function _loadInfrastructureTileOnce(key,tile,force=false){
 if(GLOBAL_INFRASTRUCTURE_LOCAL_ONLY||(!MVP_INFRASTRUCTURE_ENABLED&&INFRA_KEYS.has(key)))return{ok:false,deferred:true,mode:'local-global-cache-only'};
 const tileKey=infrastructureTileKey(tile),cacheKey='infra:'+key+':'+tileKey;
 try{
  const cached=await cacheGet(cacheKey);
  if(cached?.value?.geojson){
   mergeInfrastructureTile(key,tileKey,cached.value.geojson);
   if(!force&&Date.now()-(cached.savedAt||0)<CACHE_TTL){clearInfrastructureFailure(key,tileKey);return{ok:true,cached:true,cacheBytes:cached.value.cache_bytes||new TextEncoder().encode(JSON.stringify(cached.value.geojson)).length,featureCount:cached.value.geojson.features?.length||0};}
  }
  const bbox=[tile.west,tile.south,tile.east,tile.north].map(v=>Number(v).toFixed(4)).join(',');
  const d=await getJSON('/api/infrastructure?layer='+encodeURIComponent(key)+'&bbox='+bbox);
  if(d.split_required&&Array.isArray(d.children)){
   if(!cached?.value?.geojson)await cachePut(cacheKey,{status:'split_required',children:d.children,split_reason:d.split_reason,provider:d.provider,source_bytes:d.source_bytes,geojson_bytes:0,cache_manifest:true});
   clearInfrastructureFailure(key,tileKey);
   return{ok:false,split:true,children:d.children,sourceBytes:d.source_bytes_exact===false?0:Number(d.source_bytes)||0,sourceBytesReceived:Number(d.source_bytes_received)||0,declaredBytes:Number(d.source_bytes_declared)||0,upstreamBytes:d.cache==='updated'?(Number(d.source_bytes_received??d.source_bytes)||0):0,provider:d.provider||'—',responseMs:Number(d.response_ms)||0,localResponseBytes:Number(d._contextTransportBytes)||0,reason:d.split_reason||'Oversized request'};
  }
  if(!d.geojson||!Array.isArray(d.geojson.features)){const failure=new Error(d.error||'Infrastructure response did not contain a valid FeatureCollection.');failure.details=d;failure.retryAfterSeconds=Number(d.retry_after_seconds)||0;throw failure;}
  if(d.cache==='stale'){
   mergeInfrastructureTile(key,tileKey,d.geojson);
   const staleError=new Error(d.warning||'Server returned stale data; it was displayed but not promoted to a fresh browser cache record.');
   staleError.retryAfterSeconds=d.retry_after_seconds;staleError.details=d;throw staleError;
  }
  const geojsonBytes=Number(d.geojson_bytes)||new TextEncoder().encode(JSON.stringify(d.geojson)).length;
  const cacheBytes=new TextEncoder().encode(JSON.stringify(d.geojson)).length;
  const previous=cached?.value?.geojson,changed=!previous||JSON.stringify(previous)!==JSON.stringify(d.geojson);
  mergeInfrastructureTile(key,tileKey,d.geojson);
  await cachePut(cacheKey,{...d,geojson_bytes:geojsonBytes,cache_bytes:cacheBytes,cache_change:changed?'updated':'unchanged'});
  clearInfrastructureFailure(key,tileKey);
  return{ok:true,cached:false,sourceBytes:Number(d.source_bytes)||0,sourceBytesReceived:Number(d.source_bytes_received??d.source_bytes)||0,declaredBytes:Number(d.source_bytes_declared)||0,upstreamBytes:d.cache==='updated'?Number(d.source_bytes_received??d.source_bytes)||0:0,geojsonBytes,cacheBytes,localResponseBytes:Number(d._contextTransportBytes)||0,featureCount:Number(d.feature_count??d.count)||0,provider:d.provider||'—',responseMs:Number(d.response_ms)||0,cache:d.cache||'live'};
 }catch(error){
  recordInfrastructureFailure(key,tileKey,error);console.warn('Infrastructure tile sync failed',key,tileKey,error);
  return{ok:false,error,sourceBytes:Number(error?.details?.source_bytes)||0,upstreamBytes:0,localResponseBytes:Number(error?.details?._contextTransportBytes)||0,provider:error?.details?.provider||'—'};
 }
}
const infrastructureTilePromises=new Map();
async function loadInfrastructureTile(key,tile,force=false){
 if(!MVP_INFRASTRUCTURE_ENABLED&&INFRA_KEYS.has(key))return{ok:false,deferred:true};
 const tileKey=infrastructureTileKey(tile),cacheKey='infra:'+key+':'+tileKey;
 const existing=infrastructureTilePromises.get(cacheKey);
 if(existing){
  const result=await existing;
  if(force&&result.cached)return _loadInfrastructureTileOnce(key,tile,true);
  return result;
 }
 const promise=_loadInfrastructureTileOnce(key,tile,force);
 infrastructureTilePromises.set(cacheKey,promise);
 try{return await promise;}
 finally{if(infrastructureTilePromises.get(cacheKey)===promise)infrastructureTilePromises.delete(cacheKey);}
}
async function loadInfrastructure(key,force=false,allowDisabled=false){
 if(!MVP_INFRASTRUCTURE_ENABLED&&INFRA_KEYS.has(key))return false;
 if(!state.layerEnabled[key]&&!force&&!allowDisabled)return false;
 const result=await runInfrastructurePrefetch([key]);
 return !result.failedCurrent?.some(x=>x.startsWith(key+':'));
}
function refreshInfrastructureVisibility(key){
 const map=state.map.instance,sourceId='infra-'+key,visible=!!state.layerEnabled[key];
 // isStyleLoaded() remains false while any source tile is pending. The style
 // definition is already safe to mutate once style.load has fired; gating on
 // all tile requests caused cached layers to ignore checkbox changes.
 if(map&&state.map.styleDefinitionReady){
  if(visible&&state.infrastructure[key]?.features?.length)addInfrastructureLayers(key,state.infrastructure[key]);
  for(const suffix of['line','point','fill','symbol','clusters','cluster-count','cluster-icon','neutral','neutral-cluster','entity-logo']){
   const id=sourceId+'-'+suffix;
   if(map.getLayer(id))map.setLayoutProperty(id,'visibility',visible?'visible':'none');
  }
 }
 // Keep the visibility state authoritative even when a provider response arrives late.
 if(visible)scheduleInfrastructurePrefetch([key]);
}
function renderLayerControls(){
 const host=$('map-layer-groups');if(!host)return;host.innerHTML='';
 const openState=safeParse('context.layerGroupsOpen',{});
 const saveAndRefresh=()=>{state.layerEnabled.satellite=Object.values(state.orbitalTypes).some(Boolean);persistMapSettings();LOCAL.setItem('context.aircraftFilters',JSON.stringify(state.aircraftFilters));LOCAL.setItem('context.militaryAircraftFilters',JSON.stringify(state.militaryAircraftFilters));LOCAL.setItem('context.orbitalTypes',JSON.stringify(state.orbitalTypes));renderLayerControls();renderMap();for(const key of INFRA_KEYS)refreshInfrastructureVisibility(key);refreshNavalMapLayer().catch(error=>console.warn('Naval map refresh failed:',error));};
 const makeLabel=(parent,{key,label,icon=null,checked=false,indeterminate=false,role='leaf',onChange})=>{
  const name=document.createElement('label');name.className='layer-setting-name';name.dataset.layerKey=key;name.dataset.layerRole=role;
  const check=document.createElement('input');check.type='checkbox';check.checked=!!checked;check.indeterminate=!!indeterminate;check.dataset.layerKey=key;check.dataset.layerRole=role;
  check.addEventListener('click',event=>{if(parent.tagName==='SUMMARY')event.stopPropagation();});
  check.addEventListener('change',()=>{onChange(check.checked);saveAndRefresh();});
  const glyph=document.createElement('span');glyph.className='layer-approved-icon';glyph.setAttribute('aria-hidden','true');if(key.startsWith('orbital-')&&icon==='satellite')glyph.classList.add('orbital-type-'+key.slice(8));
  const spriteId=approvedIconId(icon||key),spriteName=spriteId?.startsWith('ctx-approved-')?spriteId.slice('ctx-approved-'.length):'',spriteIndex=APPROVED_MAP_ICON_INDEX[spriteName];
  if(Number.isInteger(spriteIndex))glyph.style.backgroundPosition='-'+(spriteIndex%5)*30+'px -'+Math.floor(spriteIndex/5)*30+'px';
  else if(icon&&icon.startsWith('terrestrial-')){const uri=terrestrialIconDataUri(icon);if(uri){glyph.style.backgroundImage='url("'+uri+'")';glyph.style.backgroundPosition='center';glyph.style.backgroundSize='30px 30px';}else glyph.hidden=true;}
  else if(icon==='spacecraft'){glyph.style.backgroundImage='url("'+spacecraftIconDataUri()+'")';glyph.style.backgroundPosition='center';glyph.style.backgroundSize='30px 30px';}else if(icon==='ports-spaceports'){glyph.style.backgroundImage='url("/assets/icons/ports-spaceports.png")';glyph.style.backgroundPosition='center';glyph.style.backgroundSize='30px 30px';}else if(icon&&icon.startsWith('naval-')){glyph.style.backgroundImage='url("/assets/icons/naval/'+icon.slice(6)+'.png")';glyph.style.backgroundPosition='center';glyph.style.backgroundSize='30px 30px';glyph.style.backgroundRepeat='no-repeat';}
  else glyph.hidden=true;
  const text=document.createElement('span');text.className='layer-setting-label';text.textContent=label;
  name.append(check);if(icon)name.append(glyph);name.append(text);parent.append(name);return check;
 };
 const makeRow=(parent,options)=>{const row=document.createElement('div');row.className='layer-setting';if(options.depth)row.dataset.depth=String(options.depth);makeLabel(row,options);parent.append(row);};
 const parentState=values=>({checked:values.length>0&&values.every(Boolean),indeterminate:values.some(Boolean)&&!values.every(Boolean)});
 const makeDetails=(title,key,checked,indeterminate,onChange,icon=null,parent=host,depth=0)=>{
  const wrapper=document.createElement('div');wrapper.className='layer-group';
  const details=document.createElement('details');details.className='layer-group-disclosure';details.open=openState[title]!==undefined?!!openState[title]:true;
  details.addEventListener('toggle',()=>{const current=safeParse('context.layerGroupsOpen',{});current[title]=details.open;LOCAL.setItem('context.layerGroupsOpen',JSON.stringify(current));});
  const summary=document.createElement('summary');summary.textContent=title;details.append(summary);
  const parentRow=document.createElement('div');parentRow.className='layer-setting layer-group-parent-control';if(depth)parentRow.dataset.depth=String(depth);
  makeLabel(parentRow,{key,label:'All '+title,icon,checked,indeterminate,role:'parent',onChange:onChange||(()=>{})});
  wrapper.append(parentRow,details);parent.append(wrapper);return details;
 };
 const dataCentre=document.createElement('div');dataCentre.className='layer-group layer-group-standalone';
 makeRow(dataCentre,{key:'comms-data-centres',label:'Data Centres',icon:'comms-data-centres',checked:!!state.layerEnabled['comms-data-centres'],onChange:value=>{state.layerEnabled['comms-data-centres']=value;}});host.append(dataCentre);
 const conflict=document.createElement('div');conflict.className='layer-group layer-group-standalone';
 makeRow(conflict,{key:'conflict-event',label:'Conflict Records',icon:'conflict-event',checked:!!state.layerEnabled['conflict-event'],onChange:value=>{state.layerEnabled['conflict-event']=value;if(value&&!state.loaded.conflicts)loadConflicts();}});host.append(conflict);
 const navalKeys=NAVAL_LAYER_KEYS.map(key=>'naval-'+key),navalState=parentState(navalKeys.map(key=>!!state.layerEnabled[key]));
 const naval=makeDetails('Naval Assets','naval-assets',navalState.checked,navalState.indeterminate,value=>{for(const key of navalKeys)state.layerEnabled[key]=value;},'naval-strike-group');
 for(const group of NAVAL_GROUPS){const keys=group.items.map(item=>'naval-'+item.key),groupState=parentState(keys.map(key=>!!state.layerEnabled[key])),sub=makeDetails(group.label,'naval-group-'+group.key,groupState.checked,groupState.indeterminate,value=>{for(const key of keys)state.layerEnabled[key]=value;},null,naval,1);for(const item of group.items)makeRow(sub,{key:'naval-'+item.key,label:item.label,icon:'naval-'+item.icon,depth:1,checked:!!state.layerEnabled['naval-'+item.key],onChange:value=>{state.layerEnabled['naval-'+item.key]=value;}});}
 const navalNote=document.createElement('div');navalNote.className='small-status';navalNote.textContent='Historical or delayed source-verified positions only. The built-in catalogue contains historical identity records and no current positions.';naval.append(navalNote);host.append(naval.parentElement);
 const energyKeys=INFRA_GROUPS[0].groups.flatMap(group=>group.keys),energyState=parentState(energyKeys.map(key=>!!state.layerEnabled[key]));
 const energy=makeDetails('Energy Infrastructure','energy-infrastructure',energyState.checked,energyState.indeterminate,value=>{for(const key of energyKeys)state.layerEnabled[key]=value;},'energy-substations');
 for(const group of INFRA_GROUPS[0].groups){const subState=parentState(group.keys.map(key=>!!state.layerEnabled[key])),sub=makeDetails(group.title,'energy-'+group.title.toLowerCase().replace(/[^a-z0-9]+/g,'-'),subState.checked,subState.indeterminate,value=>{for(const key of group.keys)state.layerEnabled[key]=value;},null,energy,1);for(const key of group.keys)makeRow(sub,{key,label:INFRA_LABELS[key]||key,icon:key,depth:1,checked:!!state.layerEnabled[key],onChange:value=>{state.layerEnabled[key]=value;}});}
 const terrestrialState=parentState(TERRESTRIAL_KEYS.map(key=>!!state.layerEnabled[key])),terrestrial=makeDetails('Terrestrial Events','terrestrial-events',terrestrialState.checked,terrestrialState.indeterminate,value=>{for(const key of TERRESTRIAL_KEYS)state.layerEnabled[key]=value;},'event-manmade');
 for(const layer of TERRESTRIAL_LAYERS){const row=document.createElement('div');row.className='layer-setting';makeLabel(row,{key:layer.key,label:layer.label,icon:layer.icon,checked:!!state.layerEnabled[layer.key],onChange:value=>{state.layerEnabled[layer.key]=value;}});const opacity=document.createElement('input');opacity.type='range';opacity.min='0.15';opacity.max='1';opacity.step='0.05';opacity.value=state.layerOpacity[layer.key]??0.9;opacity.className='layer-opacity';opacity.title='Opacity for '+layer.label;opacity.addEventListener('input',()=>{state.layerOpacity[layer.key]=Number(opacity.value);persistMapSettings();renderMap();});if(layer.key==='temperature-extremes'){const coldGlyph=document.createElement('span');coldGlyph.className='layer-approved-icon';coldGlyph.setAttribute('aria-hidden','true');const coldIndex=APPROVED_MAP_ICON_INDEX['event-temperature-cold'];if(Number.isInteger(coldIndex))coldGlyph.style.backgroundPosition='-'+(coldIndex%5)*30+'px -'+Math.floor(coldIndex/5)*30+'px';row.append(coldGlyph);}row.append(opacity);terrestrial.append(row);}
 const satelliteKeys=['communications','weather','navigation','science','military','other'],orbitalValues=['stations','spacecraft',...satelliteKeys].map(key=>!!state.orbitalTypes[key]),orbitalState=parentState(orbitalValues);
 const orbital=makeDetails('Orbital Objects','orbital-objects',orbitalState.checked,orbitalState.indeterminate,value=>{for(const key of Object.keys(state.orbitalTypes))state.orbitalTypes[key]=value;state.layerEnabled.satellite=value;},'satellite');
 makeRow(orbital,{key:'orbital-stations',label:'Space Stations',icon:'space-station',checked:!!state.orbitalTypes.stations,onChange:value=>{state.orbitalTypes.stations=value;state.layerEnabled.satellite=Object.values(state.orbitalTypes).some(Boolean);}});
 makeRow(orbital,{key:'orbital-spacecraft',label:'Spacecraft',icon:'spacecraft',checked:!!state.orbitalTypes.spacecraft,onChange:value=>{state.orbitalTypes.spacecraft=value;state.layerEnabled.satellite=Object.values(state.orbitalTypes).some(Boolean);}});
 const satelliteState=parentState(satelliteKeys.map(key=>!!state.orbitalTypes[key])),satellites=makeDetails('Satellites','orbital-satellites',satelliteState.checked,satelliteState.indeterminate,value=>{for(const key of satelliteKeys)state.orbitalTypes[key]=value;state.layerEnabled.satellite=Object.values(state.orbitalTypes).some(Boolean);},'satellite',orbital,1);
 for(const [key,label] of SATELLITE_TYPE_ROWS)makeRow(satellites,{key:'orbital-'+key,label,icon:({communications:'satellite-communications',weather:'satellite-weather',navigation:'satellite-navigation',science:'satellite-science',military:'satellite-military',other:'satellite-unknown'})[key]||'satellite',depth:1,checked:!!state.orbitalTypes[key],onChange:value=>{state.orbitalTypes[key]=value;state.layerEnabled.satellite=Object.values(state.orbitalTypes).some(Boolean);}});
 const portGroups=INFRA_GROUPS[1].groups,portKeys=portGroups.flatMap(group=>group.keys),portState=parentState(portKeys.map(key=>!!state.layerEnabled[key])),ports=makeDetails('Ports','ports',portState.checked,portState.indeterminate,value=>{for(const key of portKeys)state.layerEnabled[key]=value;},'ports-seaports');
 for(const group of portGroups){const key=group.keys[0];makeRow(ports,{key,label:group.title,icon:key,depth:1,checked:!!state.layerEnabled[key],onChange:value=>{state.layerEnabled[key]=value;}});}
 const activeCount=(state.layerEnabled['comms-data-centres']?1:0)+(state.layerEnabled['conflict-event']?1:0)+NAVAL_LAYER_KEYS.filter(key=>state.layerEnabled['naval-'+key]).length+TERRESTRIAL_KEYS.filter(key=>state.layerEnabled[key]).length+orbitalValues.filter(Boolean).length+[...INFRA_KEYS].filter(key=>state.layerEnabled[key]).length;
 $('enabled-layers').textContent=activeCount+' ACTIVE';
 let pinBar=$('asset-pin-filter');if(!pinBar){pinBar=document.createElement('div');pinBar.id='asset-pin-filter';pinBar.className='asset-pin-filter';$('map-layer-groups').after(pinBar);}
 pinBar.innerHTML=`<label><input type="checkbox" id="only-pinned-assets" ${state.onlyPinned?'checked':''}> SHOW ONLY PINNED AIRCRAFT / SPACE OBJECTS</label><button type="button" id="clear-unpinned-assets" class="btn subtle small">CLEAR UNPINNED</button><button type="button" id="clear-all-asset-pins" class="btn subtle small">CLEAR ALL PINS (${state.pinnedAssets.length})</button>`;
 $('only-pinned-assets').addEventListener('change',event=>{state.onlyPinned=event.target.checked;LOCAL.setItem('context.onlyPinned',JSON.stringify(state.onlyPinned));renderMap();});
 $('clear-unpinned-assets').addEventListener('click',()=>{state.onlyPinned=true;LOCAL.setItem('context.onlyPinned','true');const toggle=$('only-pinned-assets');if(toggle)toggle.checked=true;renderMap();notify('Unpinned aircraft and space objects hidden; pinned objects retained.');});
 $('clear-all-asset-pins').addEventListener('click',()=>{state.pinnedAssets=[];state.pinnedAssetData={};LOCAL.setItem('context.pinnedAssets','[]');LOCAL.setItem('context.pinnedAssetData','{}');renderMap();renderLayerControls();});
}

function renderEventTabs(){const host=$('event-tabs');if(!host)return;const config={'conflict-event':'Conflict events',earthquake:'Earthquakes','weather-alert':'Weather alerts','natural-event':'Natural events',aircraft:'Aircraft',satellite:'Space objects'};const visible=state.eventTabs.filter(t=>t.visible);host.innerHTML='';for(const t of visible){const b=document.createElement('button');b.className=`event-tab ${state.activeEventTab===t.key?'active':''}`;b.draggable=true;b.dataset.tab=t.key;b.dataset.sortId=t.key;b.innerHTML=`<span class="drag-handle" title="Drag to reorder; use arrow keys while focused" aria-label="Reorder tab" role="button" tabindex="0">⠿</span><span>${escapeHTML(config[t.key]||t.key)}</span>`;b.addEventListener('click',()=>{if(host.dataset.suppressClick==='1'){host.dataset.suppressClick='0';return;}state.activeEventTab=t.key;renderEventTabs();renderEventStream();});host.appendChild(b);}renderEventTabManager();installSortable(host,'.event-tab','.drag-handle','context.eventTabs',()=>{const keys=[...host.querySelectorAll('.event-tab')].map(x=>x.dataset.tab);const shown=keys.map(k=>({key:k,visible:true}));const hidden=state.eventTabs.filter(x=>!x.visible);state.eventTabs=[...shown,...hidden];LOCAL.setItem('context.eventTabs',JSON.stringify(state.eventTabs));});}
function renderEventTabManager(){const host=$('event-tab-manager');if(!host)return;const names={'conflict-event':'Conflict events',earthquake:'Earthquakes','weather-alert':'Weather alerts','natural-event':'Natural events',aircraft:'Aircraft',satellite:'Space objects'};host.innerHTML='<b>SHOW DASHBOARD TABS</b>'+state.eventTabs.map(t=>`<label><input type="checkbox" data-tab-visible="${t.key}" ${t.visible?'checked':''}>${names[t.key]}</label>`).join('');host.querySelectorAll('[data-tab-visible]').forEach(c=>c.addEventListener('change',()=>{const t=state.eventTabs.find(x=>x.key===c.dataset.tabVisible);t.visible=c.checked;if(!t.visible&&state.activeEventTab===t.key)state.activeEventTab=state.eventTabs.find(x=>x.visible)?.key||'earthquake';LOCAL.setItem('context.eventTabs',JSON.stringify(state.eventTabs));renderEventTabs();renderEventStream();}));}
function eventRecordTime(item){const raw=item?.published_at||item?.publication_date||item?.effective||item?.sent||item?.time||item?.date||item?.event_date||'';if(typeof raw==='number'&&Number.isFinite(raw))return raw<1e12?raw*1000:raw;const numeric=Number(raw);if(/^\d{10,13}$/.test(String(raw))&&Number.isFinite(numeric))return numeric<1e12?numeric*1000:numeric;const parsed=Date.parse(raw);return Number.isFinite(parsed)?parsed:0;}
function conflictRecordKey(item){return String(item.id||item.event_id||item.uid||[item.country,item.date,item.event_type,item.place,item.actor1,item.actor2].filter(Boolean).join('|'));}
function trackNewConflictRecords(items){const key='context.seenConflictRecords.v1',previous=LOCAL.getItem(key),current=(items||[]).map(conflictRecordKey).filter(Boolean);if(previous!==null){const seen=new Set(safeParse(key,[])),fresh=(items||[]).filter(item=>!seen.has(conflictRecordKey(item)));if(fresh.length){const newest=fresh.slice().sort((a,b)=>eventRecordTime(b)-eventRecordTime(a))[0];notify(fresh.length===1?'New conflict record: '+eventTitle(newest):fresh.length+' new conflict records published.');}}LOCAL.setItem(key,JSON.stringify([...new Set([...safeParse(key,[]),...current])].slice(-5000)));}
function conflictLocation(item){return String(item.country||item.location?.country||item.location||item.place||'Location unavailable').trim()||'Location unavailable';}
function makeEventRecordButton(item,kind){const b=document.createElement('button');b.type='button';b.className='event-record';const title=document.createElement('b');title.textContent=eventTitle(item);const meta=document.createElement('small');meta.textContent=kind==='earthquake'?String(item.place||'Location unavailable')+' · '+safeDate(item.time):kind==='conflict-event'?String(item.country||'')+' · '+String(item.place||'')+' · '+String(item.date||'Date unavailable')+' · '+String(item.code_status||'Candidate'):kind==='weather-alert'?String(item.area||'')+' · '+String(item.severity||'')+' · '+safeDate(item.effective||item.sent):String(item.category||'Natural event')+' · '+safeDate(item.time);b.append(title,meta);b.addEventListener('click',()=>{if(Number.isFinite(Number(item.lat))&&Number.isFinite(Number(item.lon)))state.map.instance?.easeTo({center:[Number(item.lon),Number(item.lat)],duration:650});openEventReport(item);});return b;}
function renderConflictRecords(){const host=$('stream-conflicts');if(!host)return;host.replaceChildren();const mode=$('conflict-group-mode')?.value||'none',locationQuery=String($('conflict-location-filter')?.value||'').trim().toLowerCase(),type=$('conflict-type-filter')?.value||'all',days=Number($('conflict-time-filter')?.value||365),cutoff=Date.now()-days*86400000;const items=(state.feeds['conflict-event']||[]).filter(item=>{const stamp=eventRecordTime(item);if(!stamp||stamp<cutoff)return false;const location=conflictLocation(item).toLowerCase();if(locationQuery&&!location.includes(locationQuery))return false;if(type!=='all'&&String(item.event_type||'').toLowerCase()!==type.toLowerCase())return false;return true;}).sort((a,b)=>eventRecordTime(b)-eventRecordTime(a));const meta=$('conflict-filter-meta');if(meta)meta.textContent=items.length+' matching records · '+(type==='all'?'All conflict types':type)+' · Previous '+days+' days · Newest first';if(!items.length){host.innerHTML='<div class="empty-state">No conflict records match the selected location, event type and time window.</div>';return;}const appendRows=(target,rows)=>rows.forEach(item=>target.append(makeEventRecordButton(item,'conflict-event')));if(mode==='location'){const groups=new Map();for(const item of items){const key=conflictLocation(item);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(item);}for(const [location,rows] of [...groups.entries()].sort((a,b)=>eventRecordTime(b[1][0])-eventRecordTime(a[1][0]))){const group=document.createElement('section');group.className='conflict-location-group';const heading=document.createElement('div');heading.className='conflict-location-heading';heading.textContent=location+' · '+rows.length;group.append(heading);appendRows(group,rows);host.append(group);}}else appendRows(host,items.slice(0,250));}
function eventRecordLocation(item,kind){const raw=item?.place||item?.area||item?.country||item?.location?.name||item?.location?.country||(typeof item?.location==='string'?item.location:'');return String(raw||item?.title||'Location unavailable').trim();}
function renderEventsWorkspace(){
 const host=$('events-unified-stream');if(!host)return;host.replaceChildren();
 const group=$('events-group-filter')?.value||'all',category=$('events-category-filter')?.value||'all',locationQuery=String($('events-location-filter')?.value||'').trim().toLowerCase(),days=Number($('events-time-filter')?.value||7),cutoff=Date.now()-days*86400000,rows=[];
 const kinds=group==='terrestrial'?['earthquake','natural-event']:group==='conflicts'?['conflict-event']:group==='weather'?['weather-alert']:['earthquake','natural-event','weather-alert','conflict-event'];
 for(const kind of kinds)for(const item of state.feeds[kind]||[]){
  const timestamp=eventRecordTime(item);if(!timestamp||timestamp<cutoff)continue;
  let eventCategory=kind==='conflict-event'?'conflicts':kind==='weather-alert'?'weather-alerts':terrestrialEventLayer({...item,kind})||(kind==='earthquake'?'earthquakes':'manmade');
  if(kind!=='conflict-event'&&kind!=='weather-alert'&&category!=='all'&&category!==eventCategory)continue;
  if(locationQuery&&!eventRecordLocation(item,kind).toLowerCase().includes(locationQuery))continue;
  rows.push({kind,item,timestamp,eventCategory});
 }
 rows.sort((a,b)=>b.timestamp-a.timestamp);
 const groupLabel={all:'All Events',terrestrial:'Terrestrial Events',conflicts:'Conflict Records',weather:'Weather Alerts'}[group]||'All Events';
 const meta=$('events-feed-meta');if(meta)meta.textContent=rows.length+' records · '+groupLabel+(category!=='all'&&group!=='conflicts'&&group!=='weather'?' · '+(TERRESTRIAL_LABELS[category]||category):'')+(locationQuery?' · Location: '+locationQuery:'')+' · Previous '+days+' days · Newest first';
 if(!rows.length){host.innerHTML='<div class="empty-state">No records match this report group, event type, location and time window. Source coverage and update frequency vary.</div>';return;}
 for(const row of rows.slice(0,500))host.append(makeEventRecordButton(row.item,row.kind));
}
function renderEventStream(){const panels=[{key:'earthquake',host:'stream-earthquakes',count:'count-earthquakes',name:'Earthquakes'},{key:'natural-event',host:'stream-natural',count:'count-natural',name:'Natural events'},{key:'weather-alert',host:'stream-weather',count:'count-weather',name:'Global weather alerts'}];const conflicts=state.feeds['conflict-event']||[];if($('count-conflicts'))$('count-conflicts').textContent=fmt(conflicts.length);renderConflictRecords();for(const cfg of panels){const host=$(cfg.host);if(!host)continue;const items=(state.feeds[cfg.key]||[]).slice().sort((a,b)=>eventRecordTime(b)-eventRecordTime(a)),count=$(cfg.count);if(count)count.textContent=fmt(items.length);host.replaceChildren();if(!items.length){host.innerHTML='<div class="empty-state">No '+escapeHTML(cfg.name.toLowerCase())+' are currently available. The source may still be loading or may have returned no records.</div>';continue;}for(const item of items.slice(0,80))host.append(makeEventRecordButton(item,cfg.key));}renderEventsWorkspace();}

function setupMapTabs(){/* Dashboard event categories are independent movable widgets. */for(const id of ['events-group-filter','events-category-filter','events-location-filter','events-time-filter','conflict-group-mode','conflict-location-filter','conflict-type-filter','conflict-time-filter'])$(id)?.addEventListener('input',()=>{renderEventsWorkspace();renderConflictRecords();});}
function installSortable(container, selector, handleSelector, storageKey, onSorted) {
  if (!container) return;
  const prepare = () => container.querySelectorAll(selector).forEach((item, i) => {
    item.dataset.sortId = item.dataset.sortId || item.dataset.tab || item.dataset.panelId || item.dataset.metricId || String(i);
    item.removeAttribute('draggable');
  });
  prepare();
  if (container.dataset.sortableInstalled === '1') return;
  container.dataset.sortableInstalled = '1';
  let active = null;
  const isHorizontal = () => container.classList.contains('event-tabs') || container.classList.contains('sortable-metrics');
  const saveOrder = () => {
    const order = [...container.querySelectorAll(selector)].map(item => item.dataset.tab || item.dataset.panelId || item.dataset.metricId || item.dataset.sortId);
    LOCAL.setItem(storageKey, JSON.stringify(order));
    if (typeof onSorted === 'function') onSorted();
  };
  const reorderRelativeTo = (item, target, x, y) => {
    if (!target || target === item || target.parentElement !== container) return;
    const rect = target.getBoundingClientRect();
    let after;
    if (isHorizontal()) after = x > rect.left + rect.width / 2;
    else if (Math.abs(y - (rect.top + rect.height / 2)) < rect.height * 0.28) after = x > rect.left + rect.width / 2;
    else after = y > rect.top + rect.height / 2;
    if (after && item.previousElementSibling === target) return;
    if (!after && item.nextElementSibling === target) return;
    if (after) container.insertBefore(item, target.nextElementSibling);
    else container.insertBefore(item, target);
  };
  container.addEventListener('pointerdown', event => {
    const handle = event.target.closest(handleSelector);
    if (!handle || event.button !== 0 || active) return;
    const item = handle.closest(selector);
    if (!item || item.parentElement !== container) return;
    event.preventDefault();
    active = { item, handle, pointerId: event.pointerId, startX: event.clientX, startY: event.clientY, moved: false };
    item.classList.add('dragging', 'pointer-sort-dragging');
    try { handle.setPointerCapture(event.pointerId); } catch {}
  });
  document.addEventListener('pointermove', event => {
    if (!active || event.pointerId !== active.pointerId) return;
    if (!active.moved && Math.hypot(event.clientX - active.startX, event.clientY - active.startY) < 4) return;
    active.moved = true;
    const under = document.elementFromPoint(event.clientX, event.clientY);
    const target = under?.closest(selector);
    reorderRelativeTo(active.item, target, event.clientX, event.clientY);
  }, { passive: true });
  const finish = event => {
    if (!active || (event && event.pointerId !== active.pointerId)) return;
    const completed = active;
    completed.item.classList.remove('dragging', 'pointer-sort-dragging');
    if (completed.moved) {
      container.dataset.suppressClick = '1';
      saveOrder();
      window.setTimeout(() => { container.dataset.suppressClick = '0'; }, 260);
    }
    try { completed.handle.releasePointerCapture(completed.pointerId); } catch {}
    active = null;
  };
  document.addEventListener('pointerup', finish);
  document.addEventListener('pointercancel', finish);
  container.addEventListener('keydown', event => {
    const handle = event.target.closest(handleSelector);
    if (!handle || !['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key)) return;
    const item = handle.closest(selector);
    if (!item) return;
    const siblings = [...container.querySelectorAll(selector)];
    const idx = siblings.indexOf(item);
    let target = null;
    if (event.key === 'Home') target = siblings[0];
    else if (event.key === 'End') target = siblings[siblings.length - 1];
    else if (['ArrowLeft','ArrowUp'].includes(event.key)) target = siblings[Math.max(0, idx - 1)];
    else target = siblings[Math.min(siblings.length - 1, idx + 1)];
    if (target && target !== item) {
      event.preventDefault();
      if (['ArrowLeft','ArrowUp','Home'].includes(event.key)) container.insertBefore(item, target);
      else container.insertBefore(item, target.nextElementSibling);
      saveOrder();
      handle.focus();
    }
  });
}

function bytesMB(value){return(Number(value||0)/1048576).toFixed(2)+' MB';}
function renderCacheLayerBreakdown(perLayer){
 const host=$('cache-sync-layer-breakdown');if(!host)return;
 const rows=Object.entries(perLayer).sort((a,b)=>b[1].cacheBytes-a[1].cacheBytes);
 if(!rows.length){host.textContent='No infrastructure layer payloads are cached yet.';return;}
 host.innerHTML='<table><thead><tr><th>Layer</th><th>Cached payload estimate</th><th>Upstream source size</th><th>Features</th><th>Tile records</th></tr></thead><tbody>'+
 rows.map(([key,v])=>'<tr><td>'+escapeHTML(LAYER_LABELS[key]||key)+'</td><td>'+bytesMB(v.cacheBytes)+'</td><td>'+(v.sourceBytes?bytesMB(v.sourceBytes):'—')+'</td><td>'+fmt(v.features)+'</td><td>'+fmt(v.tiles)+'</td></tr>').join('')+
 '</tbody></table><div class="small-status">Cached payload is a serialized JSON estimate, not physical IndexedDB allocation. Upstream size is the sum of measured provider response bodies.</div>';
}
function renderSyncLayerBreakdown(stats){
 const host=$('cache-sync-run-breakdown');if(!host)return;
 const rows=Object.entries(stats||{}).sort((a,b)=>b[1].upstreamBytes-a[1].upstreamBytes);
 if(!rows.length){host.textContent='No infrastructure layers selected. Enable the layers you need in Map Controls.';return;}
 host.innerHTML='<table><thead><tr><th>Layer</th><th>Cached estimate</th><th>Downloaded this run</th><th>Declared response</th><th>Processed GeoJSON</th><th>Features</th><th>Tiles</th><th>Provider/status</th></tr></thead><tbody>'+
 rows.map(([key,v])=>'<tr><td>'+escapeHTML(LAYER_LABELS[key]||key)+'</td><td>'+bytesMB(v.cachedBytes)+'</td><td>'+bytesMB(v.upstreamBytes)+'</td><td>'+bytesMB(v.declaredBytes)+'</td><td>'+bytesMB(v.geojsonBytes)+'</td><td>'+fmt(v.features)+'</td><td>'+fmt(v.done)+'/'+fmt(v.queued)+'</td><td>'+escapeHTML((v.provider||'Measuring')+(v.split?' · '+v.split+' split':'')+(v.failed?' · '+v.failed+' failed':''))+'</td></tr>').join('')+
 '</tbody></table><div class="small-status">Downloaded = measured upstream response bytes fetched in this run. Processed = serialized GeoJSON bytes. Cached = serialized cache payload estimate.</div>';
}
let globalCacheStatusSnapshot=null,globalCacheStatusFetchedAt=0,globalCacheStatusPending=null;
async function readGlobalCacheStatus(){
 if(globalCacheStatusSnapshot&&Date.now()-globalCacheStatusFetchedAt<30000)return globalCacheStatusSnapshot;
 if(globalCacheStatusPending)return globalCacheStatusPending;
 globalCacheStatusPending=(async()=>{try{globalCacheStatusSnapshot=await getJSON('/api/global-data/status');globalCacheStatusFetchedAt=Date.now();return globalCacheStatusSnapshot;}catch(error){console.warn('Global SQLite cache status unavailable:',error);return null;}finally{globalCacheStatusPending=null;}})();
 return globalCacheStatusPending;
}
async function updateCacheStatus(){
 const globalStatus=await readGlobalCacheStatus(),globalRecordCount=Number(globalStatus?.record_count)||0,globalDbBytes=Number(globalStatus?.database_bytes)||0,globalByLayer=globalStatus?.records_by_layer||{};
 const records=await getCacheRowsSnapshot(),infra=records.filter(x=>String(x.key||'').startsWith('infra:')&&x.value?.geojson),tiles=records.filter(x=>String(x.key||'').startsWith('maptile:')&&x.value?.bytes);
 const featureCount=infra.reduce((n,x)=>n+(x.value.geojson.features?.length||0),0);
 const infraBytes=infra.reduce((n,x)=>n+(Number(x.value.cache_bytes)||new TextEncoder().encode(JSON.stringify(x.value.geojson)).length),0);
 const tileBytes=tiles.reduce((n,x)=>n+(x.value.byteLength||x.value.bytes?.byteLength||0),0),totalBytes=infraBytes+tileBytes+globalDbBytes;
 const visibleTiles=infrastructureTilesForViewport(),tileKeys=new Set(visibleTiles.map(t=>t.key)),failed=safeParse('context.cacheSyncFailedTasks',[]);
 const a=$('cache-infra-status');if(a)a.textContent=(infra.length?infra.length+' cached geographic tile/layer sets':'No cached infrastructure tiles yet')+' · Global SQLite '+fmt(globalRecordCount)+' records';
 const b=$('cache-record-count');if(b)b.textContent=infra.length+' browser sets · '+fmt(featureCount)+' browser features · '+fmt(globalRecordCount)+' SQLite records';
 const c=$('cache-last-sync');if(c){const saved=Number(LOCAL.getItem('context.cacheLastSync')||0);c.textContent=saved?new Date(saved).toLocaleString():'Not yet synced';}
 const perLayer={},coverage={};
 for(const row of infra){
  const parts=String(row.key).split(':'),key=parts[1]||'other',tile=parts.slice(2).join(':');
  const cacheBytes=Number(row.value.cache_bytes)||new TextEncoder().encode(JSON.stringify(row.value.geojson)).length;
  const sourceBytes=Number(row.value.source_bytes)||0,geojsonBytes=Number(row.value.geojson_bytes)||new TextEncoder().encode(JSON.stringify(row.value.geojson)).length;
  perLayer[key]??={cacheBytes:0,sourceBytes:0,geojsonBytes:0,features:0,tiles:0};
  perLayer[key].cacheBytes+=cacheBytes;perLayer[key].sourceBytes+=sourceBytes;perLayer[key].geojsonBytes+=geojsonBytes;
  perLayer[key].features+=row.value.geojson.features?.length||0;perLayer[key].tiles++;
  if(tileKeys.has(tile)){coverage[key]??=new Set();coverage[key].add(tile);}
 }
 renderCacheLayerBreakdown(perLayer);
 const d=$('cache-detail');if(d){
  const label=Object.entries(perLayer).map(([k,v])=>(LAYER_LABELS[k]||k)+': '+fmt(v.features)+' browser-cache features · '+bytesMB(v.cacheBytes)).join(' · ');
  const sqliteLabel=Object.entries(globalByLayer).map(([k,n])=>(LAYER_LABELS[k]||k)+': '+fmt(n)+' SQLite').join(' · ');
  const viewport=visibleTiles.length?Object.entries(coverage).map(([k,set])=>(LAYER_LABELS[k]||k)+' '+set.size+'/'+visibleTiles.length+' visible tiles').join(' · '):'Map viewport unavailable';
  const eventCounts='Events: '+Object.entries(state.feeds).map(([k,v])=>(LAYER_LABELS[k]||k)+' '+v.length).join(' · ');
  d.textContent=(infra.length?infra.length+' browser infrastructure tile/layer sets · '+fmt(featureCount)+' browser features · '+label+'.':'No browser infrastructure tile records are stored.')+' Global SQLite: '+fmt(globalRecordCount)+' records ('+(sqliteLabel||'no layer records')+') · '+bytesMB(globalDbBytes)+' database file. '+(globalStatus?.bulk_download_started?'Global acquisition has been recorded as started.':'No global bulk acquisition has been started.')+' Visible-map browser-cache coverage: '+(viewport||'0 cached tiles for the current view')+'. '+tiles.length+' cached map resources ('+bytesMB(tileBytes)+'). '+eventCounts+'.';
 }
 const set=(id,value)=>{const el=$(id);if(el)el.textContent=value;};
 set('cache-size-total',bytesMB(totalBytes)+' measured browser + SQLite cache payload');
 set('cache-size-infra',bytesMB(infraBytes+globalDbBytes)+' · '+infra.length+' browser sets · '+fmt(featureCount)+' browser features · '+fmt(globalRecordCount)+' SQLite records');
 const uniqueInfraTiles=new Set(infra.map(x=>String(x.key).split(':').slice(2).join(':'))).size;set('cache-size-tiles',uniqueInfraTiles+' infrastructure tiles · '+tiles.length+' cached map resources');
 const categoryKeys=new Set([...Object.keys(perLayer),...Object.keys(globalByLayer)]);
 set('cache-feature-categories',[...categoryKeys].map(k=>(LAYER_LABELS[k]||k)+': browser '+fmt(perLayer[k]?.features||0)+' · SQLite '+fmt(globalByLayer[k]||0)).join(' · ')||'No cached features yet');
 const datasetStorage={};
 for(const row of infra){const key=String(row.key).split(':')[1]||'other';datasetStorage[key]=(datasetStorage[key]||0)+(Number(row.value.cache_bytes)||new TextEncoder().encode(JSON.stringify(row.value.geojson)).length);}
 for(const row of tiles){const key=row.value.provider||'overlay';datasetStorage[key]=(datasetStorage[key]||0)+(row.value.byteLength||row.value.bytes?.byteLength||0);}
 if(globalDbBytes)datasetStorage['Global SQLite database']=globalDbBytes;
 set('cache-storage-by-dataset',Object.entries(datasetStorage).map(([k,n])=>(LAYER_LABELS[k]||MAP_TILE_CACHE_POLICY[k]?.label||k)+': '+bytesMB(n)).join(' · ')||'No geographic cache records yet');
 set('cache-size-overlays',bytesMB(tileBytes)+' · '+tiles.length+' basemap / vector / glyph / terrain resources');
 set('cache-last-sync-data',LOCAL.getItem('context.cacheLastSync')?new Date(Number(LOCAL.getItem('context.cacheLastSync'))).toLocaleString():'Not yet synced');
 set('cache-last-attempt',LOCAL.getItem('context.cacheLastAttempt')?new Date(Number(LOCAL.getItem('context.cacheLastAttempt'))).toLocaleString():'Not yet attempted');
 set('cache-failed-count',failed.length+' failed or incomplete tile/layer checks');
 const details=safeParse('context.cacheSyncFailureDetails',{}),failText=failed.length?failed.slice(0,250).map(x=>{const split=x.indexOf(':');const key=x.slice(0,split),tile=x.slice(split+1),value=details[x];if(typeof value==='string')return key+' · '+tile+' · '+value;if(!value)return key+' · '+tile+' · No error detail recorded';const providerDetails=(value.providerErrors||[]).map(p=>(p.provider||'provider')+(p.status?' HTTP '+p.status:'')+(p.error?': '+p.error:'')+(p.excerpt?' ['+p.excerpt+']':'')).join(' | ');const detail=[value.message,value.provider?'provider '+value.provider:null,value.httpStatus?'HTTP '+value.httpStatus:null,value.contentType?'type '+value.contentType:null,Number.isFinite(value.receivedBytes)?'received '+fmt(value.receivedBytes)+' B':null,value.declaredBytes?'declared '+fmt(value.declaredBytes)+' B':null,value.responseMs?fmt(value.responseMs)+' ms':null,value.retryAfterSeconds?'retry after '+fmt(value.retryAfterSeconds)+'s':null,value.excerpt,providerDetails].filter(Boolean).join(' · ');return key+' · '+tile+' · '+detail;}).join('\\n'):'No failed or incomplete checks are recorded.';
 const failList=$('cache-failed-list');if(failList)failList.textContent=failText;const failListData=$('cache-failed-list-data');if(failListData)failListData.textContent=failText;
 try{const estimate=await navigator.storage?.estimate?.();if(estimate)set('cache-origin-usage',bytesMB(estimate.usage)+' used of '+(estimate.quota/1048576).toFixed(0)+' MB estimated origin quota');}catch{}
}
function updateSyncProgress(done,total,stage,startedAt,detail,stats){
 const pct=total?Math.min(100,Math.round(done/total*100)):0,elapsed=(Date.now()-startedAt)/1000;
 const upstream=Object.values(stats||{}).reduce((n,x)=>n+x.upstreamBytes,0),processed=Object.values(stats||{}).reduce((n,x)=>n+x.geojsonBytes,0),declared=Object.values(stats||{}).reduce((n,x)=>n+x.declaredBytes,0);
 const remainingByLayer=Object.values(stats||{}).filter(x=>x.queued>x.done);
 let remainingBytes=0,unknown=false;
 for(const row of remainingByLayer){
  const avg=row.historyAverage||(row.success?row.sourceBytes/row.success:0);
  if(avg>0)remainingBytes+=(row.queued-row.done)*avg;else unknown=true;
 }
 const rate=elapsed>=5?upstream/elapsed:0;
 const fill=$('cache-sync-fill'),percent=$('cache-sync-percent'),stageEl=$('cache-sync-stage'),detailEl=$('cache-sync-detail'),eta=$('cache-sync-eta');
 if(fill)fill.style.width=pct+'%';if(percent)percent.textContent=pct+'%';if(stageEl)stageEl.textContent=stage;if(detailEl)detailEl.textContent=(detail||done+' of '+total+' tile/layer checks completed')+' · '+bytesMB(upstream)+' upstream received · '+bytesMB(processed)+' GeoJSON processed'+(declared?' · '+bytesMB(declared)+' provider-declared response bytes':'');
 if(eta){
  if(!remainingByLayer.length)eta.textContent='No remaining tasks';
  else if(unknown||elapsed<5||upstream===0||rate<=0)eta.textContent='Measuring size and throughput; remaining size is not yet known';
  else eta.textContent=bytesMB(remainingBytes)+' estimated remaining · about '+Math.max(1,Math.ceil(remainingBytes/rate/60))+' min at measured throughput';
 }
 renderSyncLayerBreakdown(stats||{});
}
function infrastructureFeatureIntersectsViewport(feature,bbox){
 const geometry=feature?.geometry;if(!geometry)return false;const points=[];
 const walk=value=>{
  if(Array.isArray(value)){
   if(value.length>=2&&Number.isFinite(Number(value[0]))&&Number.isFinite(Number(value[1]))){points.push([Number(value[0]),Number(value[1])]);return;}
   for(const child of value)walk(child);
  }else if(value&&typeof value==='object'&&Array.isArray(value.geometries)){for(const child of value.geometries)walk(child.coordinates||child);}
 };
 walk(geometry.coordinates||geometry);
 if(!points.length)return false;
 const lons=points.map(point=>point[0]),lats=points.map(point=>point[1]);
 const minLon=Math.min(...lons),maxLon=Math.max(...lons),minLat=Math.min(...lats),maxLat=Math.max(...lats);
 const [west,south,east,north]=bbox;
 const longitudeOverlap=west<=east?(maxLon>=west&&minLon<=east):(maxLon>=west||minLon<=east);
 return longitudeOverlap&&maxLat>=south&&minLat<=north;
}
function mergeViewportInfrastructureFeatures(previousFeatures,newFeatures,bbox){
 // Cache identity is independent of the current viewport. Never discard a feature
 // merely because the user zoomed or panned away from it; MapLibre clips rendering.
 const byId=new Map();
 for(const feature of [...(previousFeatures||[]),...(newFeatures||[])]){
  if(!feature||feature.type!=='Feature'||!feature.geometry)continue;
  const p=feature.properties||{},id=p.osm_type&&p.osm_id?String(p.osm_type)+':'+String(p.osm_id):String(p.id||JSON.stringify(feature.geometry));
  byId.set(id,feature);
 }
 return [...byId.values()];
}
async function loadLocalGlobalCacheViewport(requestedLayers){
 const active=[...new Set((requestedLayers||[]).filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key]))];
 const map=state.map.instance;
 if(!map)return{total:active.length,checked:0,success:0,failed:[],failedCurrent:[],deferred:true,mode:'local-global-cache-only',message:'Map is not initialised; no external acquisition was attempted.'};
 if(!active.length){await updateCacheStatus();return{total:0,checked:0,success:0,failed:[],failedCurrent:[],deferred:true,mode:'local-global-cache-only',message:'No infrastructure layers are enabled.'};}
 const bounds=map.getBounds();
 const rawWest=bounds.getWest(),rawEast=bounds.getEast();
 const normalizeLongitude=value=>((value+180)%360+360)%360-180;
 let west=normalizeLongitude(rawWest),east=normalizeLongitude(rawEast),south=Math.max(-90,bounds.getSouth()),north=Math.min(90,bounds.getNorth());
 if(rawEast-rawWest>=359){west=-180;east=180;}
 const bbox=[west,south,east,north].map(value=>Number(value).toFixed(6)).join(',');
 const startedAt=Date.now();
 let result={layers:{}};
 try{
  result=await getJSON('/api/global-data/features?layers='+encodeURIComponent(active.join(','))+'&bbox='+encodeURIComponent(bbox)+'&limit=20000');
 }catch(error){
  console.warn('Local SQLite global-cache query unavailable; retaining browser cache records.',error);
 }
 // Rehydrate previously acquired geographic tile records from the existing
 // IndexedDB profile. The SQLite global database may intentionally be empty
 // until a separately approved global acquisition is performed.
 const browserRows=await cacheAll();cacheRowsSnapshot=browserRows;cacheRowsSnapshotAt=Date.now();
 const stats={},truncated=[],emptyLayers=[],retainedLegacy=[];
 let records=0,loaded=0,browserCacheFeatures=0,sqliteFeatures=0;
 for(const key of active){
  const cached=result.layers?.[key]||{features:[],layer_record_count:0};
  const browserFeatures=browserRows
   .filter(row=>String(row.key||'').startsWith('infra:'+key+':')&&row.value?.geojson?.type==='FeatureCollection'&&Array.isArray(row.value.geojson.features))
   .flatMap(row=>row.value.geojson.features);
  const previous=state.infrastructure[key],previousFeatures=previous?.features||[];
  const mergedFeatures=mergeViewportInfrastructureFeatures(previousFeatures,[...browserFeatures,...(cached.features||[])],[west,south,east,north]);
  if(Number(cached.layer_record_count)===0&&browserFeatures.length)retainedLegacy.push(key);
  if(!mergedFeatures.length)emptyLayers.push(key);
  state.infrastructure[key]={type:'FeatureCollection',features:mergedFeatures};
  const geojson=state.infrastructure[key],featureCount=geojson.features.length;
  records+=featureCount;loaded++;browserCacheFeatures+=browserFeatures.length;sqliteFeatures+=cached.features?.length||0;
  if(cached.truncated)truncated.push(key);
  stats[key]={queued:1,done:1,success:1,failed:0,split:0,upstreamBytes:0,sourceBytes:0,declaredBytes:0,geojsonBytes:new TextEncoder().encode(JSON.stringify(geojson)).length,localResponseBytes:0,cacheBytes:0,cachedBytes:0,features:featureCount,provider:'Local SQLite + existing browser cache',historyAverage:0};
  if(state.layerEnabled[key]&&state.map.loaded)addInfrastructureLayers(key,geojson);
 }
 const emptyLabels=emptyLayers.map(key=>LAYER_LABELS[key]||key);
 const detail=records+' locally cached features retained across '+loaded+' selected layers ('+browserCacheFeatures+' read from existing browser tile cache; '+sqliteFeatures+' from global SQLite). Features are retained across pan/zoom; the map clips them visually. No external geographic provider was contacted.'+
  (retainedLegacy.length?' Global SQLite has no records for '+retainedLegacy.map(key=>LAYER_LABELS[key]||key).join(', ')+', so preserved browser cache records were used.':'')+
  (emptyLabels.length?' No local records are available yet for '+emptyLabels.join(', ')+'.':'')+
  (truncated.length?' Global SQLite viewport result limit reached for: '+truncated.join(', ')+'. Zoom in for a narrower query.':'');
 updateSyncProgress(loaded,active.length,'Restoring persistent local infrastructure cache',startedAt,detail,stats);
 if($('cache-sync-eta'))$('cache-sync-eta').textContent=truncated.length?'Some local results are capped; zoom in':'Local cache read complete · no download';
 await updateCacheStatus();
 return{total:active.length,checked:loaded,success:loaded,failed:[],failedCurrent:[],tiles:0,categories:active.length,retained:retainedLegacy.length,cooldown:0,records,truncated,browserCacheFeatures,sqliteFeatures,emptyLayers,mode:'local-global-cache-only'};
}

async function runInfrastructurePrefetchOnce(requestedLayers){
 const localCacheResult=await loadLocalGlobalCacheViewport(requestedLayers);
 const detail=updateMapAcquisitionLevel();
 if(GLOBAL_INFRASTRUCTURE_LOCAL_ONLY)return localCacheResult;
 if(!MVP_INFRASTRUCTURE_ENABLED)return{total:0,checked:0,success:0,failed:[],failedCurrent:[],tiles:0,categories:0,retained:0,cooldown:0,deferred:true,detail_level:detail.id};
 if(detail.id==='global'){
  await updateCacheStatus();
  return{...localCacheResult,total:0,checked:0,tiles:0,detail_level:'global',deferred:true,mode:'global-overview-cache-only',message:'Level 1 global overview uses existing worldwide feeds and locally cached infrastructure. Broad global Overpass requests are not started; zoom to a region for Level 2 acquisition.'};
 }
 const active=[...new Set((requestedLayers||[]).filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key]))];
 const tiles=infrastructureTilesForViewport(),records=cacheRowsSnapshot||await cacheAll(),recordMap=new Map(records.filter(x=>String(x.key||'').startsWith('infra:')).map(x=>[x.key,x]));
 const startedAt=Date.now();LOCAL.setItem('context.cacheLastAttempt',String(startedAt));
 const stats={},history={},retryState=safeParse('context.cacheSyncRetryState',{}),tasks=[];
 for(const key of active){
  stats[key]={queued:0,done:0,success:0,failed:0,split:0,upstreamBytes:0,sourceBytes:0,declaredBytes:0,geojsonBytes:0,localResponseBytes:0,cacheBytes:0,cachedBytes:0,features:0,provider:'Measuring',historyAverage:0};
 }
 for(const row of records){
  if(!String(row.key||'').startsWith('infra:')||!row.value?.geojson)continue;
  const key=String(row.key).split(':')[1];if(!stats[key])continue;
  stats[key].cachedBytes+=Number(row.value.cache_bytes)||new TextEncoder().encode(JSON.stringify(row.value.geojson)).length;
  if(Number(row.value.source_bytes)>0){history[key]??={bytes:0,count:0};history[key].bytes+=Number(row.value.source_bytes);history[key].count++;}
 }
 for(const key of active)if(history[key]?.count)stats[key].historyAverage=history[key].bytes/history[key].count;
 let retained=0,cooldown=0;
 function enqueueTile(key,tile){
  const tileKey=infrastructureTileKey(tile),cacheKey='infra:'+key+':'+tileKey,row=recordMap.get(cacheKey);
  if(row?.value?.geojson&&(Date.now()-(row.savedAt||0)<CACHE_TTL)){retained++;return;}
  if(Array.isArray(row?.value?.children)&&row.value.children.length){
   for(const child of row.value.children)enqueueTile(key,{...child,key:infrastructureTileKey(child)});
   return;
  }
  const retry=retryState[key+':'+tileKey];
  if(retry&&Number(retry.nextRetryAt)>Date.now()){cooldown++;return;}
  tasks.push({key,tile:{...tile,key:tileKey},tileKey});stats[key].queued++;
 }
 for(const key of active)for(const tile of tiles)enqueueTile(key,tile);
 if(tasks.length>48){const detail='Current viewport and layer selection would queue '+tasks.length+' Overpass tile requests. The safe per-run limit is 48. Zoom in to a smaller area or synchronise fewer layers at a time; no provider requests were sent.';updateSyncProgress(0,tasks.length,'Viewport too broad for safe synchronisation',startedAt,detail,stats);if($('cache-sync-eta'))$('cache-sync-eta').textContent='Zoom in or reduce selected layers';await updateCacheStatus();notify(detail);return{total:tasks.length,checked:0,success:retained,failed:[],failedCurrent:[],tiles:tiles.length,categories:active.length,retained,cooldown,viewportTooBroad:true,requiredTasks:tasks.length,maxTasks:48};}
 const progress=$('cache-sync-progress');if(progress)progress.hidden=false;
 if(!active.length){
  updateSyncProgress(0,0,'No infrastructure layers selected',startedAt,'Enable only the infrastructure layers you need in Map Controls. No Overpass requests were sent.',{});
  if($('cache-sync-eta'))$('cache-sync-eta').textContent='No layers selected';
  await updateCacheStatus();return{total:0,checked:0,success:0,failed:safeParse('context.cacheSyncFailedTasks',[]),failedCurrent:[],tiles:tiles.length,categories:0,retained:0,cooldown:0};
 }
 if(!tasks.length){
  const stage=cooldown?'Provider cooldown — incomplete checks deferred':'Geographic cache is current';
  const detail=retained+' cached tile/layer checks retained · '+cooldown+' checks waiting for provider cooldown.';
  updateSyncProgress(0,0,stage,startedAt,detail,stats);
  if($('cache-sync-eta'))$('cache-sync-eta').textContent=cooldown?'Retry after the recorded cooldown':'No work required';
  await updateCacheStatus();return{total:active.length*tiles.length,checked:0,success:retained,failed:safeParse('context.cacheSyncFailedTasks',[]),failedCurrent:[],tiles:tiles.length,categories:active.length,retained,cooldown};
 }
 let total=tasks.length,done=0,success=0,cursor=0;const queue=tasks.slice(),failed=[],attemptedKeys=new Set();
 updateSyncProgress(0,total,'Preparing selected-layer synchronisation',startedAt,retained+' cached checks retained · '+cooldown+' checks deferred · '+total+' requests queued across '+active.length+' enabled layers.',stats);
 const workers=Array.from({length:1},async()=>{
  while(cursor<queue.length){
   const task=queue[cursor++],key=task.key,tile=task.tile,tileKey=task.tileKey,id=key+':'+tileKey;
   if(!state.layerEnabled[key]){done++;stats[key].done++;attemptedKeys.add(id);updateSyncProgress(done,total,'Layer disabled',startedAt,'Skipped '+id+' because the layer was disabled during synchronisation.',stats);continue;}
   const result=await loadInfrastructureTile(key,tile,false);done++;stats[key].done++;attemptedKeys.add(id);
   if(result.split){
    delete retryState[id];stats[key].split++;stats[key].sourceBytes+=result.sourceBytes||0;stats[key].declaredBytes+=result.declaredBytes||0;stats[key].upstreamBytes+=result.upstreamBytes||0;stats[key].localResponseBytes+=result.localResponseBytes||0;stats[key].provider=result.provider||stats[key].provider;
    const children=[];
    for(const child of result.children){const childTile={...child,key:infrastructureTileKey(child)};const before=tasks.length;enqueueTile(key,childTile);if(tasks.length>before){const added=tasks.slice(before);children.push(...added);queue.push(...added);total+=added.length;}}
    const parentKey='infra:'+key+':'+tileKey;recordMap.set(parentKey,{key:parentKey,value:{children:result.children},savedAt:Date.now()});
   }else if(result.ok){
    success++;stats[key].success++;stats[key].sourceBytes+=result.sourceBytes||0;stats[key].declaredBytes+=result.declaredBytes||0;stats[key].upstreamBytes+=result.upstreamBytes||0;stats[key].geojsonBytes+=result.geojsonBytes||0;stats[key].localResponseBytes+=result.localResponseBytes||0;stats[key].cacheBytes+=result.cacheBytes||0;stats[key].cachedBytes+=result.cacheBytes||0;stats[key].features+=result.featureCount||0;stats[key].provider=result.provider||stats[key].provider;delete retryState[id];
    const ck='infra:'+key+':'+tileKey,record=await cacheGet(ck);if(record)recordMap.set(ck,record);
   }else{
    stats[key].failed++;failed.push(id);
    retryState[id]=cacheSyncRetryState[id]||{...(retryState[id]||{}),retryAfterSeconds:result.error?.retryAfterSeconds||0};
   }
   updateSyncProgress(done,total,'Synchronising '+(LAYER_LABELS[key]||key),startedAt,done+' of '+total+' checks completed · '+success+' successful · '+failed.length+' failed · '+retained+' cached · '+cooldown+' deferred.',stats);
  }
 });
 await Promise.all(workers);
 const previousFailed=safeParse('context.cacheSyncFailedTasks',[]),failedNow=[...previousFailed.filter(x=>!attemptedKeys.has(x)&&!recordMap.has('infra:'+x)),...failed];
 LOCAL.setItem('context.cacheSyncFailedTasks',JSON.stringify([...new Set(failedNow)]));
 LOCAL.setItem('context.cacheSyncRetryState',JSON.stringify(retryState));
 if(success)LOCAL.setItem('context.cacheLastSync',String(Date.now()));
 LOCAL.setItem('context.cacheSyncLastResult',JSON.stringify({completedAt:Date.now(),total,checked:done,success:success+retained,retained,failed:failedNow.length,tiles:tiles.length,categories:active.length,upstreamBytes:Object.values(stats).reduce((n,x)=>n+x.upstreamBytes,0)}));
 await updateCacheStatus();
 updateSyncProgress(done,total,failedNow.length?'Synchronisation completed with errors':'Synchronisation complete',startedAt,success+' tiles downloaded or validated · '+retained+' cached checks retained · '+cooldown+' deferred · '+failedNow.length+' failed/incomplete checks remain.',stats);
 if($('cache-sync-eta'))$('cache-sync-eta').textContent=failedNow.length?'Retry only incomplete checks after the recorded cooldown.':'Complete';
 return{total,checked:done,success:success+retained,failed:failedNow,failedCurrent:failed,tiles:tiles.length,categories:active.length,retained,cooldown,stats};
}
let infrastructureSyncPromise=null;
const pendingInfrastructureLayers=new Set();
async function runInfrastructurePrefetch(requestedLayers=null){
 if(!MVP_INFRASTRUCTURE_ENABLED){const tiles=infrastructureTilesForViewport();updateSyncProgress(0,0,'Infrastructure deferred in core MVP',Date.now(),'Infrastructure layers are retained but inactive. No Overpass requests were sent.',{});if($('cache-sync-eta'))$('cache-sync-eta').textContent='Deferred until core MVP acceptance';await updateCacheStatus();return{total:0,checked:0,success:0,failed:[],failedCurrent:[],tiles:tiles.length,categories:0,retained:0,cooldown:0,deferred:true};}
 const requested=requestedLayers===null?[...INFRA_KEYS].filter(key=>state.layerEnabled[key]):requestedLayers.filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key]);
 if(infrastructureSyncPromise){requested.forEach(key=>pendingInfrastructureLayers.add(key));return infrastructureSyncPromise;}
 infrastructureSyncPromise=(async()=>{
  let layers=requested,result=null;
  do{
   result=await runInfrastructurePrefetchOnce(layers);
   layers=[...pendingInfrastructureLayers].filter(key=>state.layerEnabled[key]);pendingInfrastructureLayers.clear();
  }while(layers.length);
  return result;
 })().finally(()=>{infrastructureSyncPromise=null;});
 return infrastructureSyncPromise;
}

let infraMoveTimer=null,infrastructureSyncTimer=null;let conflictRefreshTimer=null;
function scheduleConflictRefresh(){if(conflictRefreshTimer)clearInterval(conflictRefreshTimer);conflictRefreshTimer=setInterval(()=>{if(state.loaded.conflicts)loadConflicts(true);},900000);}
function scheduleInfrastructurePrefetch(layers=null){
 if(!MVP_INFRASTRUCTURE_ENABLED)return;
 const selected=layers===null?[...INFRA_KEYS].filter(key=>state.layerEnabled[key]):layers.filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key]);
 selected.forEach(key=>pendingInfrastructureLayers.add(key));
 if(infraMoveTimer)clearTimeout(infraMoveTimer);
 infraMoveTimer=setTimeout(()=>{
  const queued=[...pendingInfrastructureLayers];pendingInfrastructureLayers.clear();
  if(queued.length)runInfrastructurePrefetch(queued).catch(error=>console.warn('Scheduled infrastructure sync failed',error));
 },280);
}
function scheduleInfrastructureSync(){
 if(infrastructureSyncTimer)clearTimeout(infrastructureSyncTimer);
 infrastructureSyncTimer=null;
 if(!MVP_INFRASTRUCTURE_ENABLED)return;
 infrastructureSyncTimer=setTimeout(async()=>{
  if(GLOBAL_INFRASTRUCTURE_LOCAL_ONLY){
   try{const result=await postJSON('/api/global-data/preflight',{});renderGlobalDataPreflight(result);console.info('Daily global-data metadata freshness check completed; no geometry or bulk acquisition was started.');}
   catch(error){console.warn('Daily metadata freshness check unavailable; no bulk acquisition was attempted.',error);}
  }else{
   try{await runInfrastructurePrefetch();}catch(error){console.warn('Scheduled geographic cache check failed',error);}
  }
  scheduleInfrastructureSync();
 },24*60*60*1000);
}
function setMapDataTask(mapKey,taskId,active,failed=false){
 window.__contextMapDataTasks||={situation:new Set(),empire:new Set()};
 window.__contextMapDataFailures||={situation:new Set(),empire:new Set()};
 window.__contextMapDataTasks[mapKey]||=new Set();
 window.__contextMapDataFailures[mapKey]||=new Set();
 const taskGroup=String(taskId).replace(/-\d+$/,'');
 if(active){window.__contextMapDataTasks[mapKey].add(taskId);window.__contextMapDataFailures[mapKey].delete(taskGroup);}
 else{window.__contextMapDataTasks[mapKey].delete(taskId);if(failed)window.__contextMapDataFailures[mapKey].add(taskGroup);}
 window.__contextRefreshMapDataIndicator?.[mapKey]?.();
}
function installMapDataIndicator(map,elementId,label){
 const host=$(elementId);if(!host||!map)return;
 const mapKey=elementId.includes('empire')?'empire':'situation';
 window.__contextMapDataTasks||={situation:new Set(),empire:new Set()};
 window.__contextMapDataFailures||={situation:new Set(),empire:new Set()};
 window.__contextRefreshMapDataIndicator||={};
 const ring=host.querySelector('.map-data-ring'),caption=host.querySelector('.map-data-label');
 const known=new Set(),active=new Set(),failed=new Set();
 let lastState='loading';
 const render=(terminal=false)=>{
  const sources=map.getStyle()?.sources||{};
  for(const id of Object.keys(sources))known.add(id);
  const externalCount=window.__contextMapDataTasks[mapKey]?.size||0;
  const externalFailures=window.__contextMapDataFailures[mapKey]?.size||0;
  let loaded=0;
  for(const id of known){if(!active.has(id)&&!failed.has(id)){try{if(map.isSourceLoaded(id))loaded++;}catch{}}}
  const total=known.size,indeterminate=externalCount>0||!total;
  let state=active.size||externalCount?'loading':failed.size||externalFailures?'partial':terminal&&total?'complete':lastState==='complete'?'complete':'loading';
  let percent=indeterminate?0:total?Math.round(100*loaded/total):0;
  if(state==='complete')percent=100;
  else if(state==='loading'&&!indeterminate&&percent>=100)percent=99;
  host.hidden=false;host.dataset.state=state;host.dataset.mode=indeterminate?'indeterminate':'determinate';
  if(ring)ring.style.setProperty('--progress',percent+'%');
  const pendingText=externalCount?' · '+externalCount+' historical request(s) pending':'';
  const failedCount=failed.size+externalFailures;
  const failedText=failedCount?' · '+failedCount+' task(s) unavailable':'';
  if(caption)caption.textContent=state==='complete'?label+' loaded':state==='partial'?label+' partially loaded · '+failedCount+' task(s) unavailable':label+' loading'+(indeterminate?pendingText:total?' · '+loaded+'/'+total+' map sources loaded ('+percent+'%)':'')+failedText;
  host.setAttribute('aria-label',state==='complete'?label+' loaded':state==='partial'?label+' partially loaded; '+failedCount+' tasks unavailable':label+' loading');
  if(indeterminate)host.removeAttribute('aria-valuenow');else host.setAttribute('aria-valuenow',String(percent));
  host.setAttribute('aria-valuemin','0');host.setAttribute('aria-valuemax','100');host.setAttribute('aria-valuetext',caption?.textContent||label+' loading');
  lastState=state;
 };
 const refresh=()=>{const externalCount=window.__contextMapDataTasks[mapKey]?.size||0;let loaded=false;try{loaded=typeof map.loaded==='function'&&map.loaded();}catch{}render(!active.size&&!externalCount&&loaded);};
 window.__contextRefreshMapDataIndicator[mapKey]=refresh;
 // A style replacement changes the source inventory. Discard the previous
 // style's source IDs and failures so progress is measured against the new map.
 map.on('style.load',()=>{known.clear();active.clear();failed.clear();for(const id of Object.keys(map.getStyle()?.sources||{}))known.add(id);render(false);});
 map.on('sourcedataloading',event=>{
  if(!event?.sourceId)return;
  known.add(event.sourceId);active.add(event.sourceId);failed.delete(event.sourceId);render(false);
 });
 map.on('sourcedata',event=>{
  if(event?.sourceId&&event.isSourceLoaded){active.delete(event.sourceId);failed.delete(event.sourceId);}
  render(false);
 });
 map.on('error',event=>{
  if(event?.sourceId){known.add(event.sourceId);active.delete(event.sourceId);failed.add(event.sourceId);render(false);}
 });
 map.on('idle',()=>{active.clear();render(true);});
 map.on('styledata',()=>render(false));
 map.on('remove',()=>{host.hidden=true;delete window.__contextRefreshMapDataIndicator[mapKey];});
 render(false);
 return{refresh,state:()=>lastState};
}
function initMap(){installPersistentMapTileCache();if(!window.WebGLRenderingContext||(typeof maplibregl.supported==='function'&&!maplibregl.supported())){$('map-loading').classList.remove('hidden');$('map-loading').textContent='Map rendering is unavailable: this browser could not create a supported WebGL 2 context. Check Edge graphics acceleration and GPU availability.';return;}const storedStyle=LOCAL.getItem('context.mapStyle')||'liberty';const style=MAP_STYLES[storedStyle]?storedStyle:'dark';state.map.style=style;window.__contextStylePerformance?.visited?.add(style);state.map.language=LOCAL.getItem('context.mapLanguage')||'local';$('map-style').value=style;$('map-language').value=state.map.language;$('map-overlay').value=state.map.terrain?'terrain':state.map.bathymetry?'bathymetry':'none';$('map-orientation').value=state.map.viewMode;const styleDefinition=MAP_STYLES[style]||MAP_STYLES.dark;let map;try{map=new maplibregl.Map({container:'maplibre-map',style:styleDefinition,center:[18,5],zoom:2,pitch:state.map.viewMode==='buildings'?55:0,attributionControl:false,renderWorldCopies:true,maxPitch:70,transformRequest:mapResourceTransform});}catch(error){$('map-loading').classList.remove('hidden');$('map-loading').textContent='Map initialisation failed: '+(error?.message||String(error));console.error('MapLibre initialisation failed',error);return;}state.map.instance=map;installMapDataIndicator(map,'map-data-indicator','Situation Map data');window.__contextMapErrors=[];
 window.__contextMap=map;installMapCoordinateContextMenu(map);window.__contextMapDebug=()=>({loaded:state.map.loaded,styleLoaded:map.isStyleLoaded(),styleDefinitionReady:state.map.styleDefinitionReady,style:state.map.style,viewMode:state.map.viewMode,overlay:state.map.satellite?'satellite':state.map.terrain?'terrain':state.map.bathymetry?'bathymetry':'none',aircraftLastQuery:state.aircraftLastQuery,aircraftLastUpdated:state.aircraftLastUpdated||null,aircraftNextRefreshAt:state.aircraftNextRefreshAt,aircraftPositions:(state.feeds.aircraft||[]).map(item=>({lat:item.lat,lon:item.lon})),layerEnabled:{...state.layerEnabled},infrastructureCounts:Object.fromEntries([...INFRA_KEYS].map(key=>[key,state.infrastructure[key]?.features?.length||0])),infrastructureSources:[...INFRA_KEYS].filter(key=>map.getSource('infra-'+key)),browserCacheRows:cacheRowsSnapshot?.filter(row=>String(row.key||'').startsWith('infra:')).length??null,feedCounts:Object.fromEntries(Object.entries(state.feeds).map(([k,v])=>[k,v.length])),mapRenderSeq:state.mapRenderSeq,circleCount:state.circles.length,renderDebug:window.__contextRenderDebug||null,resourceErrors:(window.__contextMapErrors||[]).slice(-10),mapItems:state.mapItemsByKey.size,eventSource:!!map.getSource('context-event-points'),assetSource:!!map.getSource('context-asset-points'),eventSourceData:map.getSource('context-event-points')?._data?.features?.length??null,assetSourceData:map.getSource('context-asset-points')?._data?.features?.length??null,gibsDate:state.map.gibsDate,gibsProbeUrl:state.map.gibsProbeUrl,satelliteOverlayError:state.map.satelliteOverlayError,render:()=>{try{renderMap();return 'renderMap returned';}catch(error){return error?.stack||String(error);}}});
 map.setMissingStyleImageResolver(id=>{
  if(id!=='circle-11'||map.hasImage('circle-11'))return;
  const size=22,data=new Uint8Array(size*size*4),centre=(size-1)/2,radius=9.5;
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){const distance=Math.hypot(x-centre,y-centre),alpha=Math.max(0,Math.min(255,Math.round((radius+0.75-distance)*255)));const offset=(y*size+x)*4;data[offset]=255;data[offset+1]=255;data[offset+2]=255;data[offset+3]=alpha;}
  map.addImage('circle-11',{width:size,height:size,data},{sdf:true,pixelRatio:2});
 });
 map.addControl(new maplibregl.AttributionControl({compact:true,customAttribution:MAP_ATTR}),'bottom-right');map.addControl(new maplibregl.ScaleControl({maxWidth:120,unit:'metric'}),'bottom-left');function installMapCoordinateContextMenu(map){const host=map.getContainer();let menu=null;const close=()=>{if(menu){menu.remove();menu=null;}};map.on('contextmenu',event=>{close();const lon=Number(event.lngLat.lng),lat=Number(event.lngLat.lat);if(!Number.isFinite(lon)||!Number.isFinite(lat))return;menu=document.createElement('div');menu.className='map-coordinate-context-menu';menu.setAttribute('role','menu');menu.style.left=Math.max(8,Math.min(event.point.x,host.clientWidth-190))+'px';menu.style.top=Math.max(8,Math.min(event.point.y,host.clientHeight-52))+'px';const copy=document.createElement('button');copy.type='button';copy.textContent='COPY LONGITUDE, LATITUDE';copy.setAttribute('role','menuitem');copy.addEventListener('click',async()=>{const value=lon.toFixed(6)+', '+lat.toFixed(6);try{if(!navigator.clipboard?.writeText)throw new Error('Clipboard API unavailable');await navigator.clipboard.writeText(value);notify('Coordinates copied: '+value);}catch{const field=document.createElement('textarea');field.value=value;field.style.position='fixed';field.style.opacity='0';document.body.appendChild(field);field.select();let copied=false;try{copied=document.execCommand('copy');}catch{}field.remove();notify(copied?'Coordinates copied: '+value:value);}close();});menu.appendChild(copy);host.appendChild(menu);});map.on('click',close);map.on('movestart',close);document.addEventListener('keydown',event=>{if(event.key==='Escape')close();});}
map.on('load',()=>{state.map.loaded=true;state.map.styleDefinitionReady=true;$('map-loading').classList.add('hidden');state.map.language=LOCAL.getItem('context.mapLanguage')||'local';$('map-language').value=state.map.language;installMapSources();renderLayerControls();bindInfrastructureClicks();updateMapCentre(5,18);renderMap();restoreInfrastructureCache().then(async()=>{await updateCacheStatus();await runInfrastructurePrefetch();scheduleInfrastructureSync();renderMap();});requestAnimationFrame(()=>{changeMapLanguage(state.map.language||'local');});map.once('idle',()=>{if(map===state.map.instance)applyMapLanguage();});applyMapLanguageWhenReady(map);});map.on('style.load',()=>{state.map.styleDefinitionReady=true;if(state.map.loaded){mapIconPromises.clear();approvedMapIconAtlasPromise=null;state.map.approvedIconLoadFailed=false;installMapSources();applyMapLanguageWhenReady(map);}});map.on('error',e=>{const msg=e?.error?.message||'Map resource failed to load.',resourceUrl=String(e?.url||e?.error?.url||''),transient=/ERR_EMPTY_RESPONSE|ERR_SOCKET_NOT_CONNECTED|Failed to fetch|NetworkError|timed out|AbortError/i.test(msg),provider=mapTileProvider(resourceUrl);window.__contextMapErrors=window.__contextMapErrors||[];window.__contextMapErrors.push({message:msg,provider,resourceUrl:resourceUrl||null,sourceId:e?.sourceId||null,tile:e?.tile?.tileID?{z:e.tile.tileID.z,x:e.tile.tileID.x,y:e.tile.tileID.y}:null,transient,at:new Date().toISOString()});if(window.__contextMapErrors.length>30)window.__contextMapErrors.shift();if(transient)console.warn('Transient map resource connection failure',{provider,resourceUrl:resourceUrl||null,sourceId:e?.sourceId||null,message:msg},e?.error||e);else console.error('Map resource error',{provider,resourceUrl:resourceUrl||null,sourceId:e?.sourceId||null,message:msg},e?.error||e);if($('map-loading')&&!state.map.loaded){$('map-loading').classList.remove('hidden');$('map-loading').textContent='Map resource error: '+msg;}else if(state.map.loaded&&!window.__contextMapErrorNotified){window.__contextMapErrorNotified=true;notify('A map resource failed to load. Previously cached map resources have been retained.');}});map.on('move',()=>{const c=map.getCenter();updateMapCentre(c.lat,c.lng,false);});map.on('moveend',()=>{const c=map.getCenter();state.map.lat=c.lat;state.map.lon=c.lng;state.map.zoom=map.getZoom();updateMapAcquisitionLevel();scheduleInfrastructurePrefetch([...INFRA_KEYS].filter(key=>state.layerEnabled[key]));});map.on('zoomend',()=>{state.map.zoom=map.getZoom();updateMapAcquisitionLevel();});map.on('mousemove',e=>{$('map-coords').textContent=`LAT ${e.lngLat.lat.toFixed(4)} · LON ${e.lngLat.lng.toFixed(4)}`;if(state.map.drawStart){const d=haversine(state.map.drawStart,{lat:e.lngLat.lat,lon:e.lngLat.lng});state.map.previewCircle={lat:state.map.drawStart.lat,lon:state.map.drawStart.lon,radiusKm:d};updateCircles();}});map.on('mousedown',e=>{if(state.map.mode!=='radius')return;state.map.drawStart={lat:e.lngLat.lat,lon:e.lngLat.lng};state.map.previewCircle={lat:e.lngLat.lat,lon:e.lngLat.lng,radiusKm:0.01};map.dragPan.disable();});map.on('mouseup',e=>{if(!state.map.drawStart)return;const start=state.map.drawStart,end={lat:e.lngLat.lat,lon:e.lngLat.lng},km=haversine(start,end);state.map.drawStart=null;state.map.previewCircle=null;map.dragPan.enable();if(km>=0.05)createCircle(start.lat,start.lon,km);else updateCircles();});map.on('click',e=>{if(state.map.mode!=='radius'){const hasAsset=map.queryRenderedFeatures(e.point).some(f=>f.properties?.key&&state.mapItemsByKey.has(String(f.properties.key)));if(!hasAsset){state.map.selectedAssetKey=null;const detail=$('map-center-detail');if(detail)delete detail.dataset.selectedAssetKey;}updateMapCentre(e.lngLat.lat,e.lngLat.lng,false);}});map.once('idle',()=>{applyMapViewMode(state.map.viewMode,false);});}
function mapSize(){const m=state.map.instance;if(!m)return;try{m.resize();m.triggerRepaint();}catch(e){console.debug('Map resize deferred',e);}}
function syncMapFullscreenButton(){const button=$('map-fullscreen');if(!button)return;const active=document.fullscreenElement===$('global-activity-panel');button.textContent=active?'EXIT FULL SCREEN':'FULL SCREEN';button.setAttribute('aria-pressed',String(active));requestAnimationFrame(()=>requestAnimationFrame(mapSize));}
window.addEventListener('resize',mapSize);
function toggleMapControls(open){const host=$('map-control-popover'),trigger=$('toggle-map-controls');const show=typeof open==='boolean'?open:host.hidden;host.hidden=!show;trigger.setAttribute('aria-expanded',String(show));trigger.textContent=show?'HIDE CONTROLS ▴':'SHOW CONTROLS ▾';}
async function prefetchOpenFreeMapArea(statusNode){
 const result={tilesConsidered:0,downloaded:0,reused:0,failed:0,bytes:0,limitReached:false,rateLimited:false,skipped:false};
 const m=state.map.instance;if(!m||!m.isStyleLoaded()){result.skipped=true;return result;}
 const style=m.getStyle(),templates=new Set(),sourceEntries=Object.entries(style.sources||{}).filter(([id,source])=>source.type==='vector');
 for(const [sourceId,source] of sourceEntries){
  if(Array.isArray(source.tiles))for(const template of source.tiles)if(String(template).includes('tiles.openfreemap.org'))templates.add(template);
  if(source.url&&source.url.includes('tiles.openfreemap.org')){
   const key='maptile:'+source.url,cached=await cacheGet(key);let tileJson=null;
   if(cached?.value?.bytes&&String(cached.value.mime||'').toLowerCase().includes('application/json')){try{tileJson=JSON.parse(new TextDecoder().decode(cached.value.bytes));}catch{}}
   if(!tileJson||cached?.value?.expiresAt<=Date.now()){
    try{
     const response=await fetchMapResource(source.url,{mode:'cors',credentials:'omit'},12000);
     if(!response.ok)throw new Error('TileJSON HTTP '+response.status);
     const mime=response.headers.get('content-type')||'';if(!mime.toLowerCase().includes('application/json'))throw new Error('Unexpected TileJSON content type: '+mime);
     const bytes=await response.arrayBuffer();if(!bytes.byteLength||bytes.byteLength>8*1024*1024)throw new Error('TileJSON response size invalid.');
     tileJson=JSON.parse(new TextDecoder().decode(bytes));
     const cacheControl=response.headers.get('cache-control')||'',expiresHeader=Date.parse(response.headers.get('expires')||'');let expiresAt=Date.now()+60*60*1000;
     const maxAge=cacheControl.match(/max-age=(\d+)/i);if(maxAge)expiresAt=Math.min(expiresAt,Date.now()+Number(maxAge[1])*1000);if(Number.isFinite(expiresHeader))expiresAt=Math.min(expiresAt,expiresHeader);
     const lower=cacheControl.toLowerCase();if(!lower.includes('no-store')&&!lower.includes('no-cache'))await cachePut(key,{bytes,mime,provider:'openfreemap',providerLabel:'OpenFreeMap TileJSON',version:MAP_TILE_CACHE_POLICY.openfreemap.version,storedAt:Date.now(),expiresAt,byteLength:bytes.byteLength,sourceUrl:source.url,cacheControl});
    }catch(error){if(!tileJson)throw error;}
   }
   for(const template of tileJson?.tiles||[])if(String(template).includes('tiles.openfreemap.org'))templates.add(template);
  }
 }
 const tileTemplates=[...templates].filter(template=>template.includes('{z}')&&template.includes('{x}')&&(template.includes('{y}')||template.includes('{-y}')));
 if(!tileTemplates.length){result.skipped=true;return result;}
 const bounds=m.getBounds(),zoom=Math.floor(m.getZoom()),minZoom=Math.max(0,Math.max(...sourceEntries.map(([,source])=>Number(source.minzoom)||0),zoom-1)),maxZoom=Math.min(20,Math.min(...sourceEntries.map(([,source])=>Number(source.maxzoom)||20),zoom+1));
 const clampLat=lat=>Math.max(-85.05112878,Math.min(85.05112878,lat));
 const tileX=(lon,z)=>Math.floor((lon+180)/360*Math.pow(2,z));
 const tileY=(lat,z)=>Math.floor((1-Math.asinh(Math.tan(clampLat(lat)*Math.PI/180))/Math.PI)/2*Math.pow(2,z));
 const segments=bounds.getWest()<=bounds.getEast()?[[bounds.getWest(),bounds.getEast()]]:[[bounds.getWest(),180],[-180,bounds.getEast()]];
 const urls=new Set();
 tileZoomLoop:for(let z=minZoom;z<=maxZoom;z++){
  const n=Math.pow(2,z),y0=Math.max(0,Math.min(n-1,tileY(bounds.getNorth(),z))),y1=Math.max(0,Math.min(n-1,tileY(bounds.getSouth(),z)));
  for(const [west,east] of segments){const x0=Math.max(0,Math.min(n-1,tileX(west,z))),x1=Math.max(0,Math.min(n-1,tileX(east,z)));
   for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++)for(const template of tileTemplates){const url=template.replaceAll('{-y}',String(n-1-y)).replaceAll('{z}',String(z)).replaceAll('{x}',String(x)).replaceAll('{y}',String(y));urls.add(url);if(urls.size>=3000)break tileZoomLoop;}
  }
 }
 const tileUrls=[...urls];result.tilesConsidered=tileUrls.length;result.limitReached=tileUrls.length>=3000;
 const policy=MAP_TILE_CACHE_POLICY.openfreemap,limit=50*1024*1024;
 for(let i=0;i<tileUrls.length;i++){
  if(i%10===0||i===tileUrls.length-1)updateCoreSyncProgress('Shared vector tiles',i+1,tileUrls.length,result.downloaded+' downloaded · '+result.reused+' reused · '+result.failed+' failed');
  const url=tileUrls[i],key='maptile:'+url,cached=await cacheGet(key);
  if(cached?.value?.bytes&&cached.value.version===policy.version&&cached.value.expiresAt>Date.now()){result.reused++;continue;}
  const remaining=limit-result.bytes;if(remaining<=0){result.limitReached=true;break;}
  try{
   const response=await fetchMapResource(url,{mode:'cors',credentials:'omit'},12000);
   if(response.status===429){result.failed++;result.rateLimited=true;break;}
   if(!response.ok)throw new Error('HTTP '+response.status);
   const mime=response.headers.get('content-type')||'',lowerMime=mime.toLowerCase();
   if(!(lowerMime.includes('x-protobuf')||lowerMime.includes('vnd.mapbox-vector-tile')||lowerMime.includes('application/octet-stream')))throw new Error('Unexpected vector tile MIME: '+mime);
   const contentLength=Number(response.headers.get('content-length')||0);if(contentLength>remaining){await response.body?.cancel();result.limitReached=true;break;}
   let bytes;
   if(response.body?.getReader){
    const reader=response.body.getReader(),chunks=[];let total=0,overflow=false;
    while(true){const part=await reader.read();if(part.done)break;if(total+part.value.byteLength>remaining){overflow=true;await reader.cancel();break;}chunks.push(part.value);total+=part.value.byteLength;}
    if(overflow){result.limitReached=true;break;}
    const joined=new Uint8Array(total);let offset=0;for(const chunk of chunks){joined.set(chunk,offset);offset+=chunk.byteLength;}bytes=joined.buffer;
   }else{bytes=await response.arrayBuffer();if(bytes.byteLength>remaining){result.limitReached=true;break;}}
   if(!bytes.byteLength)throw new Error('Empty vector tile.');
   const cacheControl=response.headers.get('cache-control')||'',expiresHeader=Date.parse(response.headers.get('expires')||'');let expiresAt=Date.now()+policy.ttl;
   const maxAge=cacheControl.match(/max-age=(\d+)/i);if(maxAge)expiresAt=Math.min(expiresAt,Date.now()+Number(maxAge[1])*1000);if(Number.isFinite(expiresHeader))expiresAt=Math.min(expiresAt,expiresHeader);
   const lower=cacheControl.toLowerCase();if(!lower.includes('no-store')&&!lower.includes('no-cache')&&expiresAt>Date.now())await cachePut(key,{bytes,mime,provider:'openfreemap',providerLabel:policy.label,version:policy.version,storedAt:Date.now(),expiresAt,byteLength:bytes.byteLength,sourceUrl:url,cacheControl});
   result.bytes+=bytes.byteLength;result.downloaded++;
  }catch(error){result.failed++;if(statusNode)statusNode.textContent='Preparing map tiles '+(i+1)+'/'+tileUrls.length+' · '+result.downloaded+' downloaded · '+result.failed+' failed';}
  if(statusNode&&((i+1)%20===0||i===tileUrls.length-1))statusNode.textContent='Preparing OpenFreeMap tiles '+(i+1)+'/'+tileUrls.length+' · '+result.downloaded+' downloaded · '+result.reused+' reused · '+(result.bytes/1048576).toFixed(1)+' MB';
  if(result.rateLimited||result.limitReached)break;
 }
 return result;
}
async function cacheMapDependency(url){
 const key='maptile:'+url,provider=mapTileProvider(url);
 if(!provider)return{skipped:true,bytes:0,cached:false};
 const policy=MAP_TILE_CACHE_POLICY[provider],cached=await cacheGet(key),now=Date.now();
 if(cached?.value?.bytes&&cached.value.version===policy.version&&cached.value.expiresAt>now)return{reused:true,bytes:0,cached:true};
 const response=await fetchMapResource(url,{mode:'cors',credentials:'omit'},12000);
 if(!response.ok){const error=new Error('HTTP '+response.status);error.status=response.status;error.retryAfter=response.headers.get('retry-after');throw error;}
 const bytes=await response.arrayBuffer(),mime=response.headers.get('content-type')||'',lower=mime.toLowerCase();
 if(!bytes.byteLength||bytes.byteLength>8*1024*1024)throw new Error('resource size invalid');
 if(lower.includes('text/html')||lower.includes('application/xhtml'))throw new Error('provider returned HTML instead of a map resource');
 if(url.endsWith('.json')&&!lower.includes('json'))throw new Error('expected JSON resource; received '+(mime||'unknown content type'));
 if(url.endsWith('.png')&&!lower.startsWith('image/png'))throw new Error('expected PNG resource; received '+(mime||'unknown content type'));if(url.endsWith('.jpg')&&!lower.startsWith('image/jpeg'))throw new Error('expected JPEG resource; received '+(mime||'unknown content type'));
 const cc=response.headers.get('cache-control')||'',maxAge=cc.match(/(?:^|,)\s*max-age=(\d+)/i),expiresHeader=Date.parse(response.headers.get('expires')||''),expiresAt=Math.min(now+policy.ttl,maxAge?now+Number(maxAge[1])*1000:Infinity,Number.isFinite(expiresHeader)?expiresHeader:Infinity),cacheable=!/\bno-store\b|\bno-cache\b/i.test(cc)&&expiresAt>now;
 if(cacheable)await cachePut(key,{bytes,mime,provider,providerLabel:policy.label,version:policy.version,storedAt:now,expiresAt,byteLength:bytes.byteLength,sourceUrl:url,cacheControl:cc});
 return{downloaded:true,cached:cacheable,bytes:bytes.byteLength};
}
let coreSyncProgressState=null;
function updateCoreSyncProgress(label,current,total,detail=''){
 const wrap=$('sync-now-progress'),bar=$('sync-now-progress-bar'),stage=$('sync-now-progress-stage'),percentNode=$('sync-now-progress-percent'),detailNode=$('sync-now-progress-detail');
 if(!wrap||!bar)return;const state=coreSyncProgressState||{stageIndex:0,stageCount:1},fraction=total>0?clamp(current/total,0,1):0,percent=Math.round(((state.stageIndex+fraction)/state.stageCount)*100);
 wrap.hidden=false;bar.value=percent;if(stage)stage.textContent=(state.stageIndex+1)+'/'+state.stageCount+' · '+label;if(percentNode)percentNode.textContent=percent+'%';if(detailNode)detailNode.textContent=detail||current+'/'+total;
}
async function waitForMapStyleReady(timeoutMs=20000){
 const m=state.map.instance;if(!m)throw new Error('MapLibre did not create a map instance. Check WebGL support and the initialisation error above.');
 const start=Date.now();while(Date.now()-start<timeoutMs){if(m.isStyleLoaded())return;updateCoreSyncProgress('Waiting for the base map',Date.now()-start,timeoutMs,'Waiting for the base style and its required resources.');await new Promise(resolve=>setTimeout(resolve,250));}
 throw new Error('The base map style did not become ready within '+Math.round(timeoutMs/1000)+' seconds. Inspect the map resource errors and network requests.');
}
async function prefetchMapStyleCatalog(status){const names=Object.keys(MAP_STYLES),result={styles:0,downloaded:0,reused:0,uncached:0,failed:0,rateLimited:false,bytes:0};for(let i=0;i<names.length;i++){const name=names[i];try{const definition=await loadCachedMapStyle(name);result.styles++;const urls=new Set();if(definition.sprite){urls.add(definition.sprite+'.json');urls.add(definition.sprite+'.png');}if(definition.glyphs){const fonts=new Set();for(const layer of definition.layers||[])for(const font of layer.layout?.['text-font']||[])fonts.add(font);for(const font of fonts)for(const range of ['0-255','256-511'])urls.add(definition.glyphs.replace('{fontstack}',encodeURIComponent(font)).replace('{range}',range));}for(const url of urls){try{const outcome=await cacheMapDependency(url);if(outcome.downloaded){result.downloaded++;result.bytes+=outcome.bytes;if(!outcome.cached)result.uncached++;}else if(outcome.reused)result.reused++;}catch(error){result.failed++;if(error.status===429||error.status===503){result.rateLimited=true;break;}}await new Promise(resolve=>setTimeout(resolve,60));}}catch(error){result.failed++;if(error.status===429||error.status===503)result.rateLimited=true;}if(status)status.textContent=`Map styles ${i+1}/${names.length} · ${result.styles} definitions · ${result.downloaded} downloaded · ${result.reused} reused · ${result.uncached} provider-noncacheable · ${result.failed} failed`;updateCoreSyncProgress('Map styles',i+1,names.length,result.styles+' definitions · '+result.downloaded+' dependencies downloaded · '+result.failed+' failures');if(result.rateLimited)break;}return result;}
async function prefetchRasterOverlayTiles(status){
 const m=state.map.instance;if(!m)return{downloaded:0,reused:0,failed:0,bytes:0,limited:false};
 let day=null,nasaDateError=null;
 try{day=await resolveGibsAvailableDate();}catch(error){nasaDateError=error?.message||String(error);}
 const bounds=m.getBounds(),zoom=Math.floor(m.getZoom()),maxTiles=900,urls=new Set(),world=20037508.342789244,product=state.map.gibsProduct||'VIIRS_SNPP_CorrectedReflectance_TrueColor',matrix=state.map.gibsMatrixSet||'GoogleMapsCompatible_Level9',format=state.map.gibsFormat||'jpg',maxNasaZoom=matrix==='GoogleMapsCompatible_Level8'?8:9;
 const clampLat=lat=>Math.max(-85.05112878,Math.min(85.05112878,lat)),tx=(lon,z)=>Math.floor((lon+180)/360*2**z),ty=(lat,z)=>Math.floor((1-Math.asinh(Math.tan(clampLat(lat)*Math.PI/180))/Math.PI)/2*2**z),segments=bounds.getWest()<=bounds.getEast()?[[bounds.getWest(),bounds.getEast()]]:[[bounds.getWest(),180],[-180,bounds.getEast()]];
 for(const z of [zoom-1,zoom,zoom+1]){
  if(z<1)continue;const n=2**z,y0=Math.max(0,Math.min(n-1,ty(bounds.getNorth(),z))),y1=Math.max(0,Math.min(n-1,ty(bounds.getSouth(),z)));
  for(const [west,east] of segments){
   const x0=Math.max(0,Math.min(n-1,tx(west,z))),x1=Math.max(0,Math.min(n-1,tx(east,z)));
   for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++){
    if(day&&z<=maxNasaZoom){const timePath=product==='BlueMarble_NextGeneration'?'':`${day}/`;urls.add(`https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${product}/default/${timePath}${matrix}/${z}/${y}/${x}.${format}`);}
    if(z<=15)urls.add(`https://elevation-tiles-prod.s3.amazonaws.com/terrarium/${z}/${x}/${y}.png`);
    const span=2*world/n,minx=-world+x*span,maxx=minx+span,maxy=world-y*span,miny=maxy-span;
    urls.add(`https://wms.gebco.net/mapserv?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=gebco_latest_3&STYLES=&FORMAT=image/jpeg&SRS=EPSG:3857&WIDTH=256&HEIGHT=256&BBOX=${minx},${miny},${maxx},${maxy}`);
   }
  }
 }
 const list=[...urls].slice(0,maxTiles),out={downloaded:0,reused:0,failed:day?0:1,bytes:0,limited:urls.size>maxTiles,rateLimited:false,retryAfter:null,uncached:0,nasaDate:day,nasaDateError};
 for(let i=0;i<list.length;i++){
  if(out.bytes>=50*1024*1024){out.limited=true;break;}
  try{const v=await cacheMapDependency(list[i]);if(v.downloaded){out.downloaded++;out.bytes+=v.bytes;if(!v.cached)out.uncached++;}else if(v.reused)out.reused++;}
  catch(error){out.failed++;if(error.status===429||error.status===503){out.rateLimited=true;out.retryAfter=error.retryAfter||null;break;}}
  if(status&&(i%10===0||i===list.length-1))status.textContent=`Raster overlays ${i+1}/${list.length} resources · ${out.downloaded} downloaded · ${out.reused} reused · ${out.failed} failed · ${(out.bytes/1048576).toFixed(1)} MB · NASA date ${day||'unavailable'}`;
  if(i%10===0||i===list.length-1)updateCoreSyncProgress('Raster overlays',i+1,list.length,out.downloaded+' downloaded · '+out.reused+' reused · '+out.failed+' failed · '+(out.bytes/1048576).toFixed(1)+' MB · NASA '+(day||'unavailable'));
  if(i<list.length-1)await new Promise(resolve=>setTimeout(resolve,75));
 }
 return out;
}
const CORE_SYNC_STAGE_LABELS=[
 'USGS earthquakes, NASA EONET events and weather alerts',
 'UCDP conflict snapshot',
 'Aircraft positions (manual query only)',
 'CelesTrak orbital catalogues',
 'Open-Meteo point weather',
 'Base map readiness',
 'Map style catalogue and dependencies',
 'OpenFreeMap shared vector tiles',
 'NASA GIBS / Terrarium / GEBCO overlays',
 'Enabled infrastructure (viewport / local cache)',
 'Local cache inventory (IndexedDB / SQLite)'
];
function initCoreSyncStageList(){
 const host=$('sync-now-stage-list');if(!host)return;
 host.replaceChildren();host.hidden=false;
 CORE_SYNC_STAGE_LABELS.forEach((label,index)=>{
  const row=document.createElement('li');row.className='sync-now-stage-item is-pending';row.dataset.syncStage=String(index);
  const state=document.createElement('span');state.className='sync-now-stage-status';state.textContent='WAITING';
  const name=document.createElement('span');name.className='sync-now-stage-label';name.textContent=label;
  const detail=document.createElement('small');detail.className='sync-now-stage-detail';detail.textContent='Waiting';
  row.append(state,name,detail);host.append(row);
 });
}
function setCoreSyncStage(index,state,detail){
 const row=$('sync-now-stage-list')?.querySelector('[data-sync-stage="'+index+'"]');if(!row)return;
 row.classList.remove('is-pending','is-running','is-complete','is-warning','is-skipped','is-failed');row.classList.add('is-'+state);
 const label=row.querySelector('.sync-now-stage-status');
 if(label)label.textContent=state==='complete'?'COMPLETE':state==='warning'?'WARNING':state==='running'?'IN PROGRESS':state==='skipped'?'SKIPPED':state==='failed'?'FAILED':'WAITING';
 const note=row.querySelector('.sync-now-stage-detail');if(note)note.textContent=detail||'';
}
async function runCoreManualSync(){
 const button=$('sync-now'),status=$('sync-now-status');if(button)button.disabled=true;
 initCoreSyncStageList();
 const results=[],stageCount=CORE_SYNC_STAGE_LABELS.length;let stageIndex=0,mapReady=false;coreSyncProgressState={stageIndex,stageCount};
 const run=async(label,fn,skipReason='')=>{
  const current=stageIndex;coreSyncProgressState.stageIndex=current;
  updateCoreSyncProgress(label,0,1,skipReason||'Starting');
  if(skipReason){
   const detail='Skipped · '+skipReason;results.push(label+': '+detail);setCoreSyncStage(current,'skipped',detail);updateCoreSyncProgress(label,1,1,detail);stageIndex++;return;
  }
  setCoreSyncStage(current,'running','Started '+new Date().toLocaleTimeString());
  try{
   const output=await fn(),completedAt=new Date().toLocaleTimeString();
   const outputStatus=String(output?.status||'').toLowerCase();
   const failed=output===false||['failed','unavailable','error'].includes(outputStatus);
   const warning=!failed&&(outputStatus==='warning'||outputStatus==='stale'||Number(output?.failed||0)>0||Number(output?.failedCurrent?.length||0)>0||output?.rateLimited===true||output?.limited===true||output?.viewportTooBroad===true);
   const outcome=failed?'failed':warning?'warning':'complete';
   const baseDetail=typeof output==='string'?output:output?.detail||'';
   const detail=(baseDetail?baseDetail+' · ':'')+(failed?'Failed ':warning?'Completed with warning ':'Completed ')+completedAt;
   results.push(label+': '+outcome+' · '+detail);setCoreSyncStage(current,outcome,detail);updateCoreSyncProgress(label,1,1,detail);
  }catch(error){
   const message=error?.message||String(error),detail='Failed '+new Date().toLocaleTimeString()+' · '+message;
   results.push(label+': failed — '+message);setCoreSyncStage(current,'failed',detail);updateCoreSyncProgress(label,1,1,detail);
  }
  stageIndex++;
 };
 try{
  if(status)status.textContent='Synchronising core data feeds…';
  await run('USGS earthquakes, NASA EONET events and weather alerts',()=>loadCoreFeeds());
  await run('UCDP conflict snapshot',()=>loadConflicts(true));
  await run('Aircraft positions (manual query only)',()=>Promise.resolve(),'Aircraft queries are user-initiated and excluded from Sync Now.');
  await run('CelesTrak orbital catalogues',async()=>{
   const ok=await loadSatellites(true),detail=$('orbital-data-status')?.textContent||'';
   return {status:!ok?'failed':/warning|unavailable|retaining/i.test(detail)?'warning':'complete',detail:detail||'No orbital catalogue status was returned.'};
  },state.layerEnabled.satellite?'':'Orbital-object layer is disabled.');
  await run('Open-Meteo point weather',()=>loadWeatherAtCenter());
  await run('Base map readiness',async()=>{await waitForMapStyleReady();mapReady=true;});
  if(mapReady){
   await run('Map style catalogue and dependencies',async()=>{const stats=await prefetchMapStyleCatalog(status);return {status:stats.failed||stats.rateLimited?'warning':'complete',detail:stats.styles+'/'+Object.keys(MAP_STYLES).length+' styles · '+stats.downloaded+' dependencies downloaded · '+stats.reused+' reused · '+stats.uncached+' provider-noncacheable · '+stats.failed+' failures'+(stats.rateLimited?' · provider rate limit':'')};});
   await run('OpenFreeMap shared vector tiles',async()=>{const stats=await prefetchOpenFreeMapArea(status);return {status:stats.failed||stats.rateLimited||stats.skipped||stats.limitReached?'warning':'complete',detail:stats.downloaded+' downloaded · '+stats.reused+' reused · '+stats.failed+' failed'+(stats.skipped?' · no compatible vector tile source':'')+(stats.limitReached?' · 3,000-tile cap reached':' · bounded')};});
   await run('NASA GIBS / Terrarium / GEBCO overlays',async()=>{const stats=await prefetchRasterOverlayTiles(status);return {status:stats.failed||stats.rateLimited||stats.limited?'warning':'complete',detail:stats.downloaded+' downloaded · '+stats.reused+' reused · '+stats.uncached+' provider-noncacheable · '+stats.failed+' failed'+(stats.rateLimited?' · provider rate limit':'')+(stats.retryAfter?' · Retry-After '+stats.retryAfter:'')+(stats.limited?' · 900-resource/50-MB cap reached':'')};});
   const selectedInfra=[...INFRA_KEYS].filter(key=>state.layerEnabled[key]);
   await run('Enabled infrastructure (viewport / local cache)',async()=>{
    const infra=await runInfrastructurePrefetch(selectedInfra);
    const layerSummary=Object.entries(infra.stats||{}).map(([key,value])=>(LAYER_LABELS[key]||key)+': '+(value.features||0)+' features · '+(value.success||0)+' successful tiles · '+(value.failed||0)+' failed').join(' · ');
    const detail=infra.viewportTooBroad?'Not started · '+infra.requiredTasks+' requests exceed the safe limit of '+infra.maxTasks+'. Zoom in or select fewer layers.':(infra.success||0)+' successful/cached tile checks · '+(infra.failedCurrent?.length||0)+' failed · '+(infra.cooldown||0)+' cooling down · '+(infra.tiles||0)+' viewport tiles · '+layerSummary;
    return {status:infra.viewportTooBroad||infra.deferred||(infra.failedCurrent||[]).length?'warning':'complete',detail};
   },selectedInfra.length?'':'No infrastructure layers are enabled.');
  }else{
   await run('Map style catalogue and dependencies',null,'Base map did not become ready.');
   await run('OpenFreeMap shared vector tiles',null,'Base map did not become ready.');
   await run('NASA GIBS / Terrarium / GEBCO overlays',null,'Base map did not become ready.');
   await run('Enabled infrastructure (viewport / local cache)',null,'Base map did not become ready.');
  }
  await run('Local cache inventory (IndexedDB / SQLite)',async()=>{await updateCacheStatus();return {status:'complete',detail:'Browser IndexedDB and local SQLite cache diagnostics updated.'};});
  if(status)status.textContent=results.join(' · ')+(mapReady?' · Selected infrastructure layers synchronised for the current viewport.':' · Map and infrastructure synchronisation skipped because the base map was not ready.');
  coreSyncProgressState.stageIndex=stageCount-1;
  updateCoreSyncProgress('Synchronisation',1,1,results.some(item=>/failed|warning/i.test(item))?'Finished with failures, stale data or unavailable resources. Review the item list.':'Finished. Green items completed; grey items were skipped.');
  const failed=!mapReady||results.some(item=>/failed|warning/i.test(item));
  notify(failed?'Core data refresh finished with warnings. Review the item list.':'Core data and map-resource synchronisation finished.');
 }catch(error){
  if(status)status.textContent='Synchronisation failed: '+(error?.message||String(error));
  const pending=$('sync-now-stage-list')?.querySelectorAll('.sync-now-stage-item.is-pending');
  pending?.forEach(row=>setCoreSyncStage(Number(row.dataset.syncStage),'skipped','Not run because an earlier step stopped.'));
  updateCoreSyncProgress('Synchronisation failed',1,1,error?.message||String(error));notify('Synchronisation failed. Review the detailed status.');
 }finally{coreSyncProgressState=null;if(button)button.disabled=false;}
}
function bindMapControls(){
 $('sync-now')?.addEventListener('click',async()=>{await refreshOfflineManagerInventory();const picker=$('page-datasets-overview');if(picker)picker.open=true;await runCoreManualSync();});
 $('open-offline-data-manager')?.addEventListener('click',()=>{document.querySelector('.nav-item[data-view="sources"]')?.click();requestAnimationFrame(()=>$('offline-data-manager')?.scrollIntoView({behavior:'smooth',block:'start'}));});
 $('open-bulk-acquisition')?.addEventListener('click',async()=>{$('global-data-preflight-panel')?.scrollIntoView({behavior:'smooth',block:'start'});$('global-data-preflight-run')?.focus();if(!globalExtractCatalog)await loadGlobalExtractCatalog();});
 $('map-style').addEventListener('change',e=>setMapStyle(e.target.value));$('map-language').addEventListener('change',e=>changeMapLanguage(e.target.value));$('open-non-terrestrial-finder').addEventListener('click',async()=>{const panel=$('station-finder-window');panel.hidden=!panel.hidden;$('open-non-terrestrial-finder').setAttribute('aria-expanded',String(!panel.hidden));if(!panel.hidden){if(state.aircraftFinderMode==='space'){if(!state.loaded.satellites)await loadSpaceStations();$('space-station-select').focus();}else{$('aircraft-registration-search').focus();renderAircraftFinderMatches();$('aircraft-finder-status').textContent='Enter a registration / tail number and choose LOOK UP TAIL NUMBER. No civilian aircraft are bulk-loaded.';}}});
 $('close-station-finder')?.addEventListener('click',()=>{$('station-finder-window').hidden=true;$('open-non-terrestrial-finder').setAttribute('aria-expanded','false');});$('refresh-space-station-list').addEventListener('click',()=>loadSpaceStations(true));
 document.querySelectorAll('[data-asset-finder-mode]').forEach(button=>button.addEventListener('click',async()=>{state.aircraftFinderMode=button.dataset.assetFinderMode;document.querySelectorAll('[data-asset-finder-mode]').forEach(tab=>{const active=tab===button;tab.classList.toggle('active',active);tab.setAttribute('aria-pressed',String(active));});$('space-station-search-panel').hidden=state.aircraftFinderMode!=='space';$('aircraft-search-panel').hidden=state.aircraftFinderMode!=='aircraft';if(state.aircraftFinderMode==='space'){if(!state.loaded.satellites)await loadSpaceStations();$('space-station-select').focus();}else{$('aircraft-registration-search').focus();renderAircraftFinderMatches();$('aircraft-finder-status').textContent='Enter a registration / tail number and choose LOOK UP TAIL NUMBER. No civilian aircraft are bulk-loaded.';}}));
 $('aircraft-registration-search').addEventListener('input',renderAircraftFinderMatches);$('aircraft-registration-search').addEventListener('keydown',event=>{if(event.key==='Escape'){$('aircraft-finder-results').hidden=true;$('aircraft-registration-search').setAttribute('aria-expanded','false');}else if(event.key==='ArrowDown')$('aircraft-finder-results').querySelector('.aircraft-finder-option')?.focus();else if(event.key==='Enter'){event.preventDefault();lookupAircraftRegistration();}});$('lookup-aircraft-registration').addEventListener('click',lookupAircraftRegistration);$('refresh-aircraft-finder').addEventListener('click',lookupAircraftRegistration);
 $('map-fullscreen').addEventListener('click',async()=>{const panel=$('global-activity-panel');try{if(document.fullscreenElement===panel)await document.exitFullscreen();else await panel.requestFullscreen();syncMapFullscreenButton();}catch(error){notify('Full-screen mode is unavailable: '+(error?.message||String(error)));}});
 document.addEventListener('fullscreenchange',syncMapFullscreenButton);document.addEventListener('keydown',event=>{if(event.key==='Escape'&&document.fullscreenElement===$('global-activity-panel')){document.exitFullscreen().then(syncMapFullscreenButton).catch(error=>console.warn('Could not exit map full-screen mode',error));}});
 $('tool-pan').addEventListener('click',()=>setMapMode('pan'));$('tool-radius').addEventListener('click',()=>setMapMode('radius'));
 $('map-overlay').addEventListener('change',e=>setMapOverlay(e.target.value));$('map-orientation').addEventListener('change',e=>setMapViewMode(e.target.value));
 $('zoom-in').addEventListener('click',()=>state.map.instance?.zoomIn());$('zoom-out').addEventListener('click',()=>state.map.instance?.zoomOut());$('reset-map').addEventListener('click',()=>{clearTracking(false);state.map.instance?.easeTo({center:[18,5],zoom:2,duration:700,pitch:0});});$('stop-active-tracking')?.addEventListener('click',()=>clearTracking(true));
 $('add-radius-address').addEventListener('click',async()=>{const address=$('radius-address').value.trim();if(!address){notify('Enter an address for the radius circle centre.');return;}const button=$('add-radius-address');button.disabled=true;button.textContent='LOOKING UP…';try{const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),12000);let response;try{response=await fetch('/api/geocode/search?q='+encodeURIComponent(address),{signal:controller.signal,headers:{'Accept':'application/json'}});}finally{clearTimeout(timer);}if(!response.ok)throw new Error('Address lookup service returned HTTP '+response.status+'.');const results=await response.json();if(!Array.isArray(results)||!results.length)throw new Error('No matching address was found.');const lat=Number(results[0].lat),lon=Number(results[0].lon);if(!Number.isFinite(lat)||!Number.isFinite(lon)||Math.abs(lat)>90||Math.abs(lon)>180)throw new Error('Address lookup returned invalid coordinates.');createCircle(lat,lon,unitToKm($('radius-value').value,$('radius-unit').value));state.map.instance?.easeTo({center:[lon,lat],zoom:Math.max(8,state.map.instance.getZoom()),duration:900});}catch(error){notify('Could not place radius circle: '+(error.name==='AbortError'?'address lookup timed out':error.message));}finally{button.disabled=false;button.textContent='ADD ADDRESS';}});$('clear-radii').addEventListener('click',()=>{state.circles=[];persistMapSettings();updateCircles();notify('All radius circles cleared.');});
 $('locate-user').addEventListener('click',()=>{if(!navigator.geolocation){notify('Location sharing is unavailable in this browser.');return;}navigator.geolocation.getCurrentPosition(pos=>{const lat=Number(pos.coords.latitude),lon=Number(pos.coords.longitude),accuracy=Number(pos.coords.accuracy);setMapCenter(lat,lon);state.map.instance?.easeTo({center:[lon,lat],zoom:Math.max(8,state.map.instance?.getZoom()||8),duration:1000});$('map-center-detail').textContent=`Browser-reported location · accuracy approximately ${Math.round(accuracy)} m · ${lat.toFixed(6)}, ${lon.toFixed(6)}`;notify(`Map centred on your reported location (±${Math.round(accuracy)} m).`);},err=>notify(`Location not available: ${err.message}`),{enableHighAccuracy:true,maximumAge:0,timeout:30000});});
 $('copy-map-centre')?.addEventListener('click',()=>{const txt=`${state.map.lat.toFixed(6)}, ${state.map.lon.toFixed(6)}`;navigator.clipboard?.writeText(txt).then(()=>notify('Map coordinates copied.')).catch(()=>notify(txt));});
 $('space-station-select').addEventListener('change',()=>{const selected=String($('space-station-select').selectedOptions?.[0]?.value||'');const item=state.feeds.satellite.find(x=>String(x.id)===selected&&(x.group==='stations'||/ISS|TIANGONG|CSS|SPACE STATION/i.test(x.name)));if(item){$('station-finder-selected').textContent=`${item.name} · NORAD ${item.id} · ${item.lat.toFixed(3)}°, ${item.lon.toFixed(3)}°`;showItem(item);}});$('jump-space-station').addEventListener('click',()=>{const selected=String($('space-station-select').selectedOptions?.[0]?.value||$('space-station-select').value||'');const item=state.feeds.satellite.find(x=>String(x.id)===selected&&(x.group==='stations'||/ISS|TIANGONG|CSS|SPACE STATION/i.test(x.name)));if(!item){notify('Select a station from the populated station list first.');return;}state.layerEnabled.satellite=true;renderLayerControls();navigateMapTo(item.lat,item.lon,5,item.name);renderMap();showItem(item);});
 $('refresh-aircraft-data')?.addEventListener('click',()=>loadAircraft({silent:false,manual:true,explicit:true}));
 const aircraftQuery=$('aircraft-query');if(aircraftQuery){const preview=()=>{if(state.map.mode==='radius')return;state.map.previewCircle={lat:state.map.lat,lon:state.map.lon,radiusKm:250*1.852};updateCircles();};const clearPreview=()=>{state.map.previewCircle=null;updateCircles();};aircraftQuery.addEventListener('pointerenter',preview);aircraftQuery.addEventListener('pointerleave',clearPreview);aircraftQuery.addEventListener('focus',preview);aircraftQuery.addEventListener('blur',clearPreview);aircraftQuery.addEventListener('click',()=>{state.layerEnabled.aircraft=true;loadAircraft({manual:true,explicit:true,center:{lat:state.map.lat,lon:state.map.lon}});});$('refresh-orbital-data')?.addEventListener('click',()=>loadSatellites(true));}
 $('refresh-events')?.addEventListener('click',async()=>{await loadCoreFeeds();await loadConflicts(true);renderEventStream();});$('refresh-events-page')?.addEventListener('click',async()=>{await loadCoreFeeds();renderEventStream();});$('events-category-filter')?.addEventListener('change',renderEventsWorkspace);$('events-time-filter')?.addEventListener('change',renderEventsWorkspace);$('conflict-group-mode')?.addEventListener('change',renderConflictRecords);$('weather-at-centre').addEventListener('click',loadWeatherAtCenter);
}
function toggleTerrain(force){setMapOverlay(force===false?'none':'terrain');}
function renderLayerPopup(props,layer){
 const sourceProps=props,tags=sourceProps.tags&&typeof sourceProps.tags==='object'?sourceProps.tags:{};
 props=new Proxy(sourceProps,{get(target,key,receiver){const own=Reflect.get(target,key,receiver);return own!==undefined&&own!==null&&own!==''?own:tags[key];}});
 const englishName=props['name:en']||props.name_en||props['official_name:en']||'';
 const originalName=props.name||props['name:ru']||props['name:local']||'';
 const displayName=englishName||originalName||props.operator||props.ref||INFRA_LABELS[layer]||layer||'Infrastructure asset';
 const nameNote=englishName&&originalName&&englishName!==originalName?'Original source name: '+originalName:(!englishName&&originalName?'The source did not provide a separate English-name field; the supplied name is shown as recorded.':null);
 const fields=[
  ['Asset / cable / pipeline',displayName],['Name language',nameNote],['Category',props.layer||layer],['Airport type',props.airport_type],['Identifier',props.identifier],['IATA code',props.iata_code],['GPS code',props.gps_code],['Local code',props.local_code],['Municipality',props.municipality],['Scheduled service',props.scheduled_service],['Elevation',props.elevation_ft?props.elevation_ft+' ft':null],['Dataset file refreshed',props.dataset_date],['Source data freshness',props.source_status],['Operator',props['operator:en']||props.operator],['Owner',props['owner:en']||props.owner],['Controlling entity',props['owner:en']||props.owner||props['owner:wikidata']],['Operating entity',props['operator:en']||props.operator||props['operator:wikidata']],['Controller',props['controller:en']||props.controller||props['controller:wikidata']],['Co-owners',props.owners],['Consortium',props.consortium],['Construction company',props['construction:company:en']||props.construction_company||props['construction:company']||props.contractor],
  ['Launch complexes',props.launch_complexes||props.launch_complex||props.launch_site],
  ['Landing / re-entry facilities',props.landing_facilities||props.landing_facility||props.reentry_facility],
  ['Training facilities',props.training_facilities||props.training_facility],
  ['Mission control',props.mission_control||props.mission_control_centre],
  ['Other capabilities',props.capabilities||props.facilities],
  ['Network / users',props.network||props.users],['Countries',props.countries||props.country],
  ['Status',props.asset_status||props.operational_status||props.pipeline_status||props.status],
  ['Stored resource type',props.content||props.storage_resource||props.resource_type||props.resource||props.commodity||props.product||props.substance||(props.storage&&!/^(yes|no|tank|storage_tank)$/i.test(String(props.storage))?props.storage:null)],
  ['Feedstock source',props.feedstock_source||props.feedstock||props.source_of_supply],['Substance',props.substance],
  ['Route',props.route],['Connects',props.connects||props.endpoints||props.landing_points],['Landing stations / endpoints',props.landing_points||props.endpoints],['Linked facilities (source-provided)',props.linked_facilities||props.connected_facilities||props.facility||props.production_site||props.refinery||props.storage_facility||props.power_station],['Connection evidence',props.connection_basis||props.connection_evidence],['From',props.from||props.start||props.origin],['To',props.to||props.end||props.destination],
  ['Length',props.length||props.length_km],['Capacity',props.capacity],['Diameter',props.diameter],['Pressure',props.pressure],['Direction',props.direction||props.flow_direction],['Fibre pairs',props.fibre_pairs||props.fiber_pairs],['Design',props.design||props.cable_design||props.cable_type],['Technology',props.technology],['Services carried',props.services_carried||props.services||props.service||props.usage],['Repairs',props.repairs||props.repair],['Repair status / date',props.repair_status||props.repair_date],['Outages',props.outage||props.outage_status],
  ['Commissioned',props.commissioning_date||props.commissioned||props.rfs||props.ready_for_service],['Start year',props.start_year||props.start_date],['End date',props.end_date],['Voltage',props.voltage],['Reference',props.ref],['Description',props['description:en']||props.description],['Website',props.website],
  ['Spaceport Wikidata',props.wikidata],['Owner Wikidata',props['owner:wikidata']],['Operator Wikidata',props['operator:wikidata']],['Controller Wikidata',props['controller:wikidata']],['Official emblem reference',props.wikimedia_commons||props.image||props.logo],
  ['Dataset',props.dataset],['Dataset date',props.dataset_date],['Licence',props.licence],['Source',props.source||'OpenStreetMap']
 ].filter(x=>x[1]!==undefined&&x[1]!==null&&String(x[1]).trim()!=='');
 const logoPanel=layer==='ports-spaceports'?'<div class="spaceport-logo-panel">Checking verified controlling and operating entity logos…</div>':'';
 const html=`<div class="infra-popup"><b>${escapeHTML(displayName)}</b>${fields.map(([k,v])=>`<div><span>${escapeHTML(k)}</span><b>${escapeHTML(v)}</b></div>`).join('')}${logoPanel}<small>English-tagged values are preferred; where no English value is supplied, the original source value is shown verbatim.</small><small>Geometry: ${escapeHTML(props.geometry_type||'map feature')} · ${escapeHTML(props.osm_type||'dataset')} ${escapeHTML(props.osm_id||props.id||'')}</small></div>`;
 const popup=new maplibregl.Popup({closeButton:true,maxWidth:'360px'}).setLngLat(state.map.lastPopupLngLat||[state.map.lon,state.map.lat]).setHTML(html).addTo(state.map.instance);
 return popup;
}
function applySpaceportMapLogo(properties,logoUrl,qid){
 const map=state.map.instance;if(!map||!logoUrl||!qid)return;
 const imageId='ctx-spaceport-logo-'+String(qid).replace(/[^A-Za-z0-9_-]/g,'');
 const image=new Image();image.crossOrigin='anonymous';image.referrerPolicy='no-referrer';
 image.onload=()=>{
  try{
   if(!map.hasImage(imageId))map.addImage(imageId,image,{pixelRatio:2});
   const collection=state.infrastructure['ports-spaceports'];
   if(!collection?.features)return;
   const targetType=String(properties?.osm_type||''),targetId=String(properties?.osm_id||'');
   let changed=false;
   for(const feature of collection.features){
    const p=feature.properties||{};
    const sameOsm=targetId&&String(p.osm_id||'')===targetId&&(!targetType||String(p.osm_type||'')===targetType),sameEntity=!targetId&&properties?.wikidata&&p.wikidata===properties.wikidata;
    if(sameOsm||sameEntity){
     p.entity_logo_id=imageId;p.entity_logo_verified=true;p.entity_logo_qid=qid;changed=true;break;
    }
   }
   if(changed){
    const source=map.getSource('infra-ports-spaceports');if(source)source.setData(infrastructurePointData(collection));
    ensureInfraGlyph('ports-spaceports',state.layerColors['ports-spaceports']||'#b6b6b6');
   }
  }catch(error){console.warn('Verified spaceport logo marker could not be applied:',error);}
 };
 image.onerror=()=>console.warn('Verified spaceport logo image could not be loaded for map marker.');
 image.src=logoUrl;
}
// Restore logos after a reload without waiting for a click. Bounded to 25 spaceports per session;
// the server caches both verified and unverified answers.
const spaceportLogoResults=new Map();
async function resolveSpaceportMarkerLogos(collection){
 for(const feature of collection?.features||[]){
  const p=feature.properties||{},ids=[p['operator:wikidata']||'',p['owner:wikidata']||'',p['controller:wikidata']||''];
  if(p.entity_logo_id||!ids.some(Boolean))continue;
  const key=ids.join('|');
  if(!spaceportLogoResults.has(key)){
   if(spaceportLogoResults.size>=25)continue;
   spaceportLogoResults.set(key,getJSON('/api/spaceport/logos?operator_qid='+encodeURIComponent(ids[0])+'&owner_qid='+encodeURIComponent(ids[1])+'&controller_qid='+encodeURIComponent(ids[2])).catch(error=>{console.debug('Spaceport logo lookup unavailable',error);return null;}));
  }
  const result=await spaceportLogoResults.get(key),logo=[result?.controller].find(item=>item?.status==='verified'&&item.logo_url);
  if(logo)applySpaceportMapLogo(p,logo.logo_url,logo.qid);
 }
}
async function loadSpaceportLogos(popup,properties){
 const host=popup?.getElement?.()?.querySelector('.spaceport-logo-panel');if(!host)return;
 const ownerQid=properties?.['owner:wikidata']||'',operatorQid=properties?.['operator:wikidata']||'',controllerQid=properties?.['controller:wikidata']||'';
 if(!ownerQid&&!operatorQid&&!controllerQid){host.textContent='No owner, operator or controller Wikidata identifier is present in this source record. No logo is inferred; the default spaceport marker remains.';return;}
 host.textContent='Verifying official entity logos and image licences…';
 try{
  const query='/api/spaceport/logos?owner_qid='+encodeURIComponent(ownerQid)+'&operator_qid='+encodeURIComponent(operatorQid)+'&controller_qid='+encodeURIComponent(controllerQid);
  const result=await getJSON(query);const element=popup?.getElement?.();const panel=element?.querySelector('.spaceport-logo-panel');if(!panel)return;panel.innerHTML='';
  const labels={operator:'Operating entity',owner:'Owner',controller:'Controlling entity'};
  const seen=new Set();
  for(const key of ['operator','owner','controller']){
   const item=result?.[key];if(!item)continue;
   if(item.qid&&seen.has(item.qid))continue;if(item.qid)seen.add(item.qid);
   const block=document.createElement('div');block.className='spaceport-logo-item';
   if(item.status==='verified'&&item.logo_url){
    const img=document.createElement('img');img.src=item.logo_url;img.alt=(item.entity_name||key)+' official logo';img.loading='lazy';img.referrerPolicy='no-referrer';
    const label=document.createElement('span');label.textContent=labels[key]+': '+(item.entity_name||item.qid);
    block.append(img,label);
    if(item.commons_url||item.filename){const source=document.createElement('small');source.textContent='Source: Wikimedia Commons · '+(item.filename||'verified file');block.append(source);}
    if(item.attribution){const credit=document.createElement('small');credit.textContent='Credit: '+item.attribution;block.append(credit);}
    if(item.license){const licence=document.createElement('small');licence.textContent='Licence: '+item.license;block.append(licence);}
   }else{
    block.textContent=labels[key]+': '+(item.entity_name||item.qid||'not identified')+' · '+(item.status==='excluded'?'logo excluded by licence':item.status==='no_verified_logo'?'no verified official logo':'logo verification unavailable');
   }
   panel.append(block);
  }
  if(!panel.childElementCount)panel.textContent='No verified controlling, operating or controller logo was found. The default spaceport marker remains.';
  const markerLogo=[result?.controller].find(item=>item?.status==='verified'&&item.logo_url);
  if(markerLogo)applySpaceportMapLogo(properties,markerLogo.logo_url,markerLogo.qid);
 }catch(error){const panel=popup?.getElement?.()?.querySelector('.spaceport-logo-panel');if(panel)panel.textContent='Entity-logo verification unavailable: '+String(error?.message||error)+'. The default spaceport marker remains.';}
}

function bindInfrastructureClicks(){
 const m=state.map.instance;if(!m||m.__contextInfrastructureClicksBound)return;m.__contextInfrastructureClicksBound=true;
 m.on('click',async e=>{
  const clusterLayers=[...INFRA_KEYS].flatMap(k=>[`infra-${k}-clusters`,`infra-${k}-cluster-icon`,`infra-${k}-cluster-count`,`infra-${k}-neutral-cluster`]).filter(id=>m.getLayer(id));
  const cluster=m.queryRenderedFeatures(e.point,{layers:clusterLayers})[0];
  if(cluster){const source=m.getSource(cluster.layer.source),clusterCount=Number(cluster.properties.point_count)||0,layerKey=String(cluster.layer.source||'').replace(/^infra-/,'').replace(/-clusters$/,'');if(!source)return;const leaves=[];try{for(let offset=0;offset<clusterCount;offset+=500){const limit=Math.min(500,clusterCount-offset),batch=await new Promise((resolve,reject)=>{try{const result=source.getClusterLeaves(cluster.properties.cluster_id,limit,offset);if(result&&typeof result.then==='function')result.then(resolve).catch(reject);else source.getClusterLeaves(cluster.properties.cluster_id,limit,offset,(error,items)=>error?reject(error):resolve(items||[]));}catch(error){reject(error);}});leaves.push(...batch);if(batch.length<limit)break;}}catch(error){notify('Could not retrieve every record in this infrastructure cluster.');return;}const records=leaves.map((feature,index)=>{const p=feature.properties||{},tags=p.tags&&typeof p.tags==='object'?p.tags:{},englishName=p['name:en']||p.name_en||p['official_name:en']||tags['name:en']||tags.name_en||tags['official_name:en'],sourceName=p.name||tags.name||p['name:ru']||tags['name:ru'],name=englishName||sourceName||p.operator||tags.operator||p.ref||p.brand||`OSM ${p.osm_type||''} ${p.osm_id||''}`,languageNote=!englishName&&sourceName?' · source name; English unavailable':'',category=p.amenity||tags.amenity||p.man_made||tags.man_made||p.power||tags.power||p.industrial||tags.industrial||p.natural||tags.natural||p.landuse||tags.landuse||'Infrastructure record';return `<button type="button" class="cluster-record" data-infra-cluster-index="${index}"><span>${escapeHTML(name)}</span><small>${escapeHTML(category+languageNote)}</small></button>`;}).join('');const popup=new maplibregl.Popup({closeButton:true,maxWidth:'360px'}).setLngLat(cluster.geometry.coordinates).setHTML(`<div class="cluster-inspector"><b>${clusterCount} infrastructure records</b><div class="cluster-record-list">${records||'<small>No individual records returned.</small>'}</div><button type="button" class="btn subtle small" data-infra-cluster-zoom>ZOOM TO CLUSTER</button></div>`);popup.addTo(m);popup.getElement().querySelectorAll('[data-infra-cluster-index]').forEach(button=>button.addEventListener('click',event=>{event.preventDefault();event.stopPropagation();const feature=leaves[Number(button.dataset.infraClusterIndex)];if(feature){popup.remove();state.map.lastPopupLngLat=feature.geometry?.coordinates||cluster.geometry.coordinates;const itemPopup=renderLayerPopup({...feature.properties,geometry_type:feature.properties?.source_geometry_type||feature.geometry?.type},layerKey);if(layerKey==='ports-spaceports')loadSpaceportLogos(itemPopup,feature.properties);}}));popup.getElement().querySelector('[data-infra-cluster-zoom]')?.addEventListener('click',()=>{source.getClusterExpansionZoom(cluster.properties.cluster_id,(error,zoom)=>{if(!error){popup.remove();m.easeTo({center:cluster.geometry.coordinates,zoom:Math.min(zoom,16)});}});});return;}
  const ids=[...INFRA_KEYS].flatMap(k=>[`infra-${k}-line`,`infra-${k}-point`,`infra-${k}-fill`,`infra-${k}-symbol`,`infra-${k}-neutral`,`infra-${k}-entity-logo`]).filter(id=>m.getLayer(id));
  if(!ids.length)return;const f=m.queryRenderedFeatures(e.point,{layers:ids})[0];if(!f)return;
  state.map.lastPopupLngLat=e.lngLat.toArray();const layerKey=f.properties?.layer||String(f.layer?.source||'').replace(/^infra-/,'').replace(/-shapes$/,'');const popup=renderLayerPopup({...f.properties,geometry_type:f.properties?.source_geometry_type||f.geometry?.type},layerKey);if(layerKey==='ports-spaceports')loadSpaceportLogos(popup,f.properties);
 });
 const hoverLayers=[...INFRA_KEYS].flatMap(k=>[`infra-${k}-line`,`infra-${k}-point`,`infra-${k}-fill`,`infra-${k}-symbol`,`infra-${k}-clusters`,`infra-${k}-cluster-icon`,`infra-${k}-cluster-count`,`infra-${k}-neutral`,`infra-${k}-neutral-cluster`,`infra-${k}-entity-logo`]).filter(id=>m.getLayer(id));for(const id of hoverLayers){m.on('mouseenter',id,()=>{m.getCanvas().style.cursor='pointer';});m.on('mouseleave',id,()=>{m.getCanvas().style.cursor=state.map.mode==='radius'?'crosshair':'grab';});}
}
// ---------- Data feeds ----------
function normalise(kind, result) { state.feeds[kind] = Array.isArray(result.items) ? result.items : []; return result; }
function eventTitle(item) {
  if (item.kind === 'earthquake') return `${item.title || 'Earthquake'} · M${item.magnitude ?? '—'}`;
  if (item.kind === 'aircraft') return `${item.callsign || item.registration || item.id || 'Aircraft'} · ${item.aircraft_type || 'Aircraft'}`;
  if (item.kind === 'satellite') return item.name || 'Space station';
  return item.title || item.headline || item.kind;
}
function isTracked(item){return state.trackedAssetKey===assetKey(item);}
function trackedAssetRecord(){return [...(state.feeds.aircraft||[]),...(state.feeds.satellite||[]),...Object.values(state.pinnedAssetData||{})].find(item=>assetKey(item)===state.trackedAssetKey)||null;}
function updateTrackingControl(){const button=$('stop-active-tracking');if(!button)return;button.hidden=!state.trackedAssetKey;const item=trackedAssetRecord();const label=item?(item.kind==='aircraft'?(item.callsign||item.registration||item.id):item.name||item.id):'saved target';button.textContent='STOP TRACKING · '+String(label||'SAVED TARGET').slice(0,28);}
function clearTracking(announce=true){if(!state.trackedAssetKey)return;state.trackedAssetKey=null;LOCAL.removeItem('context.trackedAssetKey');updateTrackingControl();if(announce)notify('Asset tracking stopped.');}
function toggleTracking(item){state.trackedAssetKey=isTracked(item)?null:assetKey(item);if(state.trackedAssetKey)LOCAL.setItem('context.trackedAssetKey',state.trackedAssetKey);else LOCAL.removeItem('context.trackedAssetKey');if(state.trackedAssetKey&&Number.isFinite(Number(item.lat))&&Number.isFinite(Number(item.lon)))state.map.instance?.easeTo({center:[Number(item.lon),Number(item.lat)],duration:650});updateTrackingControl();showItem(item);notify(state.trackedAssetKey?'Following selected asset.':'Asset tracking stopped.');}
function showItem(item) {
  const detail = item.kind === 'earthquake' ? `${item.place || 'Location unavailable'} · Magnitude ${item.magnitude ?? '—'} · Depth ${item.depth_km ?? '—'} km`
    : item.kind === 'weather-alert' ? `${TERRESTRIAL_LABELS[terrestrialEventLayer(item)]||'Unclassified alert'} · ${item.area || 'United States'} · ${item.severity || 'Unknown severity'} · Source: ${item.source||'Not supplied'} · Expires ${safeDate(item.expires)}`
      : item.kind === 'conflict-event' ? `${item.country || ''} · ${item.event_type || 'Candidate event'} · ${item.date || 'Date unavailable'} · ${item.place || ''}`
        : item.kind === 'aircraft' ? `${item.registration || ''} · ${item.aircraft_type || 'Aircraft'} · ${item.altitude_ft ?? 'Altitude unavailable'} ft · ${item.ground_speed_kt ?? '—'} kt · Classification: ${aircraftClassName(classifyAircraft(item))} · Role: ${aircraftRole(item)}`
          : item.kind === 'satellite' ? `${item.id || ''} · Calculated orbital position from public elements`
            : `${TERRESTRIAL_LABELS[terrestrialEventLayer(item)]||item.category||'Natural event'} · Source: ${item.source||'Not supplied'}`;
  if (Number.isFinite(Number(item.lat)) && Number.isFinite(Number(item.lon))) updateMapCentre(Number(item.lat), Number(item.lon), false);
  const host = $('map-center-detail');
  if(host?.parentElement)host.parentElement.hidden=false;
  const pinKinds=['aircraft','satellite'].includes(item.kind);
  state.map.selectedAssetKey=pinKinds?assetKey(item):null;
  if(host){if(pinKinds)host.dataset.selectedAssetKey=assetKey(item);else delete host.dataset.selectedAssetKey;
 const category=item.kind==='satellite'?classifyOrbitalObject(item):null,assetLabel=item.kind==='aircraft'?'AIRCRAFT':category==='stations'?'SPACE STATION':category==='spacecraft'?'SPACECRAFT':'ORBITAL OBJECT';
 const descriptions={stations:'Permanent orbital station or station module. Visiting vehicles are classified and displayed separately.',spacecraft:'Crewed or uncrewed transport spacecraft. Docking status is not inferred from orbital proximity.',communications:'Communications satellite used for broadband, broadcast, relay or mobile connectivity.',weather:'Meteorological or Earth-observation satellite used for weather, imaging or environmental monitoring.',navigation:'Satellite supporting positioning, navigation or timing services.',science:'Scientific or technology mission satellite; mission-specific details require a credible source record.',military:'Defence-associated classification; public catalogue labels do not establish mission capability.',other:'Satellite mission category is unclassified from the available public catalogue metadata.'};
 const desc=category==='science'&&/DUPLEX/i.test(item.name||'')?'Dual Propulsion Experiment (DUPLEX), a 6U CubeSat developed by CU Aerospace. NASA reports that it tests two micropropulsion systems: a fiber-fed pulsed plasma thruster and a monofilament vaporization propulsion system. It deployed from the International Space Station on 2 December 2025.':category?descriptions[category]:'';
 const stationComplex=category==='stations'?(/TIANHE|WENTIAN|MENGTIAN|CSS|TIANGONG/i.test(item.name||'')?'Tiangong':'ISS'):'';const stationParts=category==='stations'?state.feeds.satellite.filter(x=>String(x.id)!==String(item.id)&&classifyOrbitalObject(x)==='stations'&&(stationComplex==='Tiangong'?/TIANHE|WENTIAN|MENGTIAN|CSS|TIANGONG/i.test(x.name):/ISS|ZARYA|NAUKA|POISK|ZVEZDA|UNITY|DESTINY|HARMONY|TRANQUILITY|COLUMBUS|KIBO|QUEST|PIRS|RASSVET/i.test(x.name))).map(x=>x.name).slice(0,12):[];const stationRelation=category==='stations'?'<p class="orbital-description">Complex: '+stationComplex+'. Related station catalogue records: '+(stationParts.length?stationParts.map(escapeHTML).join(' · '):'No additional module records currently loaded')+'.</p>':'';const refLinks=category==='science'&&/DUPLEX/i.test(item.name||'')?'<a href="https://www.nasa.gov/centers-and-facilities/ames/nasas-two-in-one-satellite-propulsion-demo-begins-in-space-test/" target="_blank" rel="noopener noreferrer">NASA Ames — DUPLEX in-space propulsion test</a> · <a href="https://www.cuaerospace.com/news/press-release-awards-events/details/cu-aerospace-duplex-satellite-headed-to-the-iss-on-spacex-ng-23-mission" target="_blank" rel="noopener noreferrer">CU Aerospace — DUPLEX mission</a>':category==='stations'?'<a href="https://www.nasa.gov/international-space-station/" target="_blank" rel="noopener noreferrer">NASA — International Space Station</a> · <a href="https://www.cmse.gov.cn/" target="_blank" rel="noopener noreferrer">China Manned Space Agency</a>':category==='spacecraft'?'<a href="https://www.nasa.gov/?s=Commercial+Crew" target="_blank" rel="noopener noreferrer">NASA — Commercial Crew missions</a> · <a href="https://www.nasa.gov/international-space-station/" target="_blank" rel="noopener noreferrer">NASA — ISS visiting vehicles</a>':category==='communications'?'<a href="https://celestrak.org/NORAD/elements/table.php?GROUP=GEO" target="_blank" rel="noopener noreferrer">CelesTrak — GEO satellites</a> · <a href="https://celestrak.org/NORAD/elements/table.php?GROUP=STARLINK" target="_blank" rel="noopener noreferrer">CelesTrak — Starlink catalogue</a>':category==='weather'?'<a href="https://www.nesdis.noaa.gov/our-satellites" target="_blank" rel="noopener noreferrer">NOAA — Operational satellites</a> · <a href="https://www.earthdata.nasa.gov/" target="_blank" rel="noopener noreferrer">NASA Earthdata</a>':category==='navigation'?'<a href="https://www.gps.gov/" target="_blank" rel="noopener noreferrer">GPS.gov</a> · <a href="https://www.esa.int/Applications/Satellite_navigation/Galileo" target="_blank" rel="noopener noreferrer">ESA — Galileo</a>':category==='science'?'<a href="https://science.nasa.gov/" target="_blank" rel="noopener noreferrer">NASA Science</a> · <a href="https://celestrak.org/NORAD/elements/" target="_blank" rel="noopener noreferrer">CelesTrak GP/OMM catalogue</a>':category==='military'?'<a href="https://celestrak.org/NORAD/elements/table.php?GROUP=MILITARY" target="_blank" rel="noopener noreferrer">CelesTrak — public military satellite group</a>':'<a href="https://celestrak.org/NORAD/elements/" target="_blank" rel="noopener noreferrer">CelesTrak GP/OMM catalogue</a>';
 const aircraftFacts=item.kind==='aircraft'?(()=>{
  const fields=[['Registration',item.registration],['Manufacturer',item.manufacturer],['Model',item.model||item.aircraft_model],['ICAO designator',item.icao_designator||item.aircraft_type],['Aircraft description',item.description],['Role',aircraftRole(item)],['Operator',item.operator],['Operating country',item.operating_country],['Registration country',item.registration_country],['Classification',aircraftClassName(classifyAircraft(item))],['Metadata confidence',aircraftMetadataConfidence(item)],['Source',item.source],['Observed',item._contextSeenAt?new Date(item._contextSeenAt).toLocaleString():null]];
  const rows=fields.filter(([,value])=>value!==undefined&&value!==null&&String(value).trim()!=='').map(([label,value])=>'<span>'+escapeHTML(label)+'</span><b>'+escapeHTML(value)+'</b>').join('');
  const flag=countryFlagEmoji(item.operating_country_code);
  return '<div class="orbital-inspector-grid">'+rows+'</div>'+(flag?'<p class="orbital-description">Operating-country flag: '+flag+' · '+escapeHTML(item.operating_country||item.operating_country_code)+'</p>':'<p class="orbital-description">Operating country not verified in the available aircraft record; no flag is displayed. Registration country is shown separately when supplied.</p>');
 })():'';
 const facts=item.kind==='aircraft'?aircraftFacts:item.kind==='satellite'?'<div class="orbital-inspector-grid"><span>Category</span><b>'+escapeHTML(category)+'</b><span>NORAD ID</span><b>'+escapeHTML(item.id||'Unavailable')+'</b><span>Altitude</span><b>'+escapeHTML(Number.isFinite(Number(item.altitudeKm))?number(item.altitudeKm,1)+' km':'Unavailable')+'</b><span>Element age</span><b>'+escapeHTML(item.elementAgeHours!=null?number(item.elementAgeHours,1)+' hours':'Unavailable')+'</b><span>Position</span><b>Locally calculated from public orbital elements</b></div><p class="orbital-description">'+escapeHTML(desc)+'</p>'+stationRelation+'<p class="orbital-reference-links">'+refLinks+'</p>':'';
 const url=safeHttpUrl(item.url);host.innerHTML='<div class="map-selection-heading"><b>'+(item.kind==='aircraft'?countryFlagEmoji(item.operating_country_code)+' ':'')+escapeHTML(eventTitle(item))+'</b><span>'+escapeHTML(assetLabel)+'</span></div><div>'+escapeHTML(detail)+'</div>'+facts+(url?'<p><a href="'+escapeAttr(url)+'" target="_blank" rel="noopener noreferrer">OPEN SOURCE RECORD</a></p>':'')+(pinKinds?'<div class="asset-actions"><button id="pin-selected-asset" class="btn subtle small" type="button">'+(isPinned(item)?'UNPIN ':'PIN ')+assetLabel+'</button><button id="track-selected-asset" class="btn subtle small" type="button">'+(isTracked(item)?'STOP TRACKING':'TRACK '+assetLabel)+'</button><button id="clear-asset-pins" class="btn subtle small" type="button">CLEAR ALL PINS</button></div>':'');
 if(pinKinds){$('pin-selected-asset').addEventListener('click',()=>{togglePinned(item);$('pin-selected-asset').textContent=(isPinned(item)?'UNPIN ':'PIN ')+assetLabel;});$('track-selected-asset').addEventListener('click',()=>toggleTracking(item));$('clear-asset-pins').addEventListener('click',()=>{state.pinnedAssets=[];state.pinnedAssetData={};LOCAL.setItem('context.pinnedAssets','[]');LOCAL.setItem('context.pinnedAssetData','{}');renderMap();renderLayerControls();notify('All asset pins cleared.');$('pin-selected-asset').textContent='PIN '+assetLabel;});}}
  notify(`${eventTitle(item)} · ${detail}`);
}
async function openEventReport(item){
 const dlg=$('conflict-report-dialog'),kind=item.kind;
 const labels={'conflict-event':'Conflict event',earthquake:'Earthquake','natural-event':'Natural event','weather-alert':'Weather event'};
 $('conflict-report-title').textContent=item.title||eventTitle(item)||labels[kind]||'Event details';
 let facts=[];
 if(kind==='conflict-event')facts=[['Country',item.country],['Location',item.place],['Date',item.date],['Event type',item.event_type],['Actors',[item.actor1,item.actor2].filter(Boolean).join(' · ')],['Fatalities',item.fatalities],['Source status',item.code_status],['Dataset',item.source||'UCDP']];
 else if(kind==='earthquake')facts=[['Location',item.place],['Magnitude',item.magnitude],['Depth (km)',item.depth_km],['Time',safeDate(item.time)],['Coordinates',Number.isFinite(Number(item.lat))&&Number.isFinite(Number(item.lon))?`${item.lat}, ${item.lon}`:null],['Source',item.source||'USGS']];
 else if(kind==='weather-alert')facts=[['Event type',TERRESTRIAL_LABELS[terrestrialEventLayer(item)]||'Unclassified alert'],['Area',item.area],['Severity',item.severity],['Headline',item.title],['Effective',safeDate(item.effective||item.sent)],['Expires',safeDate(item.expires)],['Source',item.source||'Source not supplied']];
 else facts=[['Event type',TERRESTRIAL_LABELS[terrestrialEventLayer(item)]||item.category||'Unclassified event'],['Location',item.place||item.area],['Time',safeDate(item.time)],['Coordinates',Number.isFinite(Number(item.lat))&&Number.isFinite(Number(item.lon))?`${item.lat}, ${item.lon}`:null],['Map position method',item.position_method?'Representative point from '+String(item.position_method).replaceAll('-',' '):null],['Source',item.source||'Source not supplied']];
 facts=facts.filter(x=>x[1]!==undefined&&x[1]!==null&&String(x[1])!=='');
 const caveat=kind==='conflict-event'?'Structured conflict records are source-reported dataset entries and may be provisional; they are not necessarily independently verified real-time reports.':kind==='weather-alert'?'Weather alerts are source-issued notices. Geographic coverage and update frequency vary by issuing authority.':'Event details reflect the source record; related publisher reporting is separate and is not independent confirmation.';
 const sourceUrl=safeHttpUrl(item.url);
 $('conflict-report-body').innerHTML=`<div class="detail-grid">${facts.map(([k,v])=>`<span>${escapeHTML(k)}</span><span>${escapeHTML(v)}</span>`).join('')}</div><p class="report-caveat">${caveat}</p>${sourceUrl?`<p><a target="_blank" rel="noopener" href="${escapeAttr(sourceUrl)}">OPEN SOURCE RECORD ↗</a></p>`:''}`;
 $('conflict-related-news').innerHTML='<div class="empty-state">Searching for event-specific publisher coverage…</div>';$('conflict-news-status').textContent='';if(!dlg.open)dlg.showModal();
 const q=[item.title,item.event_type,item.category,item.country,item.place,item.area,item.region].filter(Boolean).join(' ');
 try{const d=await getJSON(`/api/news-rss?q=${encodeURIComponent(q||eventTitle(item)||labels[kind]||'event')}&window=7d`);const host=$('conflict-related-news'),articles=(d.items||[]).filter(article=>safeHttpUrl(article.url));$('conflict-news-status').textContent=`${articles.length} publisher results · ${d.source||'News search'} · 7-day window`;host.replaceChildren();if(!articles.length){host.innerHTML='<div class="empty-state">No related publisher reporting was found for this event in the selected search window.</div>';return;}for(const article of articles.slice(0,12)){const card=document.createElement('div');card.className='conflict-news-item';const link=document.createElement('a');link.href=safeHttpUrl(article.url);link.target='_blank';link.rel='noopener noreferrer';link.textContent=article.title||'Untitled article';const meta=document.createElement('small');meta.textContent=`${article.domain||article.source_name||'Publisher'} · ${safeDate(article.seendate)}`;card.append(link,meta);host.append(card);}}
 catch(e){$('conflict-news-status').textContent='Related coverage unavailable';$('conflict-related-news').innerHTML=`<div class="empty-state">Publisher search failed: ${escapeHTML(e.message)}</div>`;}
}
$('close-conflict-report').addEventListener('click',()=>$('conflict-report-dialog').close());
function aircraftClassName(kind) {
  return ({aircraftCommercial:'Commercial',aircraftPrivate:'Private',aircraftMilitary:'Military',aircraftMilitaryCargo:'Military · cargo / transport',aircraftMilitaryBomber:'Military · bomber',aircraftMilitaryFighter:'Military · fighter',aircraftMilitaryDrone:'Military · drone',aircraftMilitaryOther:'Military · other role',aircraftUnknown:'Unknown'})[kind] || 'Unknown';
}
function renderStream() { renderEventStream(); }
async function loadCoreFeeds() {
  const status = $('map-center-detail'); if (status) status.textContent = 'Refreshing core event feeds…';
  const warnings=[],summaries=[];
  const tasks = [
    ['/api/earthquakes', 'earthquake', 'metric-quakes', 'USGS earthquakes'],
    ['/api/natural-events', 'natural-event', 'metric-natural', 'NASA EONET natural events'],
    ['/api/weather-alerts', 'weather-alert', 'metric-alerts', 'Weather alerts (Uganda DMS / GDACS / NOAA)']
  ];
  await Promise.all(tasks.map(async ([url, kind, metric, label]) => {
    try {
      const d = await getJSON(url);
      if(d.status==='unavailable'||d.status==='error'){
        const message=d.error||d.warning||'Provider unavailable and no cached records exist.';
        warnings.push(label+' unavailable: '+message);summaries.push(label+': unavailable');
        $(metric).textContent='Unavailable';$(metric).title=message;return;
      }
      normalise(kind, d);$(metric).textContent=fmt(d.count ?? d.items?.length);
      const cacheState=d.cache||d.status||'loaded',providerErrors=Array.isArray(d.provider_errors)?d.provider_errors:[];
      if(d.cache==='stale'||d.status==='stale'||d.status==='partial'||providerErrors.length){
        const message=d.warning||providerErrors.join(' · ')||'One or more providers returned partial data.';
        warnings.push(label+' has stale or partial data.');
        summaries.push(label+': '+cacheState+' · '+fmt(d.count ?? d.items?.length)+' records · partial/stale');$(metric).title=message;
      }else{
        summaries.push(label+': '+cacheState+' · '+fmt(d.count ?? d.items?.length)+' records');
        $(metric).title=cacheState==='fresh'?'Reused fresh local cache':'';
      }
    } catch (e) {
      console.warn(url, e);warnings.push(label+' unavailable: '+String(e?.message||e));
      summaries.push(label+': failed');$(metric).textContent='Unavailable';$(metric).title=String(e?.message||e);
    }
  }));
  state.loaded.core = true;$('updated-at').textContent = new Date().toLocaleTimeString('en-GB', { hour12: false });
  renderEventStream(); renderMap();void refreshOperationalCounters(true);
  if (status && !status.dataset.userSelection) status.textContent = warnings.length?'Event feeds refreshed with source limitations: '+warnings.join(' · '):'Event feeds refreshed. Select a record for details.';
  return {status:warnings.length?'warning':'complete',detail:summaries.join(' · ')};
}
async function loadConflicts(force = false) {
  if (state.loaded.conflicts && !force) return {status:'complete',detail:'UCDP candidate snapshot already loaded in this session.'};
  if($('metric-conflicts'))$('metric-conflicts').textContent = '…';
  try {
    const d = await getJSON('/api/conflicts');
    if(d?.status==='unavailable'||d?.status==='error')throw new Error(d.error||'UCDP provider unavailable.');
    normalise('conflict-event', d); trackNewConflictRecords(state.feeds['conflict-event']); state.loaded.conflicts = true;
    if($('metric-conflicts'))$('metric-conflicts').textContent = fmt(d.count);renderEventStream(); renderMap();
    if ($('map-center-detail')) $('map-center-detail').textContent = d.coverage || 'UCDP candidate records loaded.';
    const stale=d.cache==='stale'||d.status==='stale'||d.status==='partial';
    return {status:stale?'warning':'complete',detail:'UCDP '+(d.cache||d.status||'loaded')+' · '+fmt(d.count||0)+' candidate records'+(stale?' · stale/partial source data':'')};
  } catch (e) {
    $('metric-conflicts').textContent = 'Unavailable';
    if ($('map-center-detail')) $('map-center-detail').textContent = 'Conflict dataset unavailable: '+e.message;
    return {status:'failed',detail:'UCDP conflict snapshot unavailable: '+String(e?.message||e)};
  }
}

async function loadWeatherForCoordinates(lat,lon,label='Selected location'){const la=Number(lat),lo=Number(lon);if(!Number.isFinite(la)||!Number.isFinite(lo))throw new Error('Invalid location coordinates.');$('weather-summary').innerHTML='<div class="empty-state">Retrieving point forecast…</div>';try{const d=await getJSON(`/api/weather?lat=${encodeURIComponent(la)}&lon=${encodeURIComponent(lo)}`),cur=d.data.current||{},daily=d.data.daily||{},max=daily.temperature_2m_max?.[0],min=daily.temperature_2m_min?.[0];$('weather-summary').innerHTML=`<div class="weather-main"><div class="weather-temp">${cur.temperature_2m??'—'}°</div><div><div class="weather-desc">${weatherText(cur.weather_code)}</div><div class="weather-desc">Feels like ${cur.apparent_temperature??'—'}°</div></div></div><div class="weather-details">${cur.relative_humidity_2m??'—'}% humidity · Wind ${cur.wind_speed_10m??'—'} km/h · Gusts ${cur.wind_gusts_10m??'—'} km/h<br>Today ${min??'—'}° / ${max??'—'}° · Rain chance ${daily.precipitation_probability_max?.[0]??'—'}%</div><div class="small-status">${escapeHTML(label)} · ${la.toFixed(3)}, ${lo.toFixed(3)} · ${escapeHTML(cur.time||'')}</div>`;return d;}catch(e){$('weather-summary').innerHTML=`<div class="empty-state">Weather unavailable: ${escapeHTML(e.message)}</div>`;throw e;}}
async function searchWeatherLocation(){const q=$('weather-location-query').value.trim(),status=$('weather-location-status');if(!q){status.textContent='Enter a place name or coordinates.';return;}status.textContent='Searching geographical names…';try{let lat,lon,label=q;const pair=q.match(/^\s*(-?\d+(?:\.\d+)?)\s*[,;]\s*(-?\d+(?:\.\d+)?)\s*$/);if(pair){lat=Number(pair[1]);lon=Number(pair[2]);if(Math.abs(lat)>90||Math.abs(lon)>180)throw new Error('Coordinates are outside valid latitude/longitude ranges.');}else{const r=await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=8&language=en&format=json`);if(!r.ok)throw new Error(`Geocoding service returned ${r.status}.`);const d=await r.json();if(!d.results?.length)throw new Error('No matching locations found.');const x=d.results[0];lat=x.latitude;lon=x.longitude;label=[x.name,x.admin1,x.country].filter(Boolean).join(', ');}await loadWeatherForCoordinates(lat,lon,label);navigateMapTo(lat,lon,8,label);status.textContent=`Forecast loaded for ${label}.`;}catch(e){status.textContent=`Location search failed: ${e.message}`;}}
$('weather-location-search')?.addEventListener('click',searchWeatherLocation);$('weather-location-query')?.addEventListener('keydown',e=>{if(e.key==='Enter')searchWeatherLocation();});
async function loadWeatherAtCenter(){
 const{lat,lon}=state.map;
 try{const result=await loadWeatherForCoordinates(lat,lon,'Map centre');return {status:result?.cache==='stale'||result?.status==='stale'?'warning':'complete',detail:'Open-Meteo point forecast '+(result?.cache||result?.status||'loaded')+' for map centre.'};}
 catch(error){return {status:'failed',detail:'Open-Meteo point forecast failed: '+String(error?.message||error)};}
}

function weatherText(code) { const codes = {0:'Clear sky',1:'Mainly clear',2:'Partly cloudy',3:'Overcast',45:'Fog',48:'Depositing rime fog',51:'Light drizzle',53:'Drizzle',55:'Dense drizzle',61:'Slight rain',63:'Rain',65:'Heavy rain',71:'Slight snow',73:'Snow',75:'Heavy snow',80:'Rain showers',81:'Rain showers',82:'Violent rain showers',95:'Thunderstorm',96:'Thunderstorm with hail',99:'Thunderstorm with hail'}; return codes[code] || 'Weather conditions'; }
$('refresh-events').addEventListener('click', async () => { await loadCoreFeeds(); await loadConflicts(true); renderEventStream(); });
$('refresh-all').addEventListener('click', () => {
  const view = document.querySelector('.view.active')?.id;
  if (view === 'view-overview') { loadCoreFeeds(); loadConflicts(true); if (state.layerEnabled.satellite) loadSatellites(); }
  else if (view === 'view-statistics') loadStats($('stats-country').value, 'indicator-grid');
  
  else if (view === 'view-news') searchNews();
  else if (view === 'view-finances') { loadCurrencyPage(true); }
  else if (view === 'view-commodities') loadCommodities(true);
  else if (view === 'view-research') loadSavedDomainQueries();
});
$('aircraft-query-radius')?.addEventListener('change',()=>{});

// ---------- Country and statistical indicators ----------
async function loadCountries() {
  try {
    const d = await getJSON('/api/countries'); state.countries = d.items || []; state.loaded.countries = true;
    filterCountryOptions();
    $('stats-country').value = state.countries.some(c => c.code === 'UGA') ? 'UGA' : 'WLD';
  } catch (e) { console.warn('Country metadata unavailable', e); }
}
function filterCountryOptions() {
  const q = ($('stats-country-search')?.value || '').trim().toLowerCase();
  const current = $('stats-country').value || 'WLD';
  const matches = state.countries.filter(c => !q || c.name.toLowerCase().includes(q) || c.code.toLowerCase() === q);
  $('stats-country').innerHTML = '<option value="WLD">World</option>' + matches.map(c => `<option value="${escapeAttr(c.code)}">${escapeHTML(c.name)}</option>`).join('');
  $('stats-country').value = current === 'WLD' || matches.some(c => c.code === current) ? current : 'WLD';
}
const indicatorIcons = { 'Population':'POPULATION', 'GDP, current US$':'GDP', 'GDP per capita, current US$':'GDP / PERSON', 'GDP growth':'GROWTH', 'Inflation, consumer prices':'INFLATION', 'Unemployment':'LABOUR', 'Life expectancy at birth':'LIFE EXPECTANCY', 'Under-five mortality':'HEALTH', 'Current health expenditure':'HEALTH SPENDING', 'Renewable energy consumption':'RENEWABLES', 'Access to electricity':'ELECTRICITY', 'CO₂ emissions per capita':'EMISSIONS', 'Forest area':'FORESTS', 'Agricultural freshwater withdrawals':'WATER', 'Individuals using the Internet':'CONNECTIVITY', 'Adult literacy rate':'LITERACY', 'Urban population':'URBANISATION', 'Fertility rate':'FERTILITY', 'Agriculture value added':'AGRICULTURE', 'Food production index':'FOOD PRODUCTION', 'Arable land':'ARABLE LAND', 'Cereal yield':'CEREAL YIELD', 'Agricultural land':'AGRICULTURAL LAND', 'Exports of goods and services':'EXPORTS', 'Imports of goods and services':'IMPORTS', 'Central government debt':'PUBLIC DEBT', 'Maternal mortality ratio':'MATERNAL HEALTH', 'Physicians':'HEALTHCARE', 'Energy use per capita':'ENERGY USE / PERSON','Energy use (derived total)':'TOTAL ENERGY USE', 'Renewable electricity output':'RENEWABLE ELECTRICITY' };
function formatIndicator(metric) {
  if (!metric.latest) return metric.error ? 'Retrieval failed' : 'No published value';
  const v = metric.latest.value;
  if (metric.id === 'SP.POP.TOTL') return compact(v);
  if (metric.id === 'NY.GDP.MKTP.CD' || metric.id === 'NV.AGR.TOTL.CD') return compact(v, '$');
  if (metric.id === 'NY.GDP.PCAP.CD') return '$' + number(v, 0);
  return `${number(v, 2)}${metric.unit.startsWith('%') ? '%' : ''}`;
}
function renderIndicators(data, hostId, chartId, chartSelectId, countryName) {
  const host = $(hostId); host.replaceChildren();
  if (!data.metrics?.length) { host.innerHTML = '<div class="panel empty-state">No indicators were returned.</div>'; return; }
  for (const m of data.metrics) {
    const card = document.createElement('article'); card.className = 'panel indicator-card';
    const cat = document.createElement('div'); cat.className = 'indicator-category'; cat.textContent = indicatorIcons[m.label] || m.category.toUpperCase();
    const label = document.createElement('div'); label.className = 'indicator-label'; label.textContent = m.label;
    const value = document.createElement('div'); value.className = 'indicator-value'; value.textContent = formatIndicator(m);
    const year = document.createElement('div'); year.className = 'indicator-year'; year.textContent = m.latest ? `${m.latest.year} · ${m.unit}` : (m.error ? `Source error · ${m.error}` : 'No reported observation');
    const source = document.createElement('a'); source.className = 'indicator-source'; source.textContent = (m.source_status === 'stale' ? 'Cached source: ' : 'Source: ') + (m.source || 'Not specified'); source.href = m.source_url || '#'; source.target = '_blank'; source.rel = 'noopener noreferrer'; source.title = m.source_note || m.source || '';
    card.append(cat, label, value, year, source); host.appendChild(card);
  }
  const select = $(chartSelectId);
  let selectedMetric=data.metrics.find(m=>m.id===select.value);
  if(!selectedMetric){selectedMetric=data.metrics[0];select.value=selectedMetric.id;}
  drawIndicatorChart(selectedMetric, chartId, countryName);
  select.onchange = () => drawIndicatorChart(data.metrics.find(m => m.id === select.value), chartId, countryName);
}
function svgNode(tag, attrs={}) { const el=document.createElementNS('http://www.w3.org/2000/svg',tag); for(const [k,v] of Object.entries(attrs)) el.setAttribute(k,String(v)); return el; }
function renderIndicatorSourceNote(host,metric){const panel=host?.parentElement;if(!panel)return;panel.querySelector('.indicator-source-note')?.remove();if(!metric)return;const note=document.createElement('div');note.className='indicator-source-note';note.textContent=metric.source_note||('Source: '+(metric.source||'Not specified'));panel.appendChild(note);}
function drawIndicatorChart(metric, hostId, countryName) {
  const host = $(hostId); host.replaceChildren();
  if (!metric || !metric.series?.length) { host.innerHTML = `<div class="empty-state">${metric?.error ? 'Provider error: '+escapeHTML(metric.error) : 'No historical observations are available for this indicator.'}</div>`; renderIndicatorSourceNote(host,metric); return; }
  const series=metric.series.filter(x=>Number.isFinite(Number(x.value)));if(!series.length){host.innerHTML='<div class="empty-state">No numeric observations are available for this indicator.</div>';renderIndicatorSourceNote(host,metric);return;}
  const w=1000,h=300,pad={l:128,r:34,t:20,b:58},values=series.map(x=>Number(x.value));
  let min=Math.min(...values),max=Math.max(...values);if(min===max){min-=1;max+=1;}
  const pts=series.map((p,i)=>({x:pad.l+(i/Math.max(1,series.length-1))*(w-pad.l-pad.r),y:pad.t+(1-(Number(p.value)-min)/(max-min))*(h-pad.t-pad.b),year:p.year,value:p.value}));
  const line=pts.map((p,i)=>`${i?'L':'M'}${p.x},${p.y}`).join(' ');
  const svg=svgNode('svg',{class:'statistics-chart-svg',viewBox:`0 0 ${w} ${h}`,role:'img','aria-label':`${metric.label} in ${countryName}; horizontal axis year; vertical axis ${metric.unit}`});
  const formatAxis=value=>Math.abs(value)>=10000?new Intl.NumberFormat('en-US',{notation:'compact',maximumSignificantDigits:3}).format(value):Number(value).toLocaleString('en-US',{maximumFractionDigits:2});
  for(let i=0;i<5;i++){const y=pad.t+i*(h-pad.t-pad.b)/4,val=max-i*(max-min)/4;svg.appendChild(svgNode('line',{x1:pad.l,x2:w-pad.r,y1:y,y2:y,stroke:'#30382b','stroke-width':1}));const tick=svgNode('text',{x:pad.l-12,y:y+4,fill:'#a0a896','font-size':12,'text-anchor':'end'});tick.textContent=formatAxis(val);svg.appendChild(tick);}
  svg.appendChild(svgNode('path',{d:line,fill:'none',stroke:'#c8a64b','stroke-width':3,'stroke-linecap':'round','stroke-linejoin':'round'}));
  for(const p of pts){const c=svgNode('circle',{cx:p.x,cy:p.y,r:4,fill:'#3dbb70',stroke:'#10140f','stroke-width':1,tabindex:0});const title=svgNode('title',{});title.textContent=`${p.year}: ${Number(p.value).toLocaleString('en-US')} ${metric.unit}`;c.appendChild(title);svg.appendChild(c);}
  for(const p of [pts[0],pts[Math.floor(pts.length/2)],pts[pts.length-1]]){const t=svgNode('text',{x:p.x,y:h-23,fill:'#a0a896','font-size':12,'text-anchor':'middle'});t.textContent=p.year;svg.appendChild(t);}
  const xLabel=svgNode('text',{x:(pad.l+w-pad.r)/2,y:h-4,fill:'#c0c6b9','font-size':13,'text-anchor':'middle'});xLabel.textContent='Year';svg.appendChild(xLabel);
  const yLabel=svgNode('text',{x:20,y:h/2,fill:'#c0c6b9','font-size':13,'text-anchor':'middle',transform:`rotate(-90 20 ${h/2})`});yLabel.textContent=metric.unit;svg.appendChild(yLabel);
  host.appendChild(svg);renderIndicatorSourceNote(host,metric);const titleId=hostId==='indicator-chart'?'chart-title':'country-chart-title';if($(titleId))$(titleId).textContent=`${metric.label} · ${countryName}`;
}
const countryMemberships={
 EAC:{label:'East African Community',url:'https://www.eac.int/overview-of-eac',members:new Set(['BDI','COD','KEN','RWA','SOM','SSD','TZA','UGA'])},
 AU:{label:'African Union',url:'https://au.int/en/AU_Member_States',members:new Set(['DZA','AGO','BEN','BWA','BFA','BDI','CPV','CMR','CAF','TCD','COM','COG','CIV','COD','DJI','EGY','GNQ','ERI','SWZ','ETH','GAB','GMB','GHA','GIN','GNB','KEN','LSO','LBR','LBY','MDG','MWI','MLI','MRT','MUS','MAR','MOZ','NAM','NER','NGA','RWA','ESH','STP','SEN','SYC','SLE','SOM','ZAF','SSD','SDN','TZA','TGO','TUN','UGA','ZMB','ZWE'])},
 NATO:{label:'North Atlantic Treaty Organization (NATO)',url:'https://www.nato.int/en/about-us/organization/nato-member-countries',members:new Set(['ALB','BEL','BGR','CAN','HRV','CZE','DNK','EST','FIN','FRA','DEU','GRC','HUN','ISL','ITA','LVA','LTU','LUX','MNE','MKD','NOR','POL','PRT','ROU','SVK','SVN','ESP','SWE','TUR','NLD','GBR','USA'])}
};
const trilateralDefenceAgreement={label:'Türkiye–Saudi Arabia–Pakistan Joint Defence Agreement',url:'https://www.tccb.gov.tr/en/news/542/165878/turkiye-saudi-arabia-and-pakistan-signs-joint-defence-agreement',members:new Set(['PAK','SAU','TUR'])};
function renderStatisticsCountryBrief(code,country,metrics=[]){
 const host=$('statistics-country-brief');if(!host)return;host.replaceChildren();
 const heading=document.createElement('div');heading.className='country-brief-heading';
 const kicker=document.createElement('div');kicker.className='panel-kicker';kicker.textContent='GEOGRAPHIC AND STRATEGIC BRIEF';
 const title=document.createElement('h2');title.textContent=code==='WLD'?'World':country?.name||code;heading.append(kicker,title);host.append(heading);
 const addFacts=()=>{const specs=code==='WLD'?[['SP.POP.TOTL','Global population'],['NY.GDP.MKTP.CD','Global GDP'],['EN.ATM.CO2E.PC','CO₂ per capita']]:[['SP.POP.TOTL','Population'],['NY.GDP.PCAP.CD','GDP per capita'],['NY.GDP.MKTP.CD','GDP']];const facts=document.createElement('div');facts.className='country-brief-facts';for(const[id,label]of specs){const m=metrics.find(x=>x.id===id&&x.latest);if(!m)continue;const card=document.createElement('div');const value=document.createElement('b');value.textContent=formatIndicator(m);const caption=document.createElement('span');caption.textContent=label+' · '+m.latest.year;card.append(value,caption);facts.append(card);}if(facts.childElementCount)host.append(facts);};
 if(code==='WLD'){const p=document.createElement('p');p.textContent='Global aggregate of published indicators. Sovereign-state memberships and national military posture do not apply to the world aggregate.';host.append(p);addFacts();return;}
 const meta=document.createElement('div');meta.className='country-brief-meta';meta.textContent=[country?.region,country?.income,country?.capital?'Capital: '+country.capital:null].filter(Boolean).join(' · ')||'Country metadata unavailable';host.append(meta);addFacts();
 const memberships=Object.values(countryMemberships).filter(group=>group.members.has(code));
 const security=trilateralDefenceAgreement.members.has(code)?[trilateralDefenceAgreement]:[];
 const groups=document.createElement('div');groups.className='country-brief-groups';
 const makeGroup=(label,items)=>{const section=document.createElement('section');const h=document.createElement('h3');h.textContent=label;section.append(h);if(!items.length){const p=document.createElement('p');p.className='country-brief-muted';p.textContent='No entry in the currently curated list. This is not evidence that the country has no other memberships or agreements.';section.append(p);}else for(const item of items){const row=document.createElement('div');row.className='country-brief-membership';const link=document.createElement('a');link.href=item.url;link.target='_blank';link.rel='noopener noreferrer';link.textContent=item.label;const tag=document.createElement('span');tag.textContent='Source-linked record';row.append(link,tag);section.append(row);}groups.append(section);};
 makeGroup('Regional and political organisations',memberships);
 makeGroup('Documented defence arrangements',security);
 const note=document.createElement('p');note.className='country-brief-note';note.textContent='Limited curated reference list; not a complete diplomatic directory or an assessment of force posture, readiness, deployments or operational capability.';host.append(groups,note);
}

let statisticsRequestSequence=0;
async function loadStats(code, hostId = 'indicator-grid') {
  code = code || 'WLD';
  const requestId=++statisticsRequestSequence;
  const country = state.countries.find(c => c.code === code);
  $('stats-status').textContent = `Loading published data for ${code==='WLD'?'World':country?.name||code}…`;
  renderStatisticsCountryBrief(code,country);
  const profile = $('statistics-country-meta');
  if (profile) profile.textContent = code === 'WLD' ? 'World aggregate · World Bank regional aggregate' : [country?.region, country?.income, country?.capital ? 'Capital: '+country.capital : null].filter(Boolean).join(' · ') || 'Country metadata unavailable';
  const chart=$('indicator-chart');if(chart)chart.innerHTML='<div class="empty-state">Loading the selected geography and indicator series…</div>';
  try {
    const d = await getJSON(`/api/indicators?country=${encodeURIComponent(code)}`);
    if(requestId!==statisticsRequestSequence||$('stats-country')?.value!==code)return;
    state.worldMetrics[code] = d;
    renderStatisticsCountryBrief(code,country,d.metrics||[]);
    const name = code === 'WLD' ? 'World' : country?.name || code;
    renderIndicators(d, hostId, 'indicator-chart', 'chart-indicator', name);
    $('stats-status').textContent = `Retrieved ${safeDate(d.retrieved_at)} · ${d.published_count ?? '—'} indicators with published observations · latest year varies by indicator`;
  } catch (e) {
    if(requestId!==statisticsRequestSequence)return;
    $('stats-status').textContent = `Unavailable: ${e.message}`;
    $(hostId).innerHTML = `<div class="panel empty-state">World Bank request failed: ${escapeHTML(e.message)}</div>`;
  }
}
// ---------- GDELT news search ----------
async function searchNews() {
  const q = $('news-query').value.trim() || 'world'; const days = $('news-window').value; $('news-results').dataset.searched='1';
  $('news-results').innerHTML = '<div class="panel empty-state">Searching indexed news…</div>';
  try {
    let d;try{d=await getJSON(`/api/news?q=${encodeURIComponent(q)}&window=${encodeURIComponent(days)}`);}catch(gdeltErr){d=await getJSON(`/api/news-rss?q=${encodeURIComponent(q)}&window=${encodeURIComponent(days)}`);d.provider_warning=`GDELT fallback: ${gdeltErr.message}`;}
    $('news-meta').textContent = `${fmt(d.count)} articles · ${d.query||q} · ${d.source} · Retrieved ${safeDate(d.retrieved_at)}. These are media reports, not independent verification.${d.provider_warning?' '+d.provider_warning:''}`;
    const host = $('news-results'); host.replaceChildren();
    if (!d.items?.length) { host.innerHTML = '<div class="panel empty-state">No articles matched this query and time window.</div>'; return; }
    for (const item of d.items) {
      const card = document.createElement('article'); card.className = 'panel news-card';
      const body = document.createElement('div'); const h = document.createElement('h3'); const a = document.createElement('a'); a.href = safeHttpUrl(item.url) || '#'; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.textContent = item.title || 'Untitled article'; h.appendChild(a);
      const meta = document.createElement('div'); meta.className = 'news-card-meta'; meta.textContent = `${safeDate(item.date)} · ${item.country || item.language || 'Source country not supplied'}`; body.append(h, meta);
      const domain = document.createElement('div'); domain.className = 'news-domain'; domain.textContent = item.domain || 'Publisher'; card.append(body, domain); host.appendChild(card);
    }
  } catch (e) { $('news-results').innerHTML = `<div class="panel empty-state">News search unavailable: ${escapeHTML(e.message)}</div>`; }
}
$('news-form').addEventListener('submit', e => { e.preventDefault(); searchNews(); });

// ---------- Satellite Kepler estimates and ADS-B ----------
function orbitalPosition(om, date = new Date()) {
  if (!satellitejs) return null;
  try {
    const satrec = satellitejs.json2satrec(om);
    const propagated = satellitejs.propagate(satrec, date);
    if (!propagated?.position) return null;
    const geodetic = satellitejs.eciToGeodetic(propagated.position, satellitejs.gstime(date));
    const epoch = new Date(om.EPOCH || om.epoch || date).getTime();
    return {
      lat: satellitejs.radiansToDegrees(geodetic.latitude),
      lon: normalizeLon(satellitejs.radiansToDegrees(geodetic.longitude)),
      altitudeKm: geodetic.height,
      elementEpoch: new Date(epoch).toISOString(),
      elementAgeHours: Math.max(0, (date.getTime() - epoch) / 3600000),
      propagation: 'SGP4/SDP4'
    };
  } catch (error) {
    return null;
  }
}
function orbitalItemsFromResponse(d,group){
 const now=new Date(),items=[];
 for(const om of d.items||[]){
  const pos=orbitalPosition(om,now);if(!pos)continue;
  const name=om.OBJECT_NAME||om.name||'Space object',id=om.NORAD_CAT_ID||om.catalog_number||'';
  items.push({...pos,id:String(id),name,group,kind:'satellite',title:name,source:'CelesTrak',time:now.toISOString(),_tle:om});
 }
 return items;
}
function mergeOrbitalItems(items){
 const priority={stations:100,military:90,gnss:85,navigation:85,weather:80,resource:78,sar:77,sarsat:76,argos:75,planet:74,spire:73,science:70,geodetic:68,education:67,scientific:70,cubesat:65,communications:60,geo:60,starlink:60,oneweb:60,kuiper:60,qianfan:60,hulianwang:60,'iridium-next':60,orbcomm:60,globalstar:60,intelsat:60,ses:60,eutelsat:60,telesat:60,'other-comm':60,experimental:60,tdrss:60,visual:10};
 const merged=new Map((state.feeds.satellite||[]).map(x=>[String(x.id),x]));
 for(const item of items){const key=String(item.id),previous=merged.get(key);if(!previous||(priority[item.group]||0)>=(priority[previous.group]||0))merged.set(key,item);}
 state.feeds.satellite=[...merged.values()];
}
function aircraftRegistration(item){return String(item?.registration||item?.tail_number||item?.tailNumber||'').trim().toUpperCase();}
function selectAircraftFromFinder(key){
 const item=(state.feeds.aircraft||[]).find(candidate=>assetKey(candidate)===key);
 if(!item){$('aircraft-finder-status').textContent='That aircraft is no longer in the available records. Refresh the aircraft data and search again.';renderAircraftFinderMatches();return;}
 const registration=aircraftRegistration(item);$('aircraft-registration-search').value=registration;$('aircraft-finder-results').hidden=true;$('aircraft-registration-search').setAttribute('aria-expanded','false');
 state.layerEnabled.aircraft=true;const category=classifyAircraft(item);const filter=category==='aircraftCommercial'?'commercial':category==='aircraftPrivate'?'private':category.startsWith('aircraftMilitary')?'military':'unknown';state.aircraftFilters[filter]=true;LOCAL.setItem('context.aircraftFilters',JSON.stringify(state.aircraftFilters));
 renderLayerControls();renderMap();const hasPosition=Number.isFinite(Number(item.lat))&&Number.isFinite(Number(item.lon));if(hasPosition)navigateMapTo(Number(item.lat),Number(item.lon),Math.max(7,Number(state.map.instance?.getZoom?.())||7),registration||item.callsign||'Selected aircraft');showItem(item);renderMap();
 $('aircraft-finder-status').textContent='Selected '+(registration||item.callsign||'aircraft')+' · '+(hasPosition?(item._contextSeenAt?'position observed '+new Date(item._contextSeenAt).toLocaleTimeString():'position available'):'No current position in the source record');
}
async function loadAircraftRegistration(registration){
 if(state.aircraftRefreshInFlight)throw new Error('An aircraft request is already in progress.');
 state.aircraftRefreshInFlight=true;
 const now=Date.now(),dailyLimit=400,cacheKey='aircraft:registration:'+registration;let budget=readAircraftRequestBudget(now);
 let cachedRecord=null,cachedPayload=null,cachedItems=[];
 const mergeItems=(items,savedAt)=>{const merged=new Map((state.feeds.aircraft||[]).map(item=>[assetKey(item),item]));for(const item of items){const normalized={...item,title:item.callsign||item.registration||'Aircraft',_contextSeenAt:savedAt,_registrationLookup:true};merged.set(assetKey(normalized),normalized);}state.feeds.aircraft=[...merged.values()].slice(0,15000);};
 const finish=(result,{cacheReused=false,providerErrors=[],successfulQueries=0}={})=>{
  const items=Array.isArray(result.items)?result.items:[],rateLimited=providerErrors.filter(error=>/429|rate.?limit|too many/i.test(String(error?.message||error?.status||error))).length;
  state.loaded.aircraft=true;state.aircraftLastAttemptAt=now;state.aircraftLastReturnedCount=items.length;if(items.length)state.aircraftLastUpdated=cacheReused?Number(cachedRecord?.savedAt)||now:now;state.aircraftRefreshFailures=providerErrors.length?1:0;
  state.aircraftLastQuery={registration,radius:null,requestedAreas:1,queriedAreas:successfulQueries,cachedAreas:cacheReused?1:0,deferredAreas:0,coverageComplete:!providerErrors.length,providerBudgetLimit:dailyLimit,providerBudgetUsed:budget.requests,providerBudgetRemaining:budget.remaining,successfulQueries,providerFailures:providerErrors.length,rateLimited,providerBudgetNextReleaseAt:budget.nextReleaseAt?new Date(budget.nextReleaseAt).toISOString():null,coverage:result.coverage||'Exact registration lookup; not a global aircraft registry.'};
  if($('aircraft-live-status'))$('aircraft-live-status').textContent='Registration '+registration+' · '+items.length+' live matches · '+(cacheReused?'cache reused':'provider query successes '+successfulQueries)+' · '+providerErrors.length+' failures ('+rateLimited+' rate-limited) · Context rolling 24h allowance '+budget.requests+'/'+dailyLimit+' used · '+budget.remaining+' remaining · next credit '+(budget.nextReleaseAt?new Date(budget.nextReleaseAt).toUTCString():'none scheduled')+'.';
  $('map-center-detail').textContent='Aircraft registration '+registration+' · '+(items.length?'record returned':'no live record returned')+' · '+(cacheReused?'cached snapshot':'ADS-B.lol registration endpoint');
  renderLayerControls();renderMap();renderEventStream();updateCacheStatus();return{...result,items,cache_reused:cacheReused,provider_errors:providerErrors};
 };
 try{
  cachedRecord=await cacheGet(cacheKey);cachedPayload=cachedRecord?.value?.payload||null;cachedItems=Array.isArray(cachedPayload?.items)?cachedPayload.items:[];
  if(cachedPayload&&now-Number(cachedRecord.savedAt||0)<120000){mergeItems(cachedItems,Number(cachedRecord.savedAt)||now);return finish(cachedPayload,{cacheReused:true,successfulQueries:0});}
  if(budget.remaining<=0){
   if(cachedPayload){mergeItems(cachedItems,Number(cachedRecord.savedAt)||now);return finish(cachedPayload,{cacheReused:true,providerErrors:['Context local daily aircraft request budget exhausted; serving cached registration data.'],successfulQueries:0});}
   throw new Error('Context local rolling 24-hour aircraft request budget is exhausted; next credit '+(budget.nextReleaseAt?new Date(budget.nextReleaseAt).toUTCString():'not scheduled')+'.');
  }
  budget=reserveAircraftRequestBudget(1,now,budget.cursor);renderAircraftBudgetIndicator();if(!budget.allowed)throw new Error('Context local rolling 24-hour aircraft request budget is exhausted.');
  try{
   const result=await getJSON('/api/aircraft/registration?registration='+encodeURIComponent(registration));
   const items=Array.isArray(result.items)?result.items:[];
   await cachePut(cacheKey,{payload:result,source:'ADS-B.lol',registration});
   mergeItems(items,now);
   return finish(result,{cacheReused:false,providerErrors:result.provider_errors||[],successfulQueries:1});
  }catch(error){
   if(cachedPayload){mergeItems(cachedItems,Number(cachedRecord.savedAt)||now);return finish(cachedPayload,{cacheReused:true,providerErrors:[String(error?.message||error)],successfulQueries:0});}
   throw error;
  }
 }finally{state.aircraftRefreshInFlight=false;}
}
async function lookupAircraftRegistration(){
 const input=$('aircraft-registration-search'),status=$('aircraft-finder-status'),host=$('aircraft-finder-results');
 const registration=String(input?.value||'').replace(/\s+/g,'').toUpperCase();
 if(!/^[A-Z0-9-]{2,12}$/.test(registration)){status.textContent='Enter a valid aircraft registration / tail number.';return;}
 if(state.aircraftRefreshInFlight){status.textContent='An aircraft lookup is already running. Wait for it to finish.';return;}
 const button=$('lookup-aircraft-registration');if(button){button.disabled=true;button.textContent='SEARCHING…';}
 status.textContent='Looking up '+registration+' directly through the ADS-B.lol registration endpoint…';
 try{
  const result=await loadAircraftRegistration(registration),items=Array.isArray(result.items)?result.items:[],match=items.find(item=>aircraftRegistration(item)===registration)||items[0];
  renderAircraftFinderMatches();
  if(match){selectAircraftFromFinder(assetKey(match));if(result.cache_reused)status.textContent='Selected '+registration+' from cached ADS-B.lol data; a live refresh was not made.';return;}
  host.replaceChildren();const empty=document.createElement('div');empty.className='aircraft-finder-empty';empty.textContent='No live aircraft was returned for '+registration+'. ADS-B.lol only reports aircraft currently seen by its receiver network; this is not a global registry and does not prove the registration is invalid or that the aircraft is absent.';host.append(empty);host.hidden=false;input.setAttribute('aria-expanded','true');
  status.textContent='No current live match · exact registration lookup · ADS-B.lol community receiver coverage.';
 }catch(error){status.textContent='Registration lookup failed: '+String(error?.message||error)+'. Existing map aircraft and cached records have been retained.';}
 finally{if(button){button.disabled=false;button.textContent='LOOK UP TAIL NUMBER';}}
}
function renderAircraftFinderMatches(){
 const input=$('aircraft-registration-search'),host=$('aircraft-finder-results'),status=$('aircraft-finder-status');if(!input||!host||!status)return;
 const prefix=String(input.value||'').trim().toUpperCase();host.replaceChildren();
 if(!prefix){host.hidden=true;input.setAttribute('aria-expanded','false');status.textContent=(state.feeds.aircraft||[]).filter(x=>aircraftRegistration(x)).length.toLocaleString()+' aircraft registrations currently available in memory. Start typing to search.';return;}
 const matches=(state.feeds.aircraft||[]).filter(item=>aircraftRegistration(item).startsWith(prefix)).sort((a,b)=>aircraftRegistration(a).localeCompare(aircraftRegistration(b)));
 const unique=new Map();for(const item of matches){const registration=aircraftRegistration(item);if(registration&&!unique.has(registration))unique.set(registration,item);}
 const entries=[...unique.entries()];host.hidden=false;input.setAttribute('aria-expanded','true');
 if(!entries.length){const empty=document.createElement('div');empty.className='aircraft-finder-empty';empty.textContent='No matching aircraft in the currently available records.';host.append(empty);status.textContent='No aircraft registration begins with '+prefix+'.';return;}
 for(const [registration,item] of entries.slice(0,50)){const option=document.createElement('button');option.type='button';option.className='aircraft-finder-option';option.setAttribute('role','option');option.dataset.assetKey=assetKey(item);const main=document.createElement('span'),small=document.createElement('small');main.textContent=registration;small.textContent=[item.callsign,item.aircraft_type,item.operator].filter(Boolean).join(' · ')||'Aircraft record';option.append(main,small);option.addEventListener('click',()=>selectAircraftFromFinder(assetKey(item)));host.append(option);}
 status.textContent=entries.length+' matching registration'+(entries.length===1?'':'s')+(entries.length>50?' · showing first 50':'')+'.';
}
function populateStationFinder(d){
 const stations=state.feeds.satellite.filter(x=>classifyOrbitalObject(x)==='stations'&&/\b(ISS|ZARYA|TIANGONG|CSS|SPACE STATION)\b/i.test(x.name));
 const select=$('space-station-select'),previous=String(select.value||'');
 select.innerHTML=stations.length?'<option value="">Select a station…</option>'+stations.map(x=>`<option value="${escapeAttr(x.id)}">${escapeHTML(x.name)} · NORAD ${escapeHTML(x.id)}</option>`).join(''):'<option value="">No station records returned</option>';
 if(previous&&stations.some(x=>String(x.id)===previous))select.value=previous;
 const size=d.source_bytes?(d.source_bytes/1048576).toFixed(2)+' MB source':'source size unavailable';
 $('station-finder-status').textContent=`${stations.length} stations · ${d.cache==='persistent'?'persistent local cache':d.cache==='persistent-stale'?'stale local cache':'provider response'} · ${size}`;
}
async function loadSpaceStations(force=false){
 if(state.loaded.satellites&&!force)return true;
 $('station-finder-status').textContent='Loading the station catalogue…';
 try{
  const satModule=await satellitejsReady;if(!satModule)throw new Error('Satellite propagation module is unavailable; the base map remains available.');const d=await getJSON('/api/satellites?group=stations'),items=orbitalItemsFromResponse(d,'stations');
  if(!items.length)throw new Error('No valid station orbital elements were returned.');
  mergeOrbitalItems(items);state.loaded.satellites=true;populateStationFinder(d);
  const size=d.source_bytes?(d.source_bytes/1048576).toFixed(2)+' MB':'size unavailable';
  $('orbital-data-status').textContent=`Station catalogue: ${items.length} objects · ${size} · ${d.cache||'provider response'}`;
  renderMap();renderEventStream();return true;
 }catch(e){
  $('station-finder-status').textContent=`Station catalogue unavailable: ${e.message}`;
  if(!state.loaded.satellites)console.warn('CelesTrak station catalogue unavailable',e);
  return false;
 }
}
function renderSatelliteCatalogue(){
 const host=$('satellite-list');host.replaceChildren();
 const items=state.feeds.satellite||[];
 if(!items.length){host.innerHTML='<div class="empty-state">No orbital objects are currently available.</div>';return;}
 for(const item of items.slice(0,250)){
  const row=document.createElement('button');row.type='button';row.className='data-row';
  const left=document.createElement('div'),b=document.createElement('b'),small=document.createElement('small');
  b.textContent=item.name;small.textContent=`NORAD ${item.id} · ${item.lat.toFixed(1)}°, ${item.lon.toFixed(1)}° · elements ${number(item.elementAgeHours,1)}h old · SGP4`;left.append(b,small);
  const right=document.createElement('span');right.className='data-value';right.textContent=`${Math.round(item.altitudeKm).toLocaleString()} km`;
  row.append(left,right);row.addEventListener('click',()=>{switchView('overview');state.layerEnabled.satellite=true;renderLayerControls();navigateMapTo(item.lat,item.lon,5,item.name);renderMap();showItem(item);});host.appendChild(row);
 }
 if(items.length>250){const note=document.createElement('div');note.className='small-status';note.textContent=`Showing 250 of ${items.length} orbital objects. Use the station finder for named stations.`;host.append(note);}
}
async function loadSatellites(force=false){
 if(state.loaded.satelliteVisual&&!force){$('satellite-results-panel')?.setAttribute('open','');return true;}
 $('satellite-results-panel')?.setAttribute('open','');$('orbital-data-status').textContent='Retrieving orbital catalogues by mission group…';
 try{
  if(!state.loaded.satellites)await loadSpaceStations();
  const satModule=await satellitejsReady;if(!satModule)throw new Error('Satellite propagation module is unavailable; the base map remains available.');
  const groups=['visual','geo','starlink','oneweb','kuiper','qianfan','hulianwang','iridium-next','orbcomm','globalstar','intelsat','ses','eutelsat','telesat','other-comm','gnss','weather','resource','sar','sarsat','argos','planet','spire','tdrss','geodetic','education','science','military','cubesat'];
  const results=[];for(let offset=0;offset<groups.length;offset+=4){const batch=await Promise.allSettled(groups.slice(offset,offset+4).map(async group=>{const d=await getJSON('/api/satellites?group='+encodeURIComponent(group));if(d?.status==='unavailable'||!Array.isArray(d?.items))throw new Error(d?.error||'The provider returned no usable catalogue.');return{group,d,items:orbitalItemsFromResponse(d,group)};}));results.push(...batch);if(offset+4<groups.length)await new Promise(resolve=>setTimeout(resolve,250));}
  const successful=[],errors=[];
  for(let i=0;i<results.length;i++){const result=results[i];if(result.status==='fulfilled'){successful.push(result.value);mergeOrbitalItems(result.value.items);}else errors.push(groups[i]+': '+(result.reason?.message||String(result.reason)));}
  const specialistCount=successful.filter(x=>x.group!=='visual').reduce((n,x)=>n+x.items.length,0);
  const retainedCount=state.feeds.satellite?.length||0;
  if(!successful.length&&retainedCount){
   state.loaded.satelliteVisual=true;
   $('orbital-data-status').textContent=`Satellite refresh unavailable · retaining ${retainedCount.toLocaleString()} previously loaded objects · ${errors.length} groups unavailable`;
   console.warn('CelesTrak refresh failed; previously loaded orbital records were retained',errors);
   renderSatelliteCatalogue();renderLayerControls();renderMap();renderEventStream();return true;
  }
  if(!successful.length||(!successful.some(x=>x.group==='visual')&&!specialistCount&&!retainedCount))throw new Error('No orbital catalogue returned valid elements. '+errors.join('; '));
  state.loaded.satelliteVisual=true;
  const stationData={cache:'combined',source_bytes:successful.reduce((n,x)=>n+Number(x.d.source_bytes||0),0)};
  populateStationFinder(stationData);
  const size=stationData.source_bytes?(stationData.source_bytes/1048576).toFixed(2)+' MB':'size unavailable';
  $('orbital-data-status').textContent='Orbital catalogue: '+state.feeds.satellite.length.toLocaleString()+' unique objects · '+successful.length+'/'+groups.length+' groups loaded · '+size+(errors.length?' · '+errors.length+' group warnings'+(retainedCount?' · previous records retained':''):'');
  if(errors.length)console.warn('Some CelesTrak specialist groups were unavailable',errors);
  renderSatelliteCatalogue();renderLayerControls();renderMap();renderEventStream();return true;
 }catch(e){
  const retainedCount=state.feeds.satellite?.length||0;
  $('orbital-data-status').textContent=retainedCount?`Orbital refresh unavailable · retaining ${retainedCount.toLocaleString()} previously loaded objects · ${e.message}`:'Orbital catalogue unavailable: '+e.message;
  if(!retainedCount)$('satellite-list').innerHTML='<div class="empty-state">Orbital data unavailable: '+escapeHTML(e.message)+'</div>';
  console.warn('CelesTrak orbital catalogues unavailable; existing records were preserved',e);return retainedCount>0;
 }
}
window.__contextAircraftPreviewState=()=>state.map.previewCircle?{...state.map.previewCircle}:null;
window.__contextClusterGroupKey=(item)=>mapClusterGroupKey(item,markerKind(item));
window.__contextIconTest={markerKind,approvedIconId,ensureMapIcon,terrestrialEventLayer,temperatureExtremeKind,mapClusterGroupKey};
function renderAircraftBudgetIndicator(){
 const host=$('aircraft-budget-indicator');if(!host)return;
 const budget=readAircraftRequestBudget(Date.now()),remaining=$('aircraft-budget-remaining'),reset=$('aircraft-budget-reset');
 if(remaining)remaining.textContent=String(budget.remaining);
 if(reset){
  if(!budget.nextReleaseAt)reset.textContent='RESET —';
  else{
   const seconds=Math.max(0,Math.ceil((budget.nextReleaseAt-Date.now())/1000));
   const hours=Math.floor(seconds/3600),minutes=Math.floor((seconds%3600)/60),secs=seconds%60;
   reset.textContent='NEXT +'+[hours,minutes,secs].map(value=>String(value).padStart(2,'0')).join(':');
  }
 }
 host.title='Context local rolling 24-hour aircraft request budget: '+budget.remaining+' of 400 requests remaining. '+(budget.nextReleaseAt?'Next request credit returns in '+Math.max(0,Math.ceil((budget.nextReleaseAt-Date.now())/1000))+' seconds.':'No used request credit is currently awaiting reset.');
 host.dataset.remaining=String(budget.remaining);
}
function initAircraftBudgetIndicator(){
 const host=$('aircraft-budget-indicator');if(!host||host.dataset.bound==='1')return;
 host.dataset.bound='1';renderAircraftBudgetIndicator();setInterval(renderAircraftBudgetIndicator,1000);
}
function readAircraftRequestBudget(now=Date.now()){
 const dailyLimit=400,stored=safeParse('context.aircraftRequestBudget',{});let timestamps=Array.isArray(stored.timestamps)?stored.timestamps.map(Number).filter(value=>Number.isFinite(value)&&value>now-86400000):[];
 if(!Array.isArray(stored.timestamps)&&Number(stored.requests)>0){timestamps=Array(Math.min(dailyLimit,Math.max(0,Number(stored.requests)||0))).fill(now);LOCAL.setItem('context.aircraftRequestBudget',JSON.stringify({timestamps,cursor:Number(stored.cursor)||0}));}
 return{timestamps,requests:timestamps.length,remaining:Math.max(0,dailyLimit-timestamps.length),nextReleaseAt:timestamps.length?Math.min(...timestamps)+86400000:null,cursor:Number(stored.cursor)||0};
}
function reserveAircraftRequestBudget(count=1,now=Date.now(),cursor){
 const budget=readAircraftRequestBudget(now);if(count>budget.remaining)return{...budget,allowed:false};
 budget.timestamps.push(...Array.from({length:count},()=>now));budget.requests=budget.timestamps.length;budget.remaining=Math.max(0,400-budget.requests);budget.nextReleaseAt=Math.min(...budget.timestamps)+86400000;if(Number.isFinite(cursor))budget.cursor=cursor;
 LOCAL.setItem('context.aircraftRequestBudget',JSON.stringify({timestamps:budget.timestamps,cursor:budget.cursor}));return{...budget,allowed:true};
}
async function loadAircraft(options={}){
 if(!options.explicit&&!options.manual)return;
 if(state.aircraftRefreshInFlight)return;
 state.aircraftRefreshInFlight=true;
 const host=$('aircraft-list');
 if(!options.silent){$('aircraft-results-panel')?.setAttribute('open','');if(!state.loaded.aircraft||!state.feeds.aircraft.length)host.innerHTML='<div class="empty-state">Planning one explicit 250 NM query area around the map centre…</div>';}
 const scheduleNext=()=>{const failures=Number(state.aircraftRefreshFailures)||0;state.aircraftNextRefreshAt=Date.now()+(failures?Math.min(300000,30000*Math.pow(2,Math.min(failures,4))):30000);};
 const {lat,lon}=state.map,radius=250,now=Date.now(),cacheTtl=120000,dailyLimit=400;
 try{
  const queryCenter=options.center||{lat,lon};const queryLat=clamp(Number(queryCenter.lat)||0,-85,85),queryLon=normalizeLon(Number(queryCenter.lon)||0);const plan=[{lat:queryLat,lon:queryLon,key:queryLat.toFixed(3)+','+queryLon.toFixed(3),radius:250}];
  const queryResults=[],providerErrors=[],pending=[];
  const cacheRows=await Promise.all(plan.map(async point=>({point,cached:await cacheGet('aircraft:'+point.key)})));
  let cachedCount=0;
  for(const row of cacheRows){
   const record=row.cached,payload=record?.value?.payload;
   if(payload&&now-Number(record.savedAt||0)<cacheTtl){
    const rawItems=Array.isArray(payload.items)?payload.items:[],allowedItems=rawItems.filter(item=>{const kind=classifyAircraft(item);return kind==='aircraftUnknown'||kind.startsWith('aircraftMilitary');});
    const safePayload={...payload,items:allowedItems,count:allowedItems.length,provider_count:Number(payload.provider_count)||rawItems.length,discarded_civilian_count:Math.max(0,rawItems.length-allowedItems.length)};
    if(allowedItems.length!==rawItems.length)await cachePut('aircraft:'+row.point.key,{payload:safePayload,source:payload.source||'ADS-B community networks',radius_nm:radius});
    queryResults.push(safePayload);cachedCount++;
   }else pending.push(row.point);
  }
  let budget=readAircraftRequestBudget(now);
  const remaining=budget.remaining;
  const selected=[];
  if(pending.length&&remaining>0){
   const start=budget.cursor%pending.length,take=Math.min(remaining,pending.length);
   for(let i=0;i<take;i++)selected.push(pending[(start+i)%pending.length]);
   budget.cursor=(start+take)%pending.length;
  }
  if(selected.length){const reserved=reserveAircraftRequestBudget(selected.length,now,budget.cursor);if(reserved.allowed)budget=reserved;else selected.length=0;}
  let queriedCount=0,successfulQueries=0;
  for(let offset=0;offset<selected.length;offset+=4){
   const batch=await Promise.allSettled(selected.slice(offset,offset+4).map(async point=>{
    const result=await getJSON('/api/aircraft?lat='+encodeURIComponent(point.lat)+'&lon='+encodeURIComponent(point.lon)+'&radius='+radius);
    const rawItems=Array.isArray(result.items)?result.items:[],allowedItems=rawItems.filter(item=>{const kind=classifyAircraft(item);return kind==='aircraftUnknown'||kind.startsWith('aircraftMilitary');});
    const safeResult={...result,items:allowedItems,count:allowedItems.length,provider_count:rawItems.length,discarded_civilian_count:Math.max(0,rawItems.length-allowedItems.length)};
    await cachePut('aircraft:'+point.key,{payload:safeResult,source:result.source||'ADS-B community networks',radius_nm:radius});
    return safeResult;
   }));
   for(let i=0;i<batch.length;i++){
    const result=batch[i];queriedCount++;
    if(result.status==='fulfilled'){successfulQueries++;queryResults.push(result.value);providerErrors.push(...(result.value.provider_errors||[]));}
    else providerErrors.push(String(result.reason?.message||result.reason));
   }
  }
  budget=readAircraftRequestBudget(Date.now());
  const deferredCount=Math.max(0,pending.length-selected.length);
  const rawReturnedItems=queryResults.flatMap(result=>Array.isArray(result.items)?result.items:[]);const providerReturnedCount=queryResults.reduce((total,result)=>total+Math.max(0,Number(result.provider_count??result.count??result.items?.length)||0),0);const excludedCivilianCount=Math.max(0,providerReturnedCount-rawReturnedItems.length);const returnedItems=rawReturnedItems.filter(item=>{const kind=classifyAircraft(item);return kind==='aircraftUnknown'||kind.startsWith('aircraftMilitary');});
  const freshByKey=new Map();
  for(const item of returnedItems){const normalized={...item,title:item.callsign||item.registration||'Aircraft',_contextSeenAt:now};freshByKey.set(assetKey(normalized),normalized);}
  const retainedByKey=new Map();
  for(const item of state.feeds.aircraft||[]){const seen=Number(item._contextSeenAt)||Number(state.aircraftLastUpdated)||0,kind=classifyAircraft(item),eligible=kind==='aircraftUnknown'||kind.startsWith('aircraftMilitary'),pinned=state.pinnedAssets.includes(assetKey(item))||state.trackedAssetKey===assetKey(item);if((eligible||pinned)&&now-seen<=180000&&!freshByKey.has(assetKey(item)))retainedByKey.set(assetKey(item),{...item,_contextSeenAt:seen});}
  for(const [key,item] of freshByKey)retainedByKey.set(key,item);
  state.feeds.aircraft=[...retainedByKey.values()].slice(0,15000);
  state.aircraftLastAttemptAt=now;
  if(!freshByKey.size&&providerErrors.length&&state.loaded.aircraft&&state.feeds.aircraft.length){
   state.aircraftLastReturnedCount=0;state.aircraftRefreshFailures=(Number(state.aircraftRefreshFailures)||0)+1;scheduleNext();
   if($('aircraft-live-status'))$('aircraft-live-status').textContent='The explicit 250 NM aircraft query failed. Context local allowance: '+budget.requests+'/'+dailyLimit+' used · '+Math.max(0,dailyLimit-budget.requests)+' remaining · '+successfulQueries+' successful queries · '+providerErrors.length+' provider failures. Retaining '+state.feeds.aircraft.length+' recent positions.';
   renderMap();return;
  }
  state.loaded.aircraft=true;state.aircraftLastReturnedCount=freshByKey.size;state.aircraftRefreshFailures=0;state.aircraftLastUpdated=freshByKey.size?now:(state.aircraftLastUpdated||now);
  const rateLimited=providerErrors.filter(error=>/429|rate.?limit|too many/i.test(String(error?.message||error?.status||error))).length;state.aircraftLastQuery={lat:queryLat,lon:queryLon,radius,areas:plan.map(point=>point.key),requestedAreas:1,queriedAreas:queriedCount,cachedAreas:cachedCount,deferredAreas:deferredCount,coverageComplete:deferredCount===0,providerReturnedCount,eligibleReturnedCount:rawReturnedItems.length,excludedCivilianCount,providerBudgetLimit:dailyLimit,providerBudgetUsed:budget.requests,providerBudgetRemaining:budget.remaining,successfulQueries,providerFailures:providerErrors.length,rateLimited,providerBudgetNextReleaseAt:budget.nextReleaseAt?new Date(budget.nextReleaseAt).toISOString():null};
  state.aircraftLastQueryZoom=state.map.instance?.getZoom?.()??state.map.zoom;scheduleNext();
  const coverageMessage=deferredCount?'QUERY DEFERRED — daily local request budget reached.':providerReturnedCount>0&&!freshByKey.size&&excludedCivilianCount>0?'Provider returned '+providerReturnedCount+' aircraft, but all '+excludedCivilianCount+' were classified commercial/private and excluded from the general query. Use Asset Finder registration search for civilian aircraft.':'Single 250 NM query area served from the provider or local cache; receiver coverage remains uneven.';
  if($('aircraft-live-status'))$('aircraft-live-status').textContent=freshByKey.size+' eligible military/unknown aircraft · provider returned '+providerReturnedCount+' total · '+excludedCivilianCount+' commercial/private excluded · '+successfulQueries+' query successes / '+queriedCount+' requests · '+cachedCount+' cache reused · '+providerErrors.length+' provider failures ('+rateLimited+' rate-limited) · Context rolling 24h allowance '+budget.requests+'/'+dailyLimit+' used · '+budget.remaining+' remaining · next credit '+(budget.nextReleaseAt?new Date(budget.nextReleaseAt).toUTCString():'none scheduled')+' · '+coverageMessage+' · ADS-B community networks.';
  const followed=state.trackedAssetKey?state.feeds.aircraft.find(x=>assetKey(x)===state.trackedAssetKey):null;
  if(followed&&state.map.instance&&document.getElementById('view-overview')?.classList.contains('active'))state.map.instance.easeTo({center:[followed.lon,followed.lat],duration:500});
  const d={items:[...freshByKey.values()],count:freshByKey.size,source:'ADS-B community networks',coverage:'Single explicit query radius: 250 NM around '+queryLat.toFixed(3)+','+queryLon.toFixed(3)+'. Queried '+queriedCount+', cache reused '+cachedCount+', deferred '+deferredCount+'. Receiver coverage is not global.',provider_errors:providerErrors};
  host.dataset.loaded='1';if(!options.silent)host.replaceChildren();
  if(!options.silent&&!d.items.length){const emptyExplanation=providerReturnedCount>0&&excludedCivilianCount>0?'The provider returned '+providerReturnedCount+' aircraft in this 250 NM area, but '+excludedCivilianCount+' were classified commercial/private and are intentionally excluded from the general military/unknown query. Use Asset Finder and enter a registration to inspect a civilian aircraft.':'The provider returned no eligible military/unknown aircraft positions for this receiver query. Community ADS-B coverage is uneven; this does not establish that no aircraft are present.';host.innerHTML='<div class="empty-state">'+escapeHTML(emptyExplanation)+'<br><small>Provider aircraft: '+providerReturnedCount+' · Eligible military/unknown: '+rawReturnedItems.length+' · Civilian/private excluded: '+excludedCivilianCount+' · Cached: '+cachedCount+' · Queried: '+queriedCount+' · Unqueried: '+deferredCount+' · '+escapeHTML(providerErrors.join(' · '))+'</small></div>';}
  if(!options.silent)for(const item of state.feeds.aircraft.slice(0,150)){
   const row=document.createElement('button');row.type='button';row.className='data-row';const left=document.createElement('div'),b=document.createElement('b'),sm=document.createElement('small');
   b.textContent=item.callsign||item.registration||item.id;sm.textContent=(item.aircraft_type||'Type unavailable')+' · '+aircraftClassName(classifyAircraft(item))+' · '+aircraftRole(item)+' · '+item.lat.toFixed(2)+', '+item.lon.toFixed(2);
   left.append(b,sm);const val=document.createElement('span');val.className='data-value';val.textContent=item.altitude_ft==='ground'?'GROUND':(item.altitude_ft??'—')+' ft';row.append(left,val);
   row.addEventListener('click',()=>{switchView('overview');setMapCenter(item.lat,item.lon);showItem(item);});host.appendChild(row);
  }
  renderLayerControls();renderMap();renderEventStream();
  $('map-center-detail').textContent=d.count+' aircraft records · '+d.coverage+' · updated '+new Date(state.aircraftLastUpdated).toLocaleTimeString();
 }catch(e){
  const message=String(e?.message||e),unreachable=/Failed to fetch|ERR_CONNECTION_REFUSED|NetworkError/i.test(message),detail=unreachable?'The local Context API is unreachable. Keep the START.bat window open; if it has closed, restart it and reload the application.':message;
  state.aircraftRefreshFailures=(Number(state.aircraftRefreshFailures)||0)+1;scheduleNext();
  if(!options.silent){$('aircraft-results-panel')?.setAttribute('open','');if(!state.loaded.aircraft||!state.feeds.aircraft.length)host.innerHTML='<div class="empty-state">Aircraft data unavailable: '+escapeHTML(detail)+'</div>';}
  $('map-center-detail').textContent='Aircraft refresh failed at '+lat.toFixed(4)+', '+lon.toFixed(4)+': '+detail+'. Next attempt in '+Math.round((state.aircraftNextRefreshAt-Date.now())/1000)+' seconds.';
  if($('aircraft-live-status'))$('aircraft-live-status').textContent='Aircraft refresh failed: '+detail+'. Previously loaded positions, if any, are retained. Retry in '+Math.round((state.aircraftNextRefreshAt-Date.now())/1000)+' seconds.';
 }finally{
  state.aircraftRefreshInFlight=false;
  
 }
}
// ---------- Domain Query and Bitcoin block records ----------
let currentDomainResult=null;
function renderDomainResult(d){
 currentDomainResult=d;const rows=[['Domain',d.domain],['Registry handle',d.handle],['Status',(d.status_codes||[]).join(', ')||'Not supplied'],['Nameservers',(d.nameservers||[]).join(', ')||'Not supplied'],...((d.events||[]).map(x=>[x.action,safeDate(x.date)])),...((d.entities||[]).map(x=>[x.role,x.handle||'Not supplied']))];
 $('rdap-results').innerHTML=`<div class="detail-grid">${rows.map(r=>`<span>${escapeHTML(r[0])}</span><span>${escapeHTML(r[1])}</span>`).join('')}</div><h3>Nameserver network locations</h3><div class="nameserver-locations">${(d.nameserver_details||[]).map(n=>{const loc=n.location||{};const lat=loc.latitude??n.lat,lon=loc.longitude??n.lon;return `<div class="nameserver-location"><div><b>${escapeHTML(n.hostname||n.nameserver)}</b><small>${escapeHTML(n.ip||'IP not resolved')} · ${escapeHTML(loc.asn||n.asn||'ASN unavailable')} · ${escapeHTML(loc.city||'Location approximate')}${loc.country?`, ${escapeHTML(loc.country)}`:''}</small></div>${Number.isFinite(Number(lat))&&Number.isFinite(Number(lon))&&Math.abs(Number(lat))<=90&&Math.abs(Number(lon))<=180?`<button class="btn subtle small go-ns-map" data-lat="${escapeAttr(lat)}" data-lon="${escapeAttr(lon)}">SHOW ON MAP</button>`:''}</div>`;}).join('')||'<div class="empty-state">No nameserver IP locations were returned.</div>'}</div><div class="domain-save-actions"><input id="domain-query-label" type="text" maxlength="160" placeholder="Optional label for this saved lookup"><button class="btn gold" id="save-domain-query" type="button">SAVE QUERY</button></div>`;
 $('rdap-results').querySelectorAll('.go-ns-map').forEach(b=>b.addEventListener('click',()=>navigateMapTo(b.dataset.lat,b.dataset.lon,8,'Nameserver network location')));
 $('save-domain-query').addEventListener('click',async()=>{const btn=$('save-domain-query');btn.disabled=true;try{await postJSON('/api/domain-queries',{domain:d.domain,label:$('domain-query-label').value.trim(),result:d});notify(`${d.domain} saved locally.`);await loadSavedDomainQueries();btn.textContent='SAVED';}catch(e){notify(`Could not save domain query: ${e.message}`);btn.disabled=false;}});
}
async function loadSavedDomainQueries(){const host=$('saved-domain-queries');if(!host)return;try{const d=await getJSON('/api/domain-queries');host.innerHTML='';if(!d.items?.length){host.innerHTML='<div class="empty-state">No saved domain queries. Complete a lookup and select SAVE QUERY.</div>';return;}for(const row of d.items){const card=document.createElement('div');card.className='saved-domain-row';const info=document.createElement('div');const b=document.createElement('b');b.textContent=row.label||row.domain;const small=document.createElement('small');small.textContent=`${row.domain} · Saved ${safeDate(row.saved_at)}`;info.append(b,small);const actions=document.createElement('div');actions.className='saved-domain-actions';const open=document.createElement('button');open.className='btn subtle small';open.textContent='OPEN';open.addEventListener('click',()=>{ $('rdap-domain').value=row.domain;renderDomainResult(row.result);window.scrollTo({top:0,behavior:'smooth'});});const del=document.createElement('button');del.className='btn subtle small';del.textContent='DELETE';del.addEventListener('click',async()=>{if(!confirm(`Delete saved query for ${row.domain}?`))return;try{await fetch(`/api/domain-queries/${row.id}`,{method:'DELETE'}).then(async r=>{const p=await r.json();if(!r.ok||p.status!=='ok')throw new Error(p.error||'Delete failed');return p;});await loadSavedDomainQueries();notify('Saved domain query deleted.');}catch(e){notify(e.message);}});actions.append(open,del);card.append(info,actions);host.append(card);}}catch(e){host.innerHTML=`<div class="empty-state">Saved queries unavailable: ${escapeHTML(e.message)}</div>`;}}
$('rdap-form').addEventListener('submit',async e=>{e.preventDefault();const domain=$('rdap-domain').value.trim();if(!domain)return;$('rdap-results').innerHTML='<div class="empty-state">Looking up domain registration…</div>';currentDomainResult=null;try{const d=await getJSON(`/api/rdap?domain=${encodeURIComponent(domain)}`);renderDomainResult(d);}catch(err){$('rdap-results').innerHTML=`<div class="empty-state">Lookup unavailable: ${escapeHTML(err.message)}</div>`;}});
$('refresh-saved-domains')?.addEventListener('click',loadSavedDomainQueries);

let currencyData={crypto:null,fx:null,fxByBase:{}};
let cryptoStreamState={started:false,sockets:{},channels:{},reconnect:{},lastUpdate:null};
const CRYPTO_PAIRS=['BTC-USD','ETH-USD','SOL-USD','XRP-USD','DOGE-USD','ADA-USD','LTC-USD'];
function mergeCryptoQuote(record){
 if(!currencyData.crypto)currencyData.crypto={items:[],provider_errors:[],retrieved_at:new Date().toISOString()};
 const rows=currencyData.crypto.items||[];const key=`${record.provider}|${record.pair}`;const idx=rows.findIndex(x=>`${x.provider}|${x.pair}`===key);if(idx>=0)rows[idx]={...rows[idx],...record};else rows.push(record);currencyData.crypto.items=rows;currencyData.crypto.retrieved_at=new Date().toISOString();cryptoStreamState.lastUpdate=Date.now();renderCryptoMarketGrid();
}
function renderCryptoMarketGrid(){const allRows=currencyData.crypto?.items||[];const visiblePairs=safeParse('context.cryptoVisiblePairs',null);const rows=visiblePairs?allRows.filter(r=>visiblePairs.includes(String(r.pair).split('-')[0])):allRows;if(!allRows.length)return;const groups={};for(const r of rows)(groups[r.pair]??=[]).push(r);const pairs=Object.keys(groups).sort((a,b)=>CRYPTO_PAIRS.indexOf(a)-CRYPTO_PAIRS.indexOf(b));$('crypto-market-grid').innerHTML=pairs.map(pair=>`<article class="crypto-pair-card"><div class="crypto-pair-title"><b>${escapeHTML(pair)}</b><span>${groups[pair].length} exchange${groups[pair].length===1?'':'s'}</span></div>${groups[pair].map(r=>`<div class="crypto-quote-row"><span>${escapeHTML(r.provider)}</span><b>$${number(r.price,2)}</b><small>Bid ${r.bid==null?'—':'$'+number(r.bid,4)} · Ask ${r.ask==null?'—':'$'+number(r.ask,4)}</small><small>${r.time?escapeHTML(safeDate(r.time)):'Latest tick'}</small></div>`).join('')}</article>`).join('');}
function renderCryptoVisibility(){const host=$('crypto-market-grid');if(!host)return;const all=[...new Set((currencyData.crypto?.items||[]).map(r=>String(r.pair).split('-')[0]))];if(!all.length)return;const selected=safeParse('context.cryptoVisiblePairs',all);document.querySelectorAll('.crypto-visibility').forEach(x=>x.remove());const bar=document.createElement('div');bar.className='crypto-visibility';bar.innerHTML='<b>VISIBLE MARKETS</b>'+all.map(x=>`<label><input type="checkbox" data-crypto-visible="${escapeAttr(x)}" ${selected.includes(x)?'checked':''}>${escapeHTML(x)}</label>`).join('')+'<button type="button" class="btn subtle small" id="crypto-select-all">ALL</button><button type="button" class="btn subtle small" id="crypto-select-none">NONE</button>';host.before(bar);bar.querySelectorAll('[data-crypto-visible]').forEach(c=>c.addEventListener('change',()=>{let v=safeParse('context.cryptoVisiblePairs',all);v=c.checked?[...new Set([...v,c.dataset.cryptoVisible])]:v.filter(x=>x!==c.dataset.cryptoVisible);LOCAL.setItem('context.cryptoVisiblePairs',JSON.stringify(v));renderCryptoMarketGrid();renderCryptoVisibility();}));bar.querySelector('#crypto-select-all').addEventListener('click',()=>{LOCAL.setItem('context.cryptoVisiblePairs',JSON.stringify(all));renderCryptoMarketGrid();renderCryptoVisibility();});bar.querySelector('#crypto-select-none').addEventListener('click',()=>{LOCAL.setItem('context.cryptoVisiblePairs','[]');renderCryptoMarketGrid();renderCryptoVisibility();});}

async function loadFx(base='USD'){
 base=String(base||'USD').trim().toUpperCase();
 if(!/^[A-Z]{3}$/.test(base))throw new Error('Use a three-letter ISO currency code.');
 const selectedBase=$('fx-base')?.value?.toUpperCase()===base;
 if(selectedBase)$('fx-meta').textContent=`Retrieving published ${base} reference rates…`;
 const d=await getJSON(`/api/fx?base=${encodeURIComponent(base)}`);
 if(!d||!d.rates||!d.date)throw new Error('The reference-rate provider returned an incomplete response.');
 currencyData.fxByBase[base]=d;
 state.loaded.fx=true;
 if(selectedBase)currencyData.fx=d;
 if(selectedBase)$('fx-meta').textContent=`Reference rates dated ${d.date} · ${d.source||'Frankfurter'} · These are published reference rates, not dealer quotes.`;
 return d;
}
async function getFxRate(from,to){from=String(from).toUpperCase();to=String(to).toUpperCase();if(from===to)return{rate:1,date:null};let data=currencyData.fxByBase[from];if(!data)data=await loadFx(from);let rate=Number(data?.rates?.[to]);if(Number.isFinite(rate)&&rate>0)return{rate,date:data.rate_dates?.[to]||data.date};let inverse=currencyData.fxByBase[to];if(!inverse)inverse=await loadFx(to);const inverseRate=Number(inverse?.rates?.[from]);if(Number.isFinite(inverseRate)&&inverseRate>0)return{rate:1/inverseRate,date:inverse.rate_dates?.[from]||inverse.date};throw new Error(`No reference exchange rate is available for ${from}/${to}.`);}
const CRYPTO_CODES=['BTC','ETH','SOL','XRP','DOGE','ADA','LTC'];let unifiedCurrencyOptions=[];let unifiedConverterBound=false;
function cryptoPriceUSD(symbol){const pair=`${String(symbol).toUpperCase()}-USD`;const rows=(currencyData.crypto?.items||[]).filter(x=>x.pair===pair&&Number.isFinite(Number(x.price))&&Number(x.price)>0);if(!rows.length)return null;const prices=rows.map(x=>Number(x.price)).sort((a,b)=>a-b);return{price:prices[Math.floor(prices.length/2)],providers:[...new Set(rows.map(x=>x.provider))].join(', '),time:rows.map(x=>x.time).filter(Boolean).sort().slice(-1)[0]||null};}
async function populateUnifiedCurrencies(){
 const from=$('fx-base'),to=$('fx-quote'),status=$('fx-catalogue-status');
 try{
  const raw=await getJSON('/api/fx-currencies');
  const rows=Array.isArray(raw)?raw:(Array.isArray(raw?.items)?raw.items:null);
  if(rows)unifiedCurrencyOptions=rows.filter(x=>!x.type||x.type==='currency').map(x=>({code:String(x.iso_code||x.code||x.currency||'').toUpperCase(),name:x.name||x.symbol||x.iso_code||x.code||x.currency})).filter(x=>/^[A-Z]{3}$/.test(x.code));
  else unifiedCurrencyOptions=Object.entries(raw||{}).map(([code,x])=>({code:code.toUpperCase(),name:x?.name||x?.symbol||code})).filter(x=>/^[A-Z]{3}$/.test(x.code));
  if(!unifiedCurrencyOptions.length)throw new Error('Frankfurter response contained no valid ISO currency codes.');
  if(status)status.textContent='Frankfurter v2 catalogue: '+unifiedCurrencyOptions.length+' currencies · '+(raw.source_bytes?(raw.source_bytes/1048576).toFixed(2)+' MB source':'source size unavailable')+' · '+(raw.cache||'provider response')+'.';
 }catch(error){
  unifiedCurrencyOptions=['USD','EUR','GBP','UGX','KES','TZS','RWF','ZAR','JPY','CNY','CHF','CAD','AUD'].map(code=>({code,name:code}));
  if(status)status.textContent='Frankfurter v2 catalogue unavailable: '+error.message+'. Built-in currency list is active; reference-rate availability is checked separately.';
 }
 const prevFrom=from.value||'USD',prevTo=to.value||'UGX';
 const fiat=unifiedCurrencyOptions.map(x=>'<option value="'+escapeAttr(x.code)+'">'+escapeHTML(x.code)+' · '+escapeHTML(x.name)+'</option>').join('');
 const crypto=CRYPTO_CODES.map(x=>'<option value="'+x+'">'+x+' · Cryptocurrency</option>').join('');
 from.innerHTML='<optgroup label="Foreign currencies">'+fiat+'</optgroup><optgroup label="Cryptocurrencies">'+crypto+'</optgroup>';
 to.innerHTML='<optgroup label="Foreign currencies">'+fiat+'</optgroup><optgroup label="Cryptocurrencies">'+crypto+'</optgroup>';
 from.value=[...from.options].some(o=>o.value===prevFrom)?prevFrom:'USD';
 to.value=[...to.options].some(o=>o.value===prevTo)?prevTo:'UGX';
}
async function convertUnified(){const amount=Number($('fx-amount').value),from=$('fx-base').value.toUpperCase(),to=$('fx-quote').value.toUpperCase(),isCrypto=x=>CRYPTO_CODES.includes(x);if(!Number.isFinite(amount)||amount<0){$('fx-result').textContent='Enter a valid non-negative amount.';return;}if(from===to){$('fx-result').textContent=`${amount.toLocaleString()} ${from} = ${amount.toLocaleString()} ${to}`;$('fx-meta').textContent='Same-unit conversion.';return;}$('fx-result').textContent='Calculating with current exchange quotes and published FX rates…';try{let usdValue,sourceParts=[],dates=[];if(isCrypto(from)){let q=cryptoPriceUSD(from);if(!q){await loadCryptoMarkets();q=cryptoPriceUSD(from);}if(!q)throw new Error(`No live USD market price is available for ${from}.`);usdValue=amount*q.price;sourceParts.push(`${from} market quote (${q.providers})`);if(q.time)dates.push(`${from} tick ${safeDate(q.time)}`);}else{const q=await getFxRate(from,'USD');usdValue=amount*q.rate;sourceParts.push(`${from}/USD Frankfurter reference rate`);if(q.date)dates.push(`FX ${q.date}`);}let result;if(isCrypto(to)){let q=cryptoPriceUSD(to);if(!q){await loadCryptoMarkets();q=cryptoPriceUSD(to);}if(!q)throw new Error(`No live USD market price is available for ${to}.`);result=usdValue/q.price;sourceParts.push(`${to} market quote (${q.providers})`);if(q.time)dates.push(`${to} tick ${safeDate(q.time)}`);}else{const q=await getFxRate('USD',to);result=usdValue*q.rate;sourceParts.push(`USD/${to} Frankfurter reference rate`);if(q.date)dates.push(`FX ${q.date}`);}$('fx-result').textContent=`${amount.toLocaleString(undefined,{maximumFractionDigits:8})} ${from} = ${result.toLocaleString(undefined,{maximumFractionDigits:8})} ${to}`;$('fx-meta').textContent=`Conversion via USD · ${sourceParts.join(' → ')} · ${dates.join(' · ')}. Exchange prices are venue-specific; FX values are official reference rates.`;}catch(e){$('fx-result').textContent=`Conversion unavailable: ${e.message}`;$('fx-meta').textContent='One or more required exchange/reference feeds may be unavailable.';}}
async function loadCurrencyPage(force=false){if(!marketTerminalStarted){marketTerminalStarted=true;setupMarketTerminal();}else startMarketTerminal();if(force||!state.loaded.crypto)loadCryptoMarkets(force);else startCryptoStreams();loadRecentBitcoinBlocks();await populateUnifiedCurrencies();if(!unifiedConverterBound){$('fx-base').addEventListener('change',convertUnified);$('fx-quote').addEventListener('change',convertUnified);$('fx-amount').addEventListener('input',convertUnified);$('convert-fx').addEventListener('click',convertUnified);$('refresh-fx').addEventListener('click',async()=>{try{currencyData.fxByBase={};await populateUnifiedCurrencies();await convertUnified();}catch(e){$('fx-meta').textContent=e.message;}});unifiedConverterBound=true;}convertUnified();}
$('refresh-crypto').addEventListener('click',()=>{loadCryptoMarkets(true);loadRecentBitcoinBlocks();});
function updateCryptoStatus(){const connected=Object.entries(cryptoStreamState.sockets).filter(([k,v])=>v&&v.readyState===WebSocket.OPEN).map(([k])=>k);const last=cryptoStreamState.lastUpdate?new Date(cryptoStreamState.lastUpdate).toLocaleTimeString(): 'awaiting first tick';$('crypto-provider-status').textContent=`Live exchange streams: ${connected.length?connected.join(', '):'connecting'} · Last tick ${last}. Exchange prices are venue-specific.`;}
function scheduleCryptoReconnect(name,fn){if(cryptoStreamState.reconnect[name])clearTimeout(cryptoStreamState.reconnect[name]);cryptoStreamState.reconnect[name]=setTimeout(()=>{if(cryptoStreamState.started)fn();},8000);}
function connectCoinbase(){try{const ws=new WebSocket('wss://ws-feed.exchange.coinbase.com');cryptoStreamState.sockets.Coinbase=ws;ws.onopen=()=>{ws.send(JSON.stringify({type:'subscribe',product_ids:CRYPTO_PAIRS,channels:['ticker']}));updateCryptoStatus();};ws.onmessage=e=>{try{const d=JSON.parse(e.data);if(d.type==='ticker'&&d.product_id&&d.price){mergeCryptoQuote({provider:'Coinbase',pair:d.product_id,price:Number(d.price),bid:d.best_bid==null?null:Number(d.best_bid),ask:d.best_ask==null?null:Number(d.best_ask),volume_24h:d.volume_24h==null?null:Number(d.volume_24h),time:d.time||new Date().toISOString()});updateCryptoStatus();}}catch{}};ws.onerror=()=>{};ws.onclose=()=>{updateCryptoStatus();scheduleCryptoReconnect('Coinbase',connectCoinbase);};}catch{scheduleCryptoReconnect('Coinbase',connectCoinbase);}}
function connectKraken(){try{const ws=new WebSocket('wss://ws.kraken.com/v2');cryptoStreamState.sockets.Kraken=ws;ws.onopen=()=>{ws.send(JSON.stringify({method:'subscribe',params:{channel:'ticker',symbol:CRYPTO_PAIRS.map(x=>x.replace('-','/')),snapshot:true}}));updateCryptoStatus();};ws.onmessage=e=>{try{const d=JSON.parse(e.data);if(d.channel==='ticker'&&Array.isArray(d.data)){for(const q of d.data){const pair=String(q.symbol||'').replace('/','-');if(q.last!=null)mergeCryptoQuote({provider:'Kraken',pair,price:Number(q.last),bid:q.bid==null?null:Number(q.bid),ask:q.ask==null?null:Number(q.ask),volume_24h:q.volume==null?null:Number(q.volume),time:q.timestamp||new Date().toISOString()});}updateCryptoStatus();}}catch{}};ws.onerror=()=>{};ws.onclose=()=>{updateCryptoStatus();scheduleCryptoReconnect('Kraken',connectKraken);};}catch{scheduleCryptoReconnect('Kraken',connectKraken);}}
function connectBitfinex(){try{const ws=new WebSocket('wss://api-pub.bitfinex.com/ws/2');cryptoStreamState.sockets.Bitfinex=ws;const reverse={'tBTCUSD':'BTC-USD','tETHUSD':'ETH-USD','tSOLUSD':'SOL-USD','tXRPUSD':'XRP-USD','tDOGEUSD':'DOGE-USD','tLTCUSD':'LTC-USD'};ws.onopen=()=>{for(const sym of Object.keys(reverse))ws.send(JSON.stringify({event:'subscribe',channel:'ticker',symbol:sym}));updateCryptoStatus();};ws.onmessage=e=>{try{const d=JSON.parse(e.data);if(d&&d.event==='subscribed'&&d.chanId&&d.symbol)cryptoStreamState.channels[d.chanId]=d.symbol;if(Array.isArray(d)&&typeof d[0]==='number'&&Array.isArray(d[1])){const sym=cryptoStreamState.channels[d[0]],pair=reverse[sym],a=d[1];if(pair&&a.length>=10)mergeCryptoQuote({provider:'Bitfinex',pair,price:Number(a[6]),bid:Number(a[0]),ask:Number(a[2]),volume_24h:Number(a[7]),time:new Date().toISOString()});updateCryptoStatus();}}catch{}};ws.onerror=()=>{};ws.onclose=()=>{updateCryptoStatus();scheduleCryptoReconnect('Bitfinex',connectBitfinex);};}catch{scheduleCryptoReconnect('Bitfinex',connectBitfinex);}}
function startCryptoStreams(){if(cryptoStreamState.started)return;cryptoStreamState.started=true;connectCoinbase();connectKraken();connectBitfinex();}
function stopCryptoStreams(){cryptoStreamState.started=false;for(const ws of Object.values(cryptoStreamState.sockets))try{ws?.close();}catch{};cryptoStreamState.sockets={};for(const t of Object.values(cryptoStreamState.reconnect))clearTimeout(t);cryptoStreamState.reconnect={};updateCryptoStatus();}
window.addEventListener('pagehide',()=>{stopCryptoStreams();stopMarketTerminal();});
window.addEventListener('pageshow',()=>{if(document.getElementById('view-finances')?.classList.contains('active')){startCryptoStreams();startMarketTerminal();updateCryptoStatus();}});
async function loadCryptoMarkets(force=false){$('crypto-market-grid').innerHTML='<div class="empty-state">Loading the first exchange snapshot; live market streams will follow…</div>';try{const d=await getJSON('/api/crypto');currencyData.crypto=d;state.loaded.crypto=true;renderCryptoMarketGrid();renderCryptoVisibility();if(!d.items?.length)$('crypto-market-grid').innerHTML='<div class="empty-state">Waiting for public exchange ticker feeds…</div>';startCryptoStreams();loadRecentBitcoinBlocks();updateCryptoStatus();}catch(e){$('crypto-market-grid').innerHTML=`<div class="empty-state">Initial exchange snapshot unavailable: ${escapeHTML(e.message)}. Live WebSocket connections will still be attempted.</div>`;startCryptoStreams();loadRecentBitcoinBlocks();updateCryptoStatus();}}


const marketState={pair:'BTC-USD',range:'1h',socket:null,trades:[],bids:[],asks:[],candles:[],lastPrice:null,bookSnapshot:false,bookLastMessage:0,bookTimeout:null,bookPollTimer:null,bookSource:null};
const marketRanges={'10m':{gran:60,seconds:600},'1h':{gran:60,seconds:3600},'3h':{gran:300,seconds:10800},'6h':{gran:300,seconds:21600},'12h':{gran:900,seconds:43200},'24h':{gran:3600,seconds:86400},'7d':{gran:21600,seconds:604800},'30d':{gran:86400,seconds:2592000},all:{gran:86400,seconds:31536000}};
function renderMarketChart(){const host=$('market-chart');if(!host)return;const rows=marketState.candles;if(!rows.length){host.innerHTML='<div class="empty-state">Historical candles are not available from the selected source.</div>';return;}const w=1100,h=430,left=112,right=28,top=24,bottom=165,plotW=w-left-right,plotH=235,lo=Math.min(...rows.map(x=>x.low)),hi=Math.max(...rows.map(x=>x.high)),span=hi-lo||Math.max(Math.abs(hi)*.001,1),maxVol=Math.max(...rows.map(x=>x.volume),1),xAt=i=>left+i*plotW/Math.max(1,rows.length-1),yAt=v=>top+(hi-v)/span*plotH,priceFmt=v=>number(v,marketState.pair.includes('BTC')?2:marketState.pair.includes('ETH')?2:5);const pts=rows.map((x,i)=>`${xAt(i).toFixed(2)},${yAt(x.close).toFixed(2)}`).join(' '),pointTips=rows.map((x,i)=>{const d=new Date(x.time*1000),dateLabel=(marketState.range==='10m'||marketState.range==='1h'||marketState.range==='3h'||marketState.range==='6h'||marketState.range==='12h')?d.toLocaleString('en-GB',{dateStyle:'medium',timeStyle:'medium',hour12:false}):d.toLocaleString('en-GB',{dateStyle:'full',timeStyle:'short',hour12:false});return `<circle cx="${xAt(i).toFixed(2)}" cy="${yAt(x.close).toFixed(2)}" r="7" fill="transparent" stroke="transparent" class="market-point-hit"><title>${escapeHTML(dateLabel)} · Close: ${escapeHTML(priceFmt(x.close))} · High: ${escapeHTML(priceFmt(x.high))} · Low: ${escapeHTML(priceFmt(x.low))} · Volume: ${escapeHTML(number(x.volume,6))}</title></circle>`;}).join('');const bars=rows.map((x,i)=>{const bw=Math.max(1,plotW/rows.length*.72),bh=(x.volume/maxVol)*54;return `<rect x="${(left+i*plotW/rows.length).toFixed(2)}" y="${top+plotH+12+54-bh}" width="${bw.toFixed(2)}" height="${bh.toFixed(2)}" rx="1" class="volume-bar"/>`;}).join('');const yTicks=Array.from({length:5},(_,i)=>{const v=hi-(span*i/4),y=yAt(v);return `<line x1="${left}" y1="${y}" x2="${w-right}" y2="${y}" class="chart-grid"/><text x="${left-12}" y="${y+4}" text-anchor="end" class="chart-label">${priceFmt(v)}</text>`;}).join('');const xIndices=[0,Math.floor((rows.length-1)/4),Math.floor((rows.length-1)/2),Math.floor((rows.length-1)*3/4),rows.length-1].filter((v,i,a)=>a.indexOf(v)===i);const xTicks=xIndices.map(i=>{const d=new Date(rows[i].time*1000),label=marketState.range==='10m'||marketState.range==='1h'||marketState.range==='3h'||marketState.range==='6h'||marketState.range==='12h'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):d.toLocaleDateString('en-GB',{day:'2-digit',month:'short'});return `<line x1="${xAt(i)}" y1="${top+plotH+68}" x2="${xAt(i)}" y2="${top+plotH+73}" class="chart-axis"/><text x="${xAt(i)}" y="${top+plotH+91}" text-anchor="middle" class="chart-label">${label}</text>`;}).join('');host.innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${escapeAttr(marketState.pair)} price and volume chart with labelled time and price axes"><text x="22" y="${top+plotH/2}" transform="rotate(-90 22 ${top+plotH/2})" text-anchor="middle" class="chart-axis-title">PRICE (${escapeHTML(marketState.pair.split('-')[1]||'QUOTE')})</text>${yTicks}<line x1="${left}" y1="${top}" x2="${left}" y2="${top+plotH+68}" class="chart-axis"/><line x1="${left}" y1="${top+plotH+68}" x2="${w-right}" y2="${top+plotH+68}" class="chart-axis"/><polyline points="${pts}" class="price-line" fill="none"/><g>${bars}</g><g>${pointTips}</g>${xTicks}<text x="${(left+w-right)/2}" y="${top+plotH+bottom-12}" text-anchor="middle" class="chart-axis-title">TIME</text><text x="${left}" y="${top+plotH+9}" class="chart-axis-title">VOLUME</text></svg><div class="chart-range-meta">${rows.length} candles · ${safeDate(new Date(rows[0].time*1000).toISOString())} — ${safeDate(new Date(rows.at(-1).time*1000).toISOString())} · ${marketState.range.toUpperCase()} · Price in ${escapeHTML(marketState.pair.split('-')[1]||'quote currency')}</div>`;}
async function loadMarketCandles(){const cfg=marketRanges[marketState.range],endNow=Math.floor(Date.now()/1000),host=$('market-chart');host.innerHTML='<div class="empty-state">Loading historical market candles…</div>';try{let raw=[];if(marketState.range==='all'){let cursor=endNow;for(let page=0;page<20;page++){const start=cursor-300*cfg.gran,url=`https://api.exchange.coinbase.com/products/${encodeURIComponent(marketState.pair)}/candles?granularity=${cfg.gran}&start=${new Date(start*1000).toISOString()}&end=${new Date(cursor*1000).toISOString()}`,r=await fetch(url,{headers:{Accept:'application/json'}});if(!r.ok)throw new Error(`Coinbase candle endpoint returned ${r.status}.`);const chunk=await r.json();if(!Array.isArray(chunk)||!chunk.length)break;raw.push(...chunk);if(chunk.length<300)break;cursor=Math.min(...chunk.map(x=>Number(x[0])))-1;}}else{const start=endNow-cfg.seconds,url=`https://api.exchange.coinbase.com/products/${encodeURIComponent(marketState.pair)}/candles?granularity=${cfg.gran}&start=${new Date(start*1000).toISOString()}&end=${new Date(endNow*1000).toISOString()}`,r=await fetch(url,{headers:{Accept:'application/json'}});if(!r.ok)throw new Error(`Coinbase candle endpoint returned ${r.status}.`);raw=await r.json();}const unique=new Map();for(const x of (Array.isArray(raw)?raw:[]))unique.set(Number(x[0]),{time:Number(x[0]),low:Number(x[1]),high:Number(x[2]),open:Number(x[3]),close:Number(x[4]),volume:Number(x[5])});marketState.candles=[...unique.values()].sort((x,y)=>x.time-y.time);renderMarketChart();}catch(e){host.innerHTML=`<div class="empty-state">Chart unavailable: ${escapeHTML(e.message)}</div>`;}}
function renderMarketTrades(){const host=$('market-trades');if(!host)return;host.innerHTML=marketState.trades.slice(0,30).map(t=>`<div class="market-trade-row ${t.side==='buy'?'buy':'sell'}"><span>${escapeHTML(safeDate(t.time))}</span><b>${t.side==='buy'?'BUY':'SELL'}</b><span>$${number(t.price,4)}</span><span>${number(t.size,6)}</span></div>`).join('')||'<div class="empty-state">Waiting for executed trades…</div>';}
async function loadMarketBookRest(){if(marketTerminalSuspended)return false;try{const r=await fetch(`https://api.exchange.coinbase.com/products/${encodeURIComponent(marketState.pair)}/book?level=2`,{headers:{Accept:'application/json'}});if(!r.ok)throw new Error(`Coinbase order-book REST endpoint returned ${r.status}.`);const d=await r.json();if(marketTerminalSuspended)return false;if(!Array.isArray(d.bids)||!Array.isArray(d.asks))throw new Error('The REST response did not contain bid and ask levels.');marketState.bids=d.bids.map(x=>[Number(x[0]),Number(x[1])]).sort((x,y)=>y[0]-x[0]);marketState.asks=d.asks.map(x=>[Number(x[0]),Number(x[1])]).sort((x,y)=>x[0]-y[0]);marketState.bookSnapshot=true;marketState.bookSource='REST';renderMarketBook();$('market-terminal-status').textContent=`Order book loaded through Coinbase REST fallback · ${marketState.pair} · refreshed periodically.`;return true;}catch(e){$('market-orderbook').innerHTML=`<div class="empty-state">Order book unavailable: ${escapeHTML(e.message)}</div>`;$('market-terminal-status').textContent=`Neither the WebSocket snapshot nor REST order-book fallback is available: ${e.message}`;return false;}}
function renderMarketBook(){const host=$('market-orderbook');if(!host)return;const bids=marketState.bids.slice(0,12),asks=marketState.asks.slice(0,12),rows=Math.max(bids.length,asks.length);host.innerHTML=Array.from({length:rows},(_,i)=>`<div class="market-book-row"><span class="bid">${bids[i]?`$${number(bids[i][0],4)} · ${number(bids[i][1],5)}`:'—'}</span><span class="ask">${asks[i]?`$${number(asks[i][0],4)} · ${number(asks[i][1],5)}`:'—'}</span></div>`).join('')||(marketState.bookSnapshot?'<div class="empty-state">Order-book snapshot received, but no levels were returned.</div>':'<div class="empty-state">Waiting for order-book snapshot…</div>');}
function connectMarketSocket(){if(marketTerminalSuspended||!marketTerminalStarted||!document.getElementById('view-finances')?.classList.contains('active'))return;if(marketState.socket)try{marketState.socket.close();}catch{};if(marketState.bookTimeout)clearTimeout(marketState.bookTimeout);if(marketState.bookPollTimer)clearInterval(marketState.bookPollTimer);marketState.bookPollTimer=null;marketState.bookSource=null;marketState.trades=[];marketState.bids=[];marketState.asks=[];marketState.bookSnapshot=false;marketState.bookLastMessage=0;renderMarketTrades();renderMarketBook();const ws=new WebSocket('wss://ws-feed.exchange.coinbase.com');marketState.socket=ws;ws.onopen=()=>{if(marketTerminalSuspended||marketState.socket!==ws){try{ws.close();}catch{};return;}ws.send(JSON.stringify({type:'subscribe',product_ids:[marketState.pair],channels:['ticker','matches','level2']}));$('market-terminal-status').textContent=`Coinbase public feed connected · ${marketState.pair} · awaiting level-2 snapshot.`;marketState.bookTimeout=setTimeout(async()=>{if(!marketState.bookSnapshot&&marketState.socket===ws){await loadMarketBookRest();if(marketState.socket===ws)marketState.bookPollTimer=setInterval(loadMarketBookRest,15000);}},10000);};ws.onmessage=e=>{if(marketTerminalSuspended||marketState.socket!==ws)return;try{const d=JSON.parse(e.data);if(d.type==='error'){$('market-terminal-status').textContent=`Exchange feed error: ${d.message||d.reason||'subscription rejected'}`;return;}if(d.product_id&&d.product_id!==marketState.pair)return;marketState.bookLastMessage=Date.now();if(d.type==='ticker'&&d.price){marketState.lastPrice=Number(d.price);$('market-ticker').innerHTML=`<b>${escapeHTML(marketState.pair)}</b><strong>$${number(d.price,4)}</strong><span>Bid $${number(d.best_bid,4)} · Ask $${number(d.best_ask,4)} · 24h volume ${number(d.volume_24h,2)}</span><small>${safeDate(d.time)}</small>`;}if(d.type==='match'){marketState.trades.unshift({price:Number(d.price),size:Number(d.size),side:d.side,time:d.time});marketState.trades=marketState.trades.slice(0,50);renderMarketTrades();}if(d.type==='snapshot'&&(d.product_id===marketState.pair||d.product_id===undefined)){marketState.bookSnapshot=true;marketState.bookSource='WEBSOCKET';if(marketState.bookTimeout)clearTimeout(marketState.bookTimeout);if(marketState.bookPollTimer)clearInterval(marketState.bookPollTimer);marketState.bookPollTimer=null;marketState.bids=(d.bids||[]).map(x=>[Number(x[0]),Number(x[1])]).sort((a,b)=>b[0]-a[0]);marketState.asks=(d.asks||[]).map(x=>[Number(x[0]),Number(x[1])]).sort((a,b)=>a[0]-b[0]);renderMarketBook();}if(d.type==='l2update'&&marketState.bookSource==='WEBSOCKET'){for(const [side,price,size] of d.changes||[]){const arr=side==='buy'?marketState.bids:marketState.asks,idx=arr.findIndex(x=>x[0]===Number(price));if(Number(size)===0){if(idx>=0)arr.splice(idx,1);}else if(idx>=0)arr[idx][1]=Number(size);else arr.push([Number(price),Number(size)]);arr.sort((a,b)=>side==='buy'?b[0]-a[0]:a[0]-b[0]);}marketState.bids=marketState.bids.slice(0,50);marketState.asks=marketState.asks.slice(0,50);renderMarketBook();}}catch{}};ws.onerror=()=>{if(!marketTerminalSuspended&&marketState.socket===ws)$('market-terminal-status').textContent='Coinbase market stream encountered a connection error; attempting REST order-book fallback if needed.';};ws.onclose=async()=>{if(marketTerminalSuspended||marketState.socket!==ws)return;if(marketState.bookTimeout)clearTimeout(marketState.bookTimeout);if(!marketState.bookSnapshot){await loadMarketBookRest();if(marketState.socket===ws)marketState.bookPollTimer=setInterval(loadMarketBookRest,15000);}else $('market-terminal-status').textContent='Market WebSocket disconnected; order-book data may be stale until the REST refresh completes.';};}
function setupMarketTerminal(){if(!$('market-pair'))return;$('market-pair').value=marketState.pair; $('market-pair').addEventListener('change',()=>{marketState.pair=$('market-pair').value;loadMarketCandles();connectMarketSocket();});$('market-timeframes').querySelectorAll('[data-market-range]').forEach(b=>b.addEventListener('click',()=>{marketState.range=b.dataset.marketRange;$('market-timeframes').querySelectorAll('button').forEach(x=>x.classList.toggle('active',x===b));loadMarketCandles();}));loadMarketCandles();connectMarketSocket();}

let marketTerminalStarted=false,marketTerminalSuspended=false;
function stopMarketTerminal(){marketTerminalSuspended=true;if(marketState.bookTimeout)clearTimeout(marketState.bookTimeout);if(marketState.bookPollTimer)clearInterval(marketState.bookPollTimer);marketState.bookTimeout=null;marketState.bookPollTimer=null;const ws=marketState.socket;marketState.socket=null;if(ws){ws.onopen=null;ws.onmessage=null;ws.onerror=null;ws.onclose=null;try{ws.close();}catch{}}marketState.bookSource=null;}
function startMarketTerminal(){if(!marketTerminalStarted||!document.getElementById('view-finances')?.classList.contains('active'))return;marketTerminalSuspended=false;connectMarketSocket();}
let commodityItems=[];const commoditySelectionKey='context.commoditySelection';let commoditySelection=new Set(safeParse(commoditySelectionKey,[]));let commoditySelectionInitialised=LOCAL.getItem(commoditySelectionKey)!==null;let commodityProgressTimer=null,commodityProgressStartedAt=0,commodityProgressLastAt=0,commodityProgressLastPercent=0,commodityProgressRate=null;
function saveCommoditySelection(){LOCAL.setItem(commoditySelectionKey,JSON.stringify([...commoditySelection]));commoditySelectionInitialised=true;}
function commodityGrouped(){const groups={};for(const x of commodityItems)(groups[x.category||'Other commodities']??=[]).push(x);return groups;}
function renderCommodityPickerSummary(){const count=commoditySelection.size,total=commodityItems.length,cats=new Set(commodityItems.filter(x=>commoditySelection.has(x.id)).map(x=>x.category)).size;$('commodity-selected-summary').textContent=`${count} of ${total} available series selected across ${cats} categories.`;}
function renderCommodityCards(){const selected=commodityItems.filter(x=>commoditySelection.has(x.id));const groups={};for(const x of selected)(groups[x.category||'Other commodities']??=[]).push(x);$('commodities-grid').innerHTML=selected.length?Object.entries(groups).map(([category,list])=>`<section class="commodity-group"><h2>${escapeHTML(category)}</h2><div class="commodity-cards">${list.map(x=>`<article class="panel commodity-card ${x.fresh?'':'commodity-stale'}"><div class="commodity-name">${escapeHTML(x.name)}</div><div class="commodity-price">${number(x.latest?.value,4)}</div><div class="commodity-unit">${escapeHTML(x.unit||'')}</div><div class="commodity-date">Latest observation: <b>${escapeHTML(x.latest?.date||'Date unavailable')}</b></div><div class="commodity-source">${escapeHTML(x.source||'Public source')} · ${escapeHTML(x.frequency||'Daily')}</div><div class="commodity-freshness ${x.fresh?'fresh':'stale'}">${x.fresh?'RECENT OBSERVATION':`STALE · ${x.age_days==null?'age unavailable':x.age_days+' days old'}`}</div></article>`).join('')}</div></section>`).join(''):'<div class="panel empty-state">No commodity series are selected. Open Choose Commodities to select the information you want to display.</div>';renderCommodityPickerSummary();}
function renderCommodityPicker(){const host=$('commodity-picker-groups');if(!host)return;const groups=commodityGrouped();host.innerHTML=Object.entries(groups).map(([cat,items])=>`<details class="commodity-picker-group" open><summary><span>${escapeHTML(cat)}</span><span>${items.filter(x=>commoditySelection.has(x.id)).length}/${items.length} selected</span></summary><div class="commodity-group-actions"><button type="button" data-category-all="${escapeAttr(cat)}">SELECT ALL</button><button type="button" data-category-none="${escapeAttr(cat)}">DESELECT ALL</button></div><div class="commodity-options">${items.map(x=>`<label data-commodity-option data-name="${escapeAttr((x.name+' '+x.id).toLowerCase())}"><input type="checkbox" data-commodity-id="${escapeAttr(x.id)}" ${commoditySelection.has(x.id)?'checked':''}><span>${escapeHTML(x.name)}</span><small>${escapeHTML(x.unit||'')} · ${escapeHTML(x.frequency||'Daily')} · ${escapeHTML(x.latest?.date||'')}</small></label>`).join('')}</div></details>`).join('')||'<div class="empty-state">No eligible commodity series were returned.</div>';host.querySelectorAll('[data-commodity-id]').forEach(c=>c.addEventListener('change',()=>{if(c.checked)commoditySelection.add(c.dataset.commodityId);else commoditySelection.delete(c.dataset.commodityId);saveCommoditySelection();renderCommodityPicker();renderCommodityCards();}));host.querySelectorAll('[data-category-all]').forEach(b=>b.addEventListener('click',()=>{for(const x of groups[b.dataset.categoryAll]||[])commoditySelection.add(x.id);saveCommoditySelection();renderCommodityPicker();renderCommodityCards();}));host.querySelectorAll('[data-category-none]').forEach(b=>b.addEventListener('click',()=>{for(const x of groups[b.dataset.categoryNone]||[])commoditySelection.delete(x.id);saveCommoditySelection();renderCommodityPicker();renderCommodityCards();}));}
async function pollCommodityProgress(){
 try{
  const p=await getJSON('/api/commodities/progress'),now=Date.now();
  $('commodity-progress-stage').textContent=p.stage||'Working…';
  $('commodity-progress-detail').textContent=p.detail||'';
  const fill=$('commodity-progress-fill'),percent=Number(p.percent),eta=$('commodity-progress-eta');
  if(Number.isFinite(percent)&&percent>=0){
   const current=clamp(percent,0,100);fill.classList.remove('indeterminate');fill.style.width=`${current}%`;$('commodity-progress-percent').textContent=`${Math.round(current)}%`;
   if(current>commodityProgressLastPercent&&commodityProgressLastAt){
    const elapsed=(now-commodityProgressLastAt)/1000,rate=(current-commodityProgressLastPercent)/Math.max(elapsed,.1);
    commodityProgressRate=commodityProgressRate===null?rate:(commodityProgressRate*.65+rate*.35);
   }
   if(eta){
    if(['complete','error','idle'].includes(p.status))eta.textContent=p.status==='complete'?'ETA: complete':p.status==='error'?'ETA: stopped':'ETA: not running';
    else if(current>=100)eta.textContent='ETA: finalising';
    else if(commodityProgressRate&&commodityProgressRate>0.002){const seconds=Math.ceil((100-current)/commodityProgressRate);eta.textContent=`Estimated remaining: ${Math.floor(seconds/60)}m ${seconds%60}s`;}
    else eta.textContent='ETA: measuring throughput…';
   }
   if(current>commodityProgressLastPercent){commodityProgressLastPercent=current;commodityProgressLastAt=now;}
  }else{fill.classList.add('indeterminate');fill.style.width='34%';$('commodity-progress-percent').textContent='Working…';if(eta)eta.textContent='ETA: measuring throughput…';}
  if(['complete','error','idle'].includes(p.status)&&commodityProgressTimer){clearInterval(commodityProgressTimer);commodityProgressTimer=null;}
 }catch{const eta=$('commodity-progress-eta');if(eta)eta.textContent='ETA: unavailable';}
}
async function loadCommodities(force=false){commodityProgressStartedAt=Date.now();commodityProgressLastAt=0;commodityProgressLastPercent=0;commodityProgressRate=null;$('commodities-status').textContent=force?'Refreshing all available commodity series…':'Checking available commodity data…';$('commodity-progress-stage').textContent='Starting';$('commodity-progress-detail').textContent='Retrieving public datasets and checking their series metadata.';$('commodity-progress-fill').style.width='4%';$('commodity-progress-percent').textContent='4%';if(commodityProgressTimer)clearInterval(commodityProgressTimer);commodityProgressTimer=setInterval(pollCommodityProgress,800);pollCommodityProgress();try{const d=await getJSON('/api/commodities'+(force?'?refresh=1':''));commodityItems=d.items||[];$('commodities-status').textContent=`Data available · ${commodityItems.length} eligible daily series · ${d.fresh_count||0} recent observations · Retrieved ${safeDate(d.retrieved_at)}`;if(!commodityItems.length){$('commodities-grid').innerHTML=`<div class="panel empty-state">No eligible daily commodity observations were returned. ${(d.errors||[]).map(escapeHTML).join(' · ')||escapeHTML(d.note||'Try updating the source data again.')}</div>`;renderCommodityPicker();renderCommodityPickerSummary();return;}const available=new Set(commodityItems.map(x=>x.id));if(!commoditySelectionInitialised){commoditySelection=new Set(available);}else{commoditySelection=new Set([...commoditySelection].filter(x=>available.has(x)));}saveCommoditySelection();renderCommodityPicker();renderCommodityCards();$('commodity-progress-stage').textContent='Data available';$('commodity-progress-fill').classList.remove('indeterminate');$('commodity-progress-fill').style.width='100%';$('commodity-progress-percent').textContent='100%';$('commodity-progress-detail').textContent=`${commodityItems.length} eligible series are available. Choose categories and individual commodities to control which appear below.`;if(d.errors?.length)$('commodities-status').textContent+=` · ${d.errors.length} source dataset(s) unavailable; see source notes.`;}catch(e){$('commodities-status').textContent='Data retrieval failed';$('commodity-progress-stage').textContent='Download failed';$('commodity-progress-detail').textContent=e.message;$('commodity-progress-fill').style.width='0%';$('commodity-progress-percent').textContent='—';$('commodities-grid').innerHTML=`<div class="panel empty-state">Commodity data unavailable: ${escapeHTML(e.message)}</div>`;}finally{if(commodityProgressTimer){clearInterval(commodityProgressTimer);commodityProgressTimer=null;}pollCommodityProgress();}}
$('toggle-commodity-picker').addEventListener('click',()=>{const panel=$('commodity-picker');panel.hidden=!panel.hidden;$('toggle-commodity-picker').setAttribute('aria-expanded',String(!panel.hidden));});$('commodities-select-all').addEventListener('click',()=>{commoditySelection=new Set(commodityItems.map(x=>x.id));saveCommoditySelection();renderCommodityPicker();renderCommodityCards();});$('commodities-select-none').addEventListener('click',()=>{commoditySelection.clear();saveCommoditySelection();renderCommodityPicker();renderCommodityCards();});$('commodity-filter').addEventListener('input',e=>{const q=e.target.value.trim().toLowerCase();document.querySelectorAll('[data-commodity-option]').forEach(el=>{el.hidden=!!q&&!el.dataset.name.includes(q);});});$('refresh-commodities').addEventListener('click',()=>loadCommodities(true));
// ---------- Source register and navigation ----------

$('refresh-cache-diagnostics')?.addEventListener('click',updateCacheStatus);
 const diagnosticsToggle=$('toggle-data-diagnostics'),diagnosticsContent=$('data-diagnostics-content');diagnosticsToggle?.addEventListener('click',async()=>{const show=!!diagnosticsContent?.hidden;if(!diagnosticsContent)return;diagnosticsContent.hidden=!show;diagnosticsToggle.textContent=show?'HIDE DIAGNOSTICS':'SHOW DIAGNOSTICS';diagnosticsToggle.setAttribute('aria-expanded',String(show));if(show)await refreshApplicationDiagnostics();});$('refresh-data-diagnostics')?.addEventListener('click',refreshApplicationDiagnostics);
$('export-context-profile')?.addEventListener('click',exportContextProfile);
$('import-context-profile-file')?.addEventListener('change',event=>{const file=event.target.files?.[0];importContextProfile(file);event.target.value='';});


async function refreshApplicationDiagnostics(){const status=$('data-diagnostics-status'),host=$('data-diagnostics-log');if(status)status.textContent='Retrieving local application/server logs…';try{const result=await getJSON('/api/diagnostics/logs?limit=250');if(host)host.textContent=(result.lines||[]).join('\n')||'No local log entries have been recorded yet.';if(status)status.textContent=`${result.count||0} timestamped entries · Retrieved ${safeDate(result.retrieved_at)} · Sensitive fields are redacted.`;}catch(error){if(status)status.textContent='Diagnostics unavailable: '+String(error?.message||error);if(host)host.textContent='The local server log endpoint could not be reached.';}}
window.addEventListener('load',()=>setTimeout(()=>document.getElementById('context-splash')?.classList.add('hidden'),650),{once:true});
function parseInfrastructureCsv(text){
 const rows=[];let row=[],field='',quoted=false;
 for(let i=0;i<text.length;i++){const ch=text[i];if(quoted){if(ch==='"'&&text[i+1]==='"'){field+='"';i++;}else if(ch==='"')quoted=false;else field+=ch;}else if(ch==='"')quoted=true;else if(ch===','){row.push(field);field='';}else if(ch==='\n'){row.push(field);rows.push(row);row=[];field='';}else if(ch!=='\r')field+=ch;}
 if(field.length||row.length){row.push(field);rows.push(row);}
 if(rows.length<2)throw new Error('The CSV file contains no data rows.');
 const headers=rows.shift().map(value=>value.trim()),normal=headers.map(value=>value.toLowerCase().replace(/[^a-z0-9]+/g,'_'));
 const find=names=>normal.findIndex(value=>names.includes(value));
 const latIndex=find(['lat','latitude','latitude_deg','decimal_latitude','latitude_dd','lat_dd','y']),lonIndex=find(['lon','lng','long','longitude','longitude_deg','decimal_longitude','longitude_dd','lon_dd','x']),wktIndex=find(['wkt','geometry_wkt','geometry','route_wkt','route']);
 const features=[];
 const parsePair=value=>String(value).trim().split(/[\s,]+/).map(Number);
 for(const values of rows){if(!values.some(value=>String(value).trim()))continue;const properties={};headers.forEach((key,i)=>properties[key]=values[i]??'');let geometry=null;
  if(wktIndex>=0&&values[wktIndex]){const wkt=String(values[wktIndex]).trim(),type=(wkt.match(/^([A-Za-z]+)/)||[])[1]?.toUpperCase(),body=wkt.slice(wkt.indexOf('('));if(type==='POINT'){const pair=parsePair(body.replace(/[()]/g,''));if(pair.length>=2&&pair.every(Number.isFinite))geometry={type:'Point',coordinates:pair.slice(0,2)};}else if(type==='LINESTRING'){const coords=body.replace(/[()]/g,'').split(',').map(parsePair).filter(pair=>pair.length>=2&&pair.slice(0,2).every(Number.isFinite)).map(pair=>pair.slice(0,2));if(coords.length>=2)geometry={type:'LineString',coordinates:coords};}}
  if(!geometry&&latIndex>=0&&lonIndex>=0){const lat=Number(values[latIndex]),lon=Number(values[lonIndex]);if(Number.isFinite(lat)&&Number.isFinite(lon)&&Math.abs(lat)<=90&&Math.abs(lon)<=180)geometry={type:'Point',coordinates:[lon,lat]};}
  if(geometry)features.push({type:'Feature',properties,geometry});
 }
 if(!features.length)throw new Error('No usable coordinates found. CSV needs latitude/longitude columns or a WKT Point/LineString geometry column.');
 return {type:'FeatureCollection',features};
}


async function loadSources() {
  try {
    const d = await getJSON('/api/sources'); state.sourceList = d.items || []; $('source-total').textContent = fmt(d.count); $('source-active').textContent = fmt(d.count);
    const host = $('source-list'); host.replaceChildren();
    for (const s of d.items || []) {
      const row = document.createElement('div'); row.className = 'source-row';
      const name = document.createElement('div'); const b = document.createElement('b'); b.textContent = s.name; const small = document.createElement('small'); small.textContent = s.category; name.append(b, small);
      const access = document.createElement('div'); access.className = 'source-cell'; access.textContent = s.access;
      const coverage = document.createElement('div'); coverage.className = 'source-cell'; coverage.textContent = s.coverage;
      const licence = document.createElement('div'); licence.className = 'source-licence'; licence.textContent = s.licence;
      row.append(name, access, coverage, licence); host.appendChild(row);
    }
  } catch (e) { $('source-list').innerHTML = `<div class="empty-state">Source register unavailable: ${escapeHTML(e.message)}</div>`; }
}
const viewLabels = { overview:'SITUATION MAP',statistics:'STATISTICS',events:'EVENTS',news:'NEWS',finances:'CURRENCY',commodities:'COMMODITIES',research:'DOMAIN QUERY',sources:'DATA' };
function switchView(view) {
  document.querySelectorAll('.view').forEach(el=>el.classList.toggle('active',el.id===`view-${view}`));
  document.querySelectorAll('.nav-item').forEach(el=>el.classList.toggle('active',el.dataset.view===view));
  $('crumb-title').textContent=viewLabels[view]||'SITUATION MAP';
  if(view==='statistics'&&!state.worldMetrics[$('stats-country').value||'WLD'])loadStats($('stats-country').value||'WLD');
  if(view==='events')renderEventStream();
  if(view==='news'&&$('news-results').dataset.searched!=='1')$('news-meta').textContent='Enter a search query and press SEARCH. Requests are rate-limited and cached.';
  if(view==='finances'){loadCurrencyPage();}
  if(view==='commodities')loadCommodities();
  if(view==='research')loadSavedDomainQueries();
  if(view==='sources'){updateCacheStatus();}
  if(view==='overview')requestAnimationFrame(()=>{mapSize();state.map.instance?.triggerRepaint();});
}
$('load-statistics').addEventListener('click',()=>loadStats($('stats-country').value));
$('stats-country').addEventListener('change',()=>loadStats($('stats-country').value));
$('stats-country-search').addEventListener('input',filterCountryOptions);
document.querySelectorAll('.nav-item').forEach(b=>b.addEventListener('click',()=>switchView(b.dataset.view)));
function setupDashboardWorkspace(){
 document.querySelectorAll('#selected-location-panel,.selected-location-panel,.map-info-panel,[data-panel-id="map-centre"]').forEach(el=>el.remove());
 const overview=$('view-overview');if(!overview||$('dashboard-workspace'))return;
 const map=overview.querySelector('.map-panel');if(!map)return;const workspace=document.createElement('div');workspace.id='dashboard-workspace';workspace.className='dashboard-workspace';map.before(workspace);
 const sync=$('sync-panel'),metrics=$('dashboard-metrics'),below=overview.querySelector('.map-below-grid');
 let ops=null,reports=null;
 const tools=$('dashboard-layout-tools'),manager=$('dashboard-widget-manager'),manage=$('manage-dashboard-widgets'),reset=$('reset-dashboard-layout');
 let items=[];if(map)items.push(map);if(sync)items.push(sync);
 if(below){
  const station=below.querySelector('[data-panel-id="station-finder"]'),weather=below.querySelector('[data-panel-id="point-weather"]');
  const allEventPanels=[...below.querySelectorAll('.event-panel-below')];const eventPanels=[];for(const panel of allEventPanels)panel.remove();
  ops=document.createElement('div');ops.className='operational-tools-widget dashboard-widget';ops.dataset.widgetId='operational-tools';
  if(station){station.classList.add('dashboard-subwidget');station.dataset.subwidgetId='station-finder';addSubwidgetDragHandle(station,'Move Space Station Finder');ops.append(station);}if(metrics){metrics.classList.add('operational-event-counters','dashboard-subwidget');metrics.dataset.subwidgetId='operational-counters';addSubwidgetDragHandle(metrics,'Move operational counters');ops.append(metrics);}if(weather){weather.classList.add('dashboard-subwidget');weather.dataset.subwidgetId='point-weather';addSubwidgetDragHandle(weather,'Move Weather Search');ops.append(weather);}
  reports=document.createElement('div');reports.className='event-reports-widget dashboard-widget';reports.dataset.widgetId='event-reports';
  const reportsHead=document.createElement('div');reportsHead.className='event-reports-heading';reportsHead.textContent='EVENT REPORTS';const reportsDrag=document.createElement('button');reportsDrag.type='button';reportsDrag.className='widget-drag-handle';reportsDrag.title='Move event reports window';reportsDrag.setAttribute('aria-label','Move event reports window');reportsDrag.textContent='⠿';reportsHead.prepend(reportsDrag);reports.append(reportsHead);
  for(const panel of eventPanels){panel.classList.add('dashboard-subwidget');panel.dataset.subwidgetId=panel.dataset.panelId||panel.id||'event-report';addSubwidgetDragHandle(panel,`Move ${panel.dataset.panelId||'event report'}`);reports.append(panel);}
  const used=new Set([station,weather,...allEventPanels].filter(Boolean));
  const mapControls=below.querySelector('[data-panel-id="map-controls"]');
  const hiddenReadout=below.querySelector('[aria-hidden="true"]');
  if(mapControls)items.push(mapControls);
  if(hiddenReadout)ops.append(hiddenReadout);
  for(const child of [...below.children])if(!used.has(child)&&child!==mapControls&&child!==hiddenReadout)ops.append(child);
  items.push(ops);
  below.remove();
 }
 const ids=new Map([[map,'map'],[sync,'sync']]);
 const defaultSpans={map:12,'map-controls':5,sync:12,'operational-tools':12,'event-reports':12};
 for(const el of items){if(!el)continue;let id=ids.get(el)||el.dataset.widgetId||el.dataset.panelId||el.dataset.metricId||(el.classList.contains('event-panel-below')?'conflict-events':el.classList.contains('map-info-panel')?'map-centre':el.classList.contains('weather-panel')?'point-weather':el.classList.contains('map-controls-panel')?'map-controls':el.classList.contains('station-finder-panel')?'station-finder':'widget-'+items.indexOf(el));if(el.dataset.metricId)id=el.dataset.metricId;el.dataset.widgetId=id;el.classList.add('dashboard-widget');el.style.setProperty('--widget-span',String(defaultSpans[id]||4));if(id==='map'){el.classList.add('dashboard-map-widget');el.style.setProperty('--widget-height',Math.round(window.innerHeight*.8)+'px');}if(id==='sync')el.classList.add('dashboard-sync-widget');
  if(!el.querySelector('.widget-resize-handle')){const grip=document.createElement('button');grip.type='button';grip.className='widget-resize-handle';grip.title='Resize widget';grip.setAttribute('aria-label','Resize '+id+' widget');grip.textContent='◢';el.append(grip);}
  const head=el.querySelector('.map-panel-head,.sync-panel-head,.panel-head');if(head&&!head.querySelector('.widget-drag-handle,.panel-drag-handle')){const drag=document.createElement('button');drag.type='button';drag.className='widget-drag-handle';drag.title='Drag widget to reposition';drag.setAttribute('aria-label','Move '+id+' widget');drag.textContent='⠿';head.prepend(drag);}
  workspace.append(el);
 }
 // Keep visibility controls in a persistent map footer, independent of the windows they control.
 if(tools&&map){tools.classList.add('map-visibility-footer');tools.setAttribute('role','group');tools.setAttribute('aria-label','Situation Map window visibility controls');map.append(tools);tools.hidden=false;}
 if(manage&&manager){manage.addEventListener('click',()=>{manager.hidden=!manager.hidden;manage.setAttribute('aria-expanded',String(!manager.hidden));manage.textContent=manager.hidden?'MANAGE WIDGETS ▾':'HIDE WIDGETS ▴';renderDashboardWidgetManager();});}
 if(reset){reset.addEventListener('click',resetDashboardLayout);}
 applyDashboardLayout();renderDashboardWidgetManager();installDashboardInteractions();if(ops&&reports)installDashboardSubwidgetSorting(ops,reports,metrics);
}
function addSubwidgetDragHandle(panel,label){
 const head=panel.querySelector('.panel-head,.event-panel-head,.metric-panel-head')||panel;
 head.querySelectorAll('.panel-drag-handle,.widget-drag-handle,.subwidget-drag-handle').forEach(child=>child.remove());if([...head.children].some(child=>child.classList?.contains('subwidget-drag-handle')))return;
 const drag=document.createElement('button');drag.type='button';drag.className='subwidget-drag-handle';drag.title=label;drag.setAttribute('aria-label',label);drag.textContent='⠿';head.prepend(drag);
}
function saveDashboardSubwidgetLayout(roots){
 const saved=safeParse('context.dashboardSubLayout',{});
 for(const root of roots.filter(Boolean))for(const el of root.querySelectorAll('.dashboard-subwidget,.metric-chip')){
  if(el.classList.contains('operational-event-counters'))continue;
  const id=el.dataset.subwidgetId||el.dataset.metricId||el.id;if(!id)continue;
  saved[id]={span:Number(el.dataset.subwidgetSpan)||1,height:Number(el.dataset.subwidgetHeight)||0};
 }
 LOCAL.setItem('context.dashboardSubLayout',JSON.stringify(saved));
}
function installDashboardSubwidgetResizing(ops,reports,metrics){
 const saved=safeParse('context.dashboardSubLayout',{});
 const install=(root,selector,defaultColumns,defaultSpan,minHeight)=>{
  if(!root)return;
  root.querySelectorAll(selector).forEach((el,index)=>{
   const isCountersGroup=el.classList.contains('operational-event-counters');
   const id=el.dataset.subwidgetId||el.dataset.metricId||el.id||('subwidget-'+index);if(!el.dataset.subwidgetId&&!el.dataset.metricId)el.dataset.subwidgetId=id;
   const config=saved[id]||{},itemDefault=id==='operational-counters'?6:defaultSpan,span=Math.max(1,Math.min(defaultColumns,Number(config.span)||itemDefault));
   el.dataset.subwidgetSpan=String(span);el.style.gridColumn='span '+span;
   if(Number(config.height)>0&&!isCountersGroup){el.dataset.subwidgetHeight=String(config.height);el.style.height=Number(config.height)+'px';}
   else if(isCountersGroup){delete el.dataset.subwidgetHeight;el.style.removeProperty('height');}
   let handle=[...el.children].find(child=>child.classList?.contains('subwidget-resize-handle'));
   if(isCountersGroup){if(handle)handle.remove();return;}
   if(!handle){handle=document.createElement('button');handle.type='button';handle.className='subwidget-resize-handle';handle.title='Resize panel';handle.setAttribute('aria-label','Resize '+id);handle.textContent='◢';el.append(handle);}
   if(handle.dataset.bound==='1')return;handle.dataset.bound='1';
   handle.addEventListener('pointerdown',event=>{
    event.preventDefault();event.stopPropagation();
    const columns=Math.max(1,getComputedStyle(root).gridTemplateColumns.split(' ').filter(Boolean).length||defaultColumns);
    const startX=event.clientX,startY=event.clientY,startSpan=Number(el.dataset.subwidgetSpan)||defaultSpan;
    const startHeight=el.getBoundingClientRect().height,cellWidth=Math.max(1,root.clientWidth/columns);
    const move=moveEvent=>{
     const nextSpan=Math.max(1,Math.min(columns,startSpan+Math.round((moveEvent.clientX-startX)/cellWidth)));
     const nextHeight=Math.max(minHeight,Math.min(800,startHeight+(moveEvent.clientY-startY)));
     el.dataset.subwidgetSpan=String(nextSpan);el.dataset.subwidgetHeight=String(Math.round(nextHeight));
     el.style.gridColumn='span '+nextSpan;el.style.height=Math.round(nextHeight)+'px';
    };
    const up=()=>{window.removeEventListener('pointermove',move);window.removeEventListener('pointerup',up);saveDashboardSubwidgetLayout([ops,reports,metrics]);};
    window.addEventListener('pointermove',move);window.addEventListener('pointerup',up,{once:true});
   });
  });
 };
 install(ops,'.dashboard-subwidget',12,3,150);
 install(reports,'.dashboard-subwidget',2,1,180);
 install(metrics,'.metric-chip',4,1,80);
}
function installDashboardSubwidgetSorting(ops,reports,metrics){
 if(ops)installSortable(ops,'.dashboard-subwidget','.subwidget-drag-handle','context.dashboardOperationalOrder');
 if(reports)installSortable(reports,'.dashboard-subwidget','.subwidget-drag-handle','context.dashboardReportsOrder');
 if(metrics)installSortable(metrics,'.metric-chip','.metric-drag-handle','context.dashboardMetricsOrder');
 installDashboardSubwidgetResizing(ops,reports,metrics);
}
function defaultDashboardOrder(){return ['map','map-controls','sync','operational-tools','event-reports'];}
function defaultDashboardSpans(){return {map:12,'map-controls':5,sync:12,'operational-tools':12,'event-reports':12};}
function dashboardWidgetLabel(el){const id=el.dataset.widgetId;const map={map:'Map',sync:'Data synchronisation','operational-tools':'Operational tools','event-reports':'Event reports','map-controls':'Map controls'};return map[id]||id;}
function getDashboardWidgets(){return [...document.querySelectorAll('#dashboard-workspace > .dashboard-widget')];}
function applyDashboardSubwidgetVisibility(groups){const childHidden=new Set(safeParse('context.dashboardSubHidden',[])),groupHidden=safeParse('context.dashboardGroupHidden',{});for(const group of Object.values(groups))for(const id of group.children){const el=document.querySelector(`#dashboard-workspace [data-subwidget-id="${CSS.escape(id)}"]`);if(el)el.hidden=!!groupHidden[group.id]||childHidden.has(id);}}
function renderDashboardWidgetManager(){const host=$('dashboard-widget-manager');if(!host)return;const hidden=new Set(safeParse('context.dashboardHidden',[])),childHidden=new Set(safeParse('context.dashboardSubHidden',[])),groupHidden=safeParse('context.dashboardGroupHidden',{}),groups={'operational-tools':{id:'operational-tools',label:'Operational tools',children:['station-finder','operational-counters','point-weather']},'event-reports':{id:'event-reports',label:'Conflict reports',children:['conflict-events']}};let html='<b>VISIBLE DASHBOARD WINDOWS</b>'+getDashboardWidgets().map(el=>{const id=el.dataset.widgetId;return `<label><input type="checkbox" data-widget-visible="${escapeAttr(id)}" ${id==='map'||id==='map-controls'||!hidden.has(id)?'checked':''} ${id==='map'||id==='map-controls'?'disabled':''}>${escapeHTML(dashboardWidgetLabel(el))}</label>`;}).join('');for(const group of Object.values(groups)){const visible=group.children.filter(id=>!childHidden.has(id)).length,all=visible===group.children.length&&!groupHidden[group.id],mixed=!groupHidden[group.id]&&visible>0&&visible<group.children.length;html+=`<div class="dashboard-subvisibility-group"><label><input type="checkbox" data-subwidget-group="${group.id}" ${all?'checked':''}>${group.label}</label>`;for(const id of group.children){if(!document.querySelector(`#dashboard-workspace [data-subwidget-id="${CSS.escape(id)}"]`))continue;html+=`<label class="dashboard-subvisibility-child"><input type="checkbox" data-subwidget-visible="${id}" ${!groupHidden[group.id]&&!childHidden.has(id)?'checked':''}>${escapeHTML(id.replace(/[-_]/g,' '))}</label>`;}html+='</div>';}
host.innerHTML=html;host.querySelectorAll('[data-widget-visible]').forEach(box=>box.addEventListener('change',()=>{const id=box.dataset.widgetVisible,items=new Set(safeParse('context.dashboardHidden',[]));if(box.checked)items.delete(id);else items.add(id);LOCAL.setItem('context.dashboardHidden',JSON.stringify([...items]));const el=document.querySelector(`#dashboard-workspace > [data-widget-id="${CSS.escape(id)}"]`);if(el)el.hidden=!box.checked;requestAnimationFrame(mapSize);}));host.querySelectorAll('[data-subwidget-group]').forEach(box=>{const group=groups[box.dataset.subwidgetGroup],visible=group.children.filter(id=>!childHidden.has(id)).length;box.indeterminate=!groupHidden[group.id]&&visible>0&&visible<group.children.length;let wasMixed=false;const rememberMixed=()=>{wasMixed=box.indeterminate;};box.addEventListener('pointerdown',rememberMixed);box.parentElement?.addEventListener('pointerdown',rememberMixed);box.addEventListener('keydown',event=>{if(event.key===' '||event.key==='Enter')rememberMixed();});box.addEventListener('click',event=>{if(wasMixed){event.preventDefault();wasMixed=false;const saved=safeParse('context.dashboardGroupHidden',{});saved[group.id]=true;LOCAL.setItem('context.dashboardGroupHidden',JSON.stringify(saved));applyDashboardSubwidgetVisibility(groups);renderDashboardWidgetManager();}});box.addEventListener('change',()=>{const saved=safeParse('context.dashboardGroupHidden',{});saved[group.id]=!box.checked;LOCAL.setItem('context.dashboardGroupHidden',JSON.stringify(saved));applyDashboardSubwidgetVisibility(groups);renderDashboardWidgetManager();});});host.querySelectorAll('[data-subwidget-visible]').forEach(box=>box.addEventListener('change',()=>{const saved=new Set(safeParse('context.dashboardSubHidden',[]));if(box.checked)saved.delete(box.dataset.subwidgetVisible);else saved.add(box.dataset.subwidgetVisible);LOCAL.setItem('context.dashboardSubHidden',JSON.stringify([...saved]));applyDashboardSubwidgetVisibility(groups);renderDashboardWidgetManager();}));applyDashboardSubwidgetVisibility(groups);}
function applyDashboardLayout(){const ws=$('dashboard-workspace');if(!ws)return;const saved=safeParse('context.dashboardLayout',{}),hasSaved=!!(saved&&Array.isArray(saved.order)&&saved.widgets),version=LOCAL.getItem('context.dashboardLayoutVersion');let order=hasSaved?[...saved.order]:defaultDashboardOrder();let hidden=new Set(safeParse('context.dashboardHidden',[]));if(!hasSaved){saved.widgets=defaultDashboardSpans();order=defaultDashboardOrder();LOCAL.setItem('context.dashboardLayout',JSON.stringify({order,widgets:saved.widgets}));}if(!saved.widgets)saved.widgets={};if(!hasSaved||version==='045')LOCAL.setItem('context.dashboardLayoutVersion','046');for(const id of order){const el=ws.querySelector(`[data-widget-id="${CSS.escape(id)}"]`);if(el)ws.append(el);}for(const el of getDashboardWidgets()){const id=el.dataset.widgetId,entry=saved.widgets?.[id]||{};const span=clamp(Number(entry.span??(el.style.getPropertyValue('--widget-span')||4)),1,12);el.style.setProperty('--widget-span',String(span));if(entry.height)el.style.setProperty('--widget-height',`${clamp(Number(entry.height),160,1600)}px`);el.hidden=id!=='map'&&id!=='map-controls'&&hidden.has(id);}const mapWidget=ws.querySelector('[data-widget-id="map"]'),controlsWidget=ws.querySelector('[data-widget-id="map-controls"]');if(mapWidget&&controlsWidget){const height=parseFloat(mapWidget.style.getPropertyValue('--widget-height'))||Math.round(window.innerHeight*.8);mapWidget.style.setProperty('--widget-height',height+'px');controlsWidget.style.removeProperty('--widget-height');}}
function saveDashboardLayout(){const widgets=getDashboardWidgets(),data={order:widgets.map(x=>x.dataset.widgetId),widgets:{}};for(const el of widgets)data.widgets[el.dataset.widgetId]={span:Number(el.style.getPropertyValue('--widget-span')||4),height:parseFloat(el.style.getPropertyValue('--widget-height'))||null};LOCAL.setItem('context.dashboardLayout',JSON.stringify(data));}
function resetDashboardLayout(){const ws=$('dashboard-workspace');if(!ws)return;for(const id of defaultDashboardOrder()){const el=ws.querySelector(`[data-widget-id="${CSS.escape(id)}"]`);if(el){ws.append(el);const span=defaultDashboardSpans()[id]||4;el.style.setProperty('--widget-span',String(span));if(id==='map')el.style.setProperty('--widget-height',Math.round(window.innerHeight*.8)+'px');else if(id==='map-controls')el.style.removeProperty('--widget-height');else el.style.removeProperty('--widget-height');el.hidden=false;}}LOCAL.removeItem('context.dashboardLayout');LOCAL.removeItem('context.dashboardHidden');saveDashboardLayout();renderDashboardWidgetManager();requestAnimationFrame(mapSize);notify('Dashboard layout restored.');}
function installDashboardInteractions(){const ws=$('dashboard-workspace');if(!ws||ws.dataset.workspaceReady==='1')return;ws.dataset.workspaceReady='1';let drag=null,resize=null;
 ws.addEventListener('pointerdown',e=>{const grip=e.target.closest('.widget-resize-handle');if(grip){const el=grip.closest('.dashboard-widget');if(!el)return;e.preventDefault();const rect=el.getBoundingClientRect(),cell=Math.max(24,(ws.clientWidth-11*12)/12);resize={el,startX:e.clientX,startY:e.clientY,span:Number(el.style.getPropertyValue('--widget-span')||4),height:parseFloat(el.style.getPropertyValue('--widget-height'))||rect.height,cell,pointerId:e.pointerId};try{grip.setPointerCapture(e.pointerId);}catch{}return;}const handle=e.target.closest('.widget-drag-handle,.panel-drag-handle');if(!handle)return;const el=handle.closest('.dashboard-widget');if(!el)return;e.preventDefault();drag={el,pointerId:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};el.classList.add('dashboard-dragging');try{handle.setPointerCapture(e.pointerId);}catch{} });
 document.addEventListener('pointermove',e=>{if(drag&&e.pointerId===drag.pointerId){if(!drag.moved&&Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)<5)return;drag.moved=true;const target=document.elementFromPoint(e.clientX,e.clientY)?.closest('#dashboard-workspace > .dashboard-widget');if(target&&target!==drag.el&&target.parentElement===ws){const r=target.getBoundingClientRect(),after=e.clientY>r.top+r.height/2;ws.insertBefore(drag.el,after?target.nextElementSibling:target);}return;}if(resize&&e.pointerId===resize.pointerId){const dx=e.clientX-resize.startX,dy=e.clientY-resize.startY;const id=resize.el.dataset.widgetId;let span;if(id==='map'||id==='map-controls'){span=id==='map'?clamp(Math.round(resize.span+dx/resize.cell),7,12):clamp(Math.round(resize.span+dx/resize.cell),1,5);resize.el.style.setProperty('--widget-span',String(span));const counterpart=ws.querySelector(`[data-widget-id="${id==='map'?'map-controls':'map'}"]`);if(counterpart)counterpart.style.setProperty('--widget-span',String(12-span));}else{span=clamp(Math.round(resize.span+dx/resize.cell),1,12);resize.el.style.setProperty('--widget-span',String(span));}const h=clamp(resize.height+dy,id==='map'||id==='map-controls'?Math.round(window.innerHeight*.8):160,1600);resize.el.style.setProperty('--widget-height',`${h}px`);if(id==='map'||id==='map-controls'){const counterpart=ws.querySelector(`[data-widget-id="${id==='map'?'map-controls':'map'}"]`);if(counterpart)counterpart.style.setProperty('--widget-height',`${h}px`);requestAnimationFrame(mapSize);}}}, {passive:true});
 const finish=e=>{if(drag&&(!e||e.pointerId===drag.pointerId)){drag.el.classList.remove('dashboard-dragging');if(drag.moved){saveDashboardLayout();requestAnimationFrame(mapSize);}drag=null;}if(resize&&(!e||e.pointerId===resize.pointerId)){resize=null;saveDashboardLayout();requestAnimationFrame(mapSize);}};document.addEventListener('pointerup',finish);document.addEventListener('pointercancel',finish);
}

function setupSidebar(){const shell=document.querySelector('.app-shell'),key='context.sidebarCollapsed';if(LOCAL.getItem(key)==='1')shell.classList.add('sidebar-collapsed');$('sidebar-collapse').addEventListener('click',()=>{shell.classList.toggle('sidebar-collapsed');LOCAL.setItem(key,shell.classList.contains('sidebar-collapsed')?'1':'0');$('sidebar-collapse').setAttribute('aria-label',shell.classList.contains('sidebar-collapsed')?'Expand workspace menu':'Collapse workspace menu');requestAnimationFrame(mapSize);});}


async function loadRecentBitcoinBlocks(){const host=$('bitcoin-blocks');if(!host)return;host.innerHTML='<div class="empty-state">Retrieving recently confirmed Bitcoin blocks…</div>';try{const d=await getJSON('/api/bitcoin/blocks');if(!d.items?.length)throw new Error((d.errors||[]).join(' · ')||'No recent blocks were returned.');host.innerHTML=d.items.map(x=>`<article class="bitcoin-block-row"><div><b>Block ${fmt(x.height)}</b><small>${safeDate(new Date(x.timestamp*1000).toISOString())} · ${fmt(x.tx_count)} transactions</small></div><div class="bitcoin-block-metrics"><span>${number(x.size/1000000,2)} MB</span><small>Size</small></div><div class="bitcoin-block-metrics"><span>${fmt(x.weight)}</span><small>Weight</small></div><button class="btn subtle small" data-block-hash="${escapeAttr(x.id)}" type="button">DETAILS</button></article>`).join('');$('bitcoin-blocks-status').textContent=`${d.count} recent confirmed blocks · ${d.source} · Retrieved ${safeDate(d.retrieved_at)}`;host.querySelectorAll('[data-block-hash]').forEach(b=>b.addEventListener('click',()=>showBlockDetails(b.dataset.blockHash)));}catch(e){host.innerHTML=`<div class="empty-state">Recent Bitcoin blocks unavailable: ${escapeHTML(e.message)}</div>`;$('bitcoin-blocks-status').textContent='Public block data source currently unavailable.';}}
async function showBlockDetails(hash){const host=$('bitcoin-blocks-status');host.textContent='Loading selected block details…';try{const d=await getJSON(`/api/bitcoin/block?hash=${encodeURIComponent(hash)}`);host.textContent=`Block ${fmt(d.height)} · ${d.tx_count} transactions · Hash ${d.id}`;}catch(e){host.textContent=`Block detail unavailable: ${e.message}`;}}
$('refresh-bitcoin-blocks')?.addEventListener('click',loadRecentBitcoinBlocks);

(function startClock(){const update=()=>$('utc-clock').textContent='UTC '+new Date().toISOString().slice(11,19);update();setInterval(update,1000);setInterval(()=>{if(document.getElementById('view-finances')?.classList.contains('active'))loadRecentBitcoinBlocks();},90000);setInterval(()=>{if(document.getElementById('view-finances')?.classList.contains('active'))updateCryptoStatus();},5000);})();
if(window.__TAURI__?.event?.listen){
 window.__TAURI__.event.listen('context-server-terminated',event=>{
  const message=typeof event?.payload==='string'?event.payload:'The Context background server stopped unexpectedly. Close and restart Context. Diagnostic logs are stored in the Context application-data folder.';
  const detail=$('map-center-detail');if(detail)detail.textContent=message;
  if(typeof notify==='function')notify(message);
 }).catch(()=>{});
}
(async function init(){
  setupSidebar();setupDashboardWorkspace();setupMapTabs();updateCacheStatus();bindMapControls();renderLayerControls();initMap();updateTrackingControl();
  try{await getJSON('/api/health');}catch{notify('Context local server is not responding. Restart START.bat.');}
  await loadSources();await loadCountries();await loadSpaceStations();if(state.layerEnabled.satellite)await loadSatellites();loadSavedDomainQueries();
  loadCoreFeeds();loadConflicts();scheduleConflictRefresh();
  setInterval(loadCoreFeeds,5*60*1000);setInterval(()=>{if(state.loaded.satellites){const now=new Date();state.feeds.satellite=state.feeds.satellite.map(x=>x._tle?{...x,...orbitalPosition(x._tle,now)}:x);if(state.layerEnabled.satellite)renderMap();else updateTrackingControl();const tracked=state.trackedAssetKey?state.feeds.satellite.find(x=>assetKey(x)===state.trackedAssetKey):null;if(tracked&&state.map.instance&&document.getElementById('view-overview')?.classList.contains('active'))state.map.instance.easeTo({center:[tracked.lon,tracked.lat],duration:500});}},7000);
  setMapMode('pan');
})();

function globalDataBytesLabel(value){if(value===null||value===undefined||!Number.isFinite(Number(value)))return'Not measured';const n=Number(value);if(n<1024)return n+' B';if(n<1048576)return(n/1024).toFixed(1)+' KiB';if(n<1073741824)return(n/1048576).toFixed(1)+' MiB';return(n/1073741824).toFixed(2)+' GiB';}
function globalDataRangeLabel(low,high){if(low===null||low===undefined)return'Not measured';const lower=globalDataBytesLabel(low);return high===null||high===undefined?lower+' (upper scenario unavailable)':lower+' – '+globalDataBytesLabel(high)+' (low-confidence scenarios)';}
function renderGlobalDataPreflight(result){
 const set=(id,value)=>{const el=$(id);if(el)el.textContent=value;};
 if(!result){set('global-data-preflight-status','Preflight has not been run. No global download has started.');return;}
 const highOverlap=result.tag_count_high_overlap_scenario,noOverlap=result.tag_count_no_overlap_scenario;
 set('global-data-count-low',highOverlap===null||highOverlap===undefined?'—':fmt(highOverlap));
 set('global-data-count-high',noOverlap===null||noOverlap===undefined?'—':fmt(noOverlap));
 set('global-data-disk-free',globalDataBytesLabel(result.available_disk_bytes));
 if(result.sample_measurement){
  const sample=result.sample_measurement;
  set('global-data-download-size',globalDataRangeLabel(result.download_size_low_bytes,result.download_size_high_bytes));
  set('global-data-temp-size',globalDataRangeLabel(result.temporary_processing_low_bytes,result.temporary_processing_high_bytes));
  set('global-data-final-size',globalDataRangeLabel(result.final_database_low_bytes,result.final_database_high_bytes));
  set('global-data-required-space',globalDataRangeLabel(result.required_free_disk_low_bytes,result.required_free_disk_high_bytes));
  const jsonRate=sample.json_bytes_per_feature_min===null||sample.json_bytes_per_feature_min===undefined?'—':globalDataBytesLabel(sample.json_bytes_per_feature_min)+'–'+globalDataBytesLabel(sample.json_bytes_per_feature_max)+'/feature';
  const dbRate=sample.sqlite_bytes_per_feature_min===null||sample.sqlite_bytes_per_feature_min===undefined?'—':globalDataBytesLabel(sample.sqlite_bytes_per_feature_min)+'–'+globalDataBytesLabel(sample.sqlite_bytes_per_feature_max)+'/feature';
  set('global-data-sample-status',sample.successful_regions+'/4 sample regions · '+fmt(sample.sample_feature_count||0)+' features · JSON '+jsonRate+' · SQLite/RTree '+dbRate+' · '+(sample.confidence||'unknown')+' confidence');
  window.__contextGlobalSampleMeasured=true;
 }else if(!window.__contextGlobalSampleMeasured){
  set('global-data-download-size','Not measured');set('global-data-temp-size','Not measured');set('global-data-final-size','Not measured');set('global-data-required-space','Not measured');
  set('global-data-sample-status','Representative sample measurements have not been run.');
 }
 set('global-data-local-db-size',globalDataBytesLabel(result.local_global_database_bytes));
 set('global-data-local-records',result.local_global_record_count===undefined?'—':fmt(result.local_global_record_count));
 set('global-data-local-index',result.local_global_spatial_index||'—');
 if(result.size_estimate_note)set('global-data-preflight-note',result.size_estimate_note);
 const status=result.status==='not_run'?'Preflight not run':result.status==='unavailable'?'Source metadata unavailable':result.status==='partial'?'Partial tag metadata returned':result.status==='measured'?'Tag metadata queried':'Preflight status unavailable';
 const freshness=result.source_freshness?' · Taginfo data through '+result.source_freshness:'';
 const sampleStatus=result.sample_measurement?' · '+result.sample_measurement.successful_regions+'/4 bounded sample regions':' · sample not run';
 const diskStatus=result.disk_space_assessment?' · disk assessment: '+result.disk_space_assessment.replaceAll('_',' '):'';
 const acquisitionMessage=result.sample_measurement?'Only bounded sample geometry was queried; no global feature dataset was downloaded.':'No geometry was queried; no global feature dataset was downloaded.';
 set('global-data-preflight-status',status+freshness+sampleStatus+diskStatus+'. '+acquisitionMessage);
}
let globalExtractCatalog=null;
let globalAcquisitionPollTimer=null;
const GLOBAL_DATA_MAX_SELECTED_EXTRACTS=50;

function globalAcquisitionSelectedIds(){return [...document.querySelectorAll('[data-global-extract]:checked')].map(box=>box.value);}
function globalExtractHasMeasuredSize(item){return !!item&&typeof item.size_bytes==='number'&&Number.isFinite(item.size_bytes)&&item.size_bytes>=0;}
function globalExtractOverlaps(ids){
 const values=[...new Set(ids.map(value=>String(value).replace(/^\/+|\/+$/g,'')))],pairs=[];
 for(const parent of values)for(const child of values)if(parent!==child&&child.startsWith(parent+'/'))pairs.push([parent,child]);
 return pairs;
}
function filterGlobalExtractCatalog(){
 const query=String($('global-data-extract-search')?.value||'').trim().toLowerCase();
 document.querySelectorAll('[data-global-extract-row]').forEach(row=>{row.hidden=!!query&&!String(row.dataset.search||'').includes(query);});
}
function renderGlobalExtractCatalog(selectedIds=[]){
 const host=$('global-data-acquisition-catalog');if(!host)return;
 const selected=new Set(selectedIds),extracts=globalExtractCatalog?.extracts||[];
 host.innerHTML=extracts.map(item=>{
  const depth=Math.max(0,Math.min(8,Number(item.depth)||0)),measured=globalExtractHasMeasuredSize(item);
  const pathName=String(item.path_name||item.id||item.name||'');
  const searchText=(String(item.name||'')+' '+pathName+' '+String(item.id||'')).toLowerCase();
  return '<label class="global-extract-option" data-global-extract-row data-search="'+escapeAttr(searchText)+'" style="margin-left:'+depth*12+'px"><input type="checkbox" data-global-extract value="'+escapeAttr(item.id)+'" '+(selected.has(item.id)?'checked':'')+'><span><b>'+escapeHTML(item.name)+'</b><small>'+escapeHTML(pathName)+' · '+escapeHTML(item.id)+' · '+(measured?globalDataBytesLabel(item.size_bytes):'size not measured')+'</small></span></label>';
 }).join('')||'<div class="empty-state">No regional extracts were returned by Geofabrik.</div>';
 const selection=document.createElement('div');selection.id='global-data-acquisition-selection';selection.className='small-status';host.append(selection);
 host.querySelectorAll('[data-global-extract]').forEach(box=>box.addEventListener('change',updateGlobalAcquisitionSelection));
 filterGlobalExtractCatalog();updateGlobalAcquisitionSelection();
}
function updateGlobalAcquisitionSelection(){
 const selected=globalAcquisitionSelectedIds(),rows=(globalExtractCatalog?.extracts||[]).filter(item=>selected.includes(item.id));
 const unknown=rows.filter(item=>!globalExtractHasMeasuredSize(item)).length;
 const measuredBytes=rows.reduce((sum,item)=>sum+(globalExtractHasMeasuredSize(item)?item.size_bytes:0),0);
 const overlaps=globalExtractOverlaps(selected);
 const free=globalExtractCatalog?.available_disk_bytes;
 const largestPacketBytes=Math.max(0,...rows.filter(globalExtractHasMeasuredSize).map(item=>item.size_bytes));
 const minimumDiskBytes=largestPacketBytes?largestPacketBytes*3+5*1024**3:0;
 const diskSufficient=typeof free==='number'&&free>=minimumDiskBytes;
 const host=$('global-data-acquisition-selection');
 if(host){
  if(!rows.length)host.textContent='No extracts selected. Search the hierarchy, select one or more areas, then measure their PBF sizes.';
  else host.textContent=rows.length+' extracts selected · '+(unknown?'at least ':'')+globalDataBytesLabel(measuredBytes)+' measured PBF payload · '+unknown+' size(s) still to measure · largest packet '+globalDataBytesLabel(largestPacketBytes)+' · minimum free disk '+globalDataBytesLabel(minimumDiskBytes)+' · available disk '+globalDataBytesLabel(free)+(diskSufficient?' · disk preflight sufficient':' · INSUFFICIENT / UNKNOWN DISK SPACE')+(overlaps.length?' · OVERLAPPING PARENT/CHILD SELECTION — choose one level only':'')+(rows.length>GLOBAL_DATA_MAX_SELECTED_EXTRACTS?' · select no more than 50 extracts per measurement':'');
 }
 const measure=$('global-data-measure-selected');
 if(measure)measure.disabled=!rows.length||!unknown||overlaps.length>0||rows.length>GLOBAL_DATA_MAX_SELECTED_EXTRACTS;
 const confirm=$('global-data-acquisition-confirm')?.checked===true,start=$('global-data-acquisition-start');
 if(start)start.disabled=!confirm||!rows.length||unknown>0||overlaps.length>0||!diskSufficient||largestPacketBytes>9000000000||rows.length>GLOBAL_DATA_MAX_SELECTED_EXTRACTS;
}
async function loadGlobalExtractCatalog(){
 const host=$('global-data-acquisition-catalog'),status=$('global-data-acquisition-status'),button=$('global-data-catalog-refresh');
 if(!host)return;
 if(button){button.disabled=true;button.textContent='LOADING CATALOGUE…';}
 if(status)status.textContent='Retrieving the complete Geofabrik regional hierarchy. This reads catalogue metadata only; no PBF data files are downloaded and size probes are deferred until you select areas.';
 try{
  const result=await getJSON('/api/global-data/catalog');
  if(!Array.isArray(result.extracts))throw new Error('Geofabrik returned no usable regional catalogue.');
  globalExtractCatalog=result;renderGlobalExtractCatalog();
  if(status)status.textContent=(result.extracts.length||0)+' regional extracts loaded across all available hierarchy levels. Select up to 50 non-overlapping areas, then measure their compressed PBF sizes. No PBF data has been downloaded.';
 }catch(error){if(status)status.textContent='Catalogue unavailable: '+String(error?.message||error)+'. No download was started.';}
 finally{if(button){button.disabled=false;button.textContent='REFRESH EXTRACT CATALOGUE';}}
}
async function measureGlobalSelectedExtracts(){
 const ids=globalAcquisitionSelectedIds(),button=$('global-data-measure-selected'),status=$('global-data-acquisition-status');
 if(!ids.length)return;
 if(ids.length>GLOBAL_DATA_MAX_SELECTED_EXTRACTS){if(status)status.textContent='Measure no more than 50 regional extracts at a time.';return;}
 const overlaps=globalExtractOverlaps(ids);if(overlaps.length){if(status)status.textContent='Measurement blocked: the selection includes overlapping parent and child extracts. Choose one level for each area.';return;}
 if(button){button.disabled=true;button.textContent='MEASURING SELECTED…';}
 if(status)status.textContent='Measuring selected PBF Content-Length values and source checksums. This is metadata-only; no PBF data files are being downloaded.';
 try{
  const result=await postJSON('/api/global-data/catalog/measure',{region_ids:ids});
  const measured=new Map((result.extracts||[]).map(item=>[item.id,item]));
  globalExtractCatalog.extracts=(globalExtractCatalog.extracts||[]).map(item=>measured.has(item.id)?{...item,...measured.get(item.id)}:item);
  globalExtractCatalog.available_disk_bytes=result.available_disk_bytes??globalExtractCatalog.available_disk_bytes;
  renderGlobalExtractCatalog(ids);
  const rows=ids.map(id=>measured.get(id)).filter(Boolean),unknown=rows.filter(item=>!globalExtractHasMeasuredSize(item)).length;
  const total=rows.reduce((sum,item)=>sum+(globalExtractHasMeasuredSize(item)?item.size_bytes:0),0);
  if(status)status.textContent=rows.length+' selected extracts checked · '+globalDataBytesLabel(total)+' measured compressed PBF payload · '+unknown+' size(s) unavailable. '+(unknown?'Retry measurement or choose another extract.':'Review the measured packet sizes and available disk space before confirming.');
 }catch(error){if(status)status.textContent='Selected size measurement failed: '+String(error?.message||error)+'. No data download was started.';}
 finally{if(button){button.textContent='MEASURE SELECTED SIZES';updateGlobalAcquisitionSelection();}}
}
function globalDataDurationLabel(seconds){
 if(!Number.isFinite(seconds)||seconds<0)return'calculating';
 const total=Math.ceil(seconds);
 if(total<60)return total+'s';
 if(total<3600)return Math.floor(total/60)+'m '+(total%60)+'s';
 return Math.floor(total/3600)+'h '+Math.floor((total%3600)/60)+'m';
}
function globalAcquisitionEtaLabel(state){
 if(state.phase==='processing')return'Importing features; import ETA not yet measured';
 if(state.phase!=='downloading')return state.phase==='complete'?'Acquisition complete':state.phase==='paused'?'Paused':state.phase==='failed'?'Failed':'Preparing';
 const started=Date.parse(state.phase_started_at||'');
 const elapsed=(Date.now()-started)/1000;
 const initial=Number(state.current_extract_initial_bytes||0);
 const current=Number(state.current_extract_downloaded_bytes||0);
 const total=Number(state.current_extract_size_bytes||0);
 const transferred=Math.max(0,current-initial);
 const remaining=Math.max(0,total-current);
 if(remaining===0)return'Download complete; importing';
 if(!Number.isFinite(started)||elapsed<3||transferred<=0)return'Download ETA calculating';
 const rate=transferred/elapsed,totalRemaining=Math.max(0,Number(state.total_bytes||0)-Number(state.downloaded_bytes||0));
 return'Remaining ~'+globalDataDurationLabel(totalRemaining/rate)+' at '+globalDataBytesLabel(rate)+'/s';
}
function renderGlobalAcquisitionState(state){
 const status=$('global-data-acquisition-status');if(!status)return;
 if(!state||state.status==='not_started'){status.textContent='No bulk acquisition has started.';return;}
 const pct=Number.isFinite(Number(state.progress_percent))?Number(state.progress_percent).toFixed(1)+'%':'progress unavailable';
 const totalBytes=Math.max(0,Number(state.total_bytes)||0),downloadedBytes=Math.max(0,Number(state.downloaded_bytes)||0),remainingBytes=Math.max(0,totalBytes-downloadedBytes),progressValue=Math.max(0,Math.min(100,Number(state.progress_percent)||0));
 status.textContent='Status: '+String(state.status||'unknown')+' · Phase: '+String(state.phase||'unknown')+' · '+pct+' · Download size '+globalDataBytesLabel(totalBytes)+' · Downloaded '+globalDataBytesLabel(downloadedBytes)+' · Remaining '+globalDataBytesLabel(remainingBytes)+' · '+globalAcquisitionEtaLabel(state)+' · '+fmt(state.objects_scanned||0)+' OSM objects scanned · '+fmt(state.features_written||0)+' features written'+(state.current_extract?' · Current: '+state.current_extract:'')+(state.error?' · '+state.error:'');
 const progress=$('global-data-acquisition-progress'),fill=$('global-data-acquisition-fill'),percent=$('global-data-acquisition-percent'),stage=$('global-data-acquisition-stage'),detail=$('global-data-acquisition-size-detail'),eta=$('global-data-acquisition-eta');
 if(progress)progress.hidden=state.status==='not_started';
 if(fill)fill.style.width=progressValue+'%';if(percent)percent.textContent=progressValue.toFixed(1)+'%';
 if(stage)stage.textContent=String(state.phase||state.status||'Acquisition').replaceAll('_',' ').toUpperCase();
 if(detail)detail.textContent='Total '+globalDataBytesLabel(totalBytes)+' · Downloaded '+globalDataBytesLabel(downloadedBytes)+' · Remaining '+globalDataBytesLabel(remainingBytes);
 if(eta)eta.textContent=globalAcquisitionEtaLabel(state);
 const pause=$('global-data-acquisition-pause');if(pause)pause.disabled=state.status!=='running';
 if(state.status==='running'&&globalAcquisitionPollTimer===null)globalAcquisitionPollTimer=setTimeout(pollGlobalAcquisition,1800);
 if(state.status!=='running'&&globalAcquisitionPollTimer!==null){clearTimeout(globalAcquisitionPollTimer);globalAcquisitionPollTimer=null;}
}
async function pollGlobalAcquisition(){
 globalAcquisitionPollTimer=null;
 try{renderGlobalAcquisitionState(await getJSON('/api/global-data/acquisition'));}
 catch(error){const status=$('global-data-acquisition-status');if(status)status.textContent='Acquisition status unavailable: '+String(error?.message||error);}
}
async function startGlobalBulkAcquisition(){
 const status=$('global-data-acquisition-status'),button=$('global-data-acquisition-start');
 const regionIds=globalAcquisitionSelectedIds(),selected=(globalExtractCatalog?.extracts||[]).filter(item=>regionIds.includes(item.id));
 const selectedBytes=selected.reduce((sum,item)=>sum+(globalExtractHasMeasuredSize(item)?item.size_bytes:0),0);
 const overlaps=globalExtractOverlaps(regionIds),unknown=selected.some(item=>!globalExtractHasMeasuredSize(item));
 if(!regionIds.length||!$('global-data-acquisition-confirm')?.checked)return;
 if(unknown||overlaps.length||selected.length!==regionIds.length){
  if(status)status.textContent='Acquisition blocked: measure every selected extract and remove overlapping parent/child selections. Available disk space and per-packet processing limits are checked by the acquisition service.';
  return;
 }
 button.disabled=true;button.textContent='STARTING…';
 try{
  const expected_sizes=Object.fromEntries(selected.map(item=>[item.id,item.size_bytes]));
  const result=await postJSON('/api/global-data/start',{region_ids:regionIds,expected_sizes,confirm:true});
  if(status)status.textContent='Acquisition started for '+regionIds.length+' regional extracts. '+globalDataBytesLabel(result.download_bytes)+' measured PBF payload. Temporary location-index and final database growth remain unmeasured.';
  $('global-data-acquisition-confirm').checked=false;
  renderGlobalAcquisitionState(await getJSON('/api/global-data/acquisition'));
 }catch(error){
  const changed=error?.details?.measured_extracts;
  if(Array.isArray(changed)&&changed.length){
   const measured=new Map(changed.map(item=>[item.id,item]));
   globalExtractCatalog.extracts=(globalExtractCatalog.extracts||[]).map(item=>measured.has(item.id)?{...item,...measured.get(item.id)}:item);
   renderGlobalExtractCatalog(regionIds);if($('global-data-acquisition-confirm'))$('global-data-acquisition-confirm').checked=false;
   if(status)status.textContent='Acquisition paused before download because the measured PBF size changed. Updated measurements are displayed; review them and explicitly confirm again.';
  }else if(status)status.textContent='Acquisition not started: '+String(error?.message||error)+'. Review free space and catalogue measurements.';
 }
 finally{button.textContent='DOWNLOAD SELECTED DATASETS';updateGlobalAcquisitionSelection();}
}
async function initGlobalBulkAcquisition(){
 $('global-data-catalog-refresh')?.addEventListener('click',loadGlobalExtractCatalog);
 $('global-data-select-all')?.addEventListener('click',()=>{
  const topLevel=new Set((globalExtractCatalog?.extracts||[]).filter(item=>Number(item.depth)===0).map(item=>item.id));
  document.querySelectorAll('[data-global-extract]').forEach(box=>{box.checked=topLevel.has(box.value);});
  updateGlobalAcquisitionSelection();
 });
 $('global-data-extract-search')?.addEventListener('input',filterGlobalExtractCatalog);
 $('global-data-measure-selected')?.addEventListener('click',measureGlobalSelectedExtracts);
 $('global-data-acquisition-confirm')?.addEventListener('change',updateGlobalAcquisitionSelection);
 $('global-data-acquisition-start')?.addEventListener('click',startGlobalBulkAcquisition);
 $('global-data-acquisition-pause')?.addEventListener('click',async()=>{
  const button=$('global-data-acquisition-pause');button.disabled=true;
  try{await postJSON('/api/global-data/pause',{});if($('global-data-acquisition-status'))$('global-data-acquisition-status').textContent='Pause requested. The current transfer chunk will finish; the partial file will be retained for resume.';pollGlobalAcquisition();}
  catch(error){if($('global-data-acquisition-status'))$('global-data-acquisition-status').textContent='Pause request failed: '+String(error?.message||error);}
 });
 try{renderGlobalAcquisitionState(await getJSON('/api/global-data/acquisition'));}catch{}
}

let offlineManagerInventory=null;
const offlineManagerSelection=new Set();
function offlineManagerSize(bytes){const value=Number(bytes)||0;if(value<1024)return value+' B';const units=['KB','MB','GB','TB'];let amount=value/1024,index=0;while(amount>=1024&&index<units.length-1){amount/=1024;index++;}return amount.toFixed(amount>=100?0:amount>=10?1:2)+' '+units[index];}
function offlineManagerAge(seconds){if(!Number.isFinite(Number(seconds)))return'update time unavailable';const n=Math.max(0,Number(seconds));if(n<60)return'updated less than a minute ago';if(n<3600)return Math.floor(n/60)+' minutes old';if(n<86400)return Math.floor(n/3600)+' hours old';return Math.floor(n/86400)+' days old';}
let pageAcquisitionQueue=null;
async function requestPageDataset(url){
 if(url==='/api/empire/package/start'){
  if(!window.__contextAcquisitionConfirmed){
   const [packageState,diskState]=await Promise.all([getJSON('/api/empire/package'),getJSON('/api/offline-manager/estimate')]);
   const free=diskState.free_bytes;
   const message='Acquire the complete Empire historical polity dataset?\\n\\nExpected total download size: not published by the providers.\\nExisting local package: '+offlineManagerSize(packageState.local_bytes||0)+'.\\nAvailable disk space: '+(Number.isFinite(free)?offlineManagerSize(free):'unknown')+'.\\nProgress will report processed records and actual downloaded bytes; total bytes, remaining bytes and byte-based ETA are unavailable.\\n\\nThe package remains incomplete if required briefs or licence-eligible heraldry cannot be acquired.';
   if(!window.confirm(message))return{status:'cancelled'};
  }
  await postJSON(url,{confirm:true});
  const started=Date.now();
  while(Date.now()-started<6*60*60*1000){
   const state=await getJSON('/api/empire/package');
   if(state.complete)return{status:'ok',package:state};
   if(['failed','paused','incomplete'].includes(state.state))throw new Error(state.error||('Empire package '+state.state+'; see component gaps in the Empire page.'));
   if(state.state!=='downloading'&&state.state!=='not_downloaded')throw new Error('Empire package acquisition stopped in state '+state.state+'.');
   await new Promise(resolve=>setTimeout(resolve,1500));
  }
  throw new Error('Empire package acquisition exceeded the six-hour session limit; completed files remain cached and the operation can be resumed.');
 }
 return getJSON(url);
}
function acquisitionQueue(){return pageAcquisitionQueue||=createAcquisitionQueue(requestPageDataset,()=>renderSharedPageDatasets());}
function renderSharedPageDatasets(){renderPageDatasets(offlineManagerInventory,acquisitionQueue(),{onAcquired:refreshOfflineManagerInventory,openManager:()=>$('open-offline-data-manager')?.click()});}
let sizeEstimates={},sizeEstimateState={},diskFreeBytes=null,estimatingSizes=false;
function estimateLabel(item){
 const state=sizeEstimateState[item.key],found=sizeEstimates[item.key];
 if(state==='checking')return'Download size: checking…';
 if(found)return'Download size: '+offlineManagerSize(found.bytes)+(found.stale?' (earlier measurement; latest check failed)':'');
 if(state==='failed')return'Download size: check failed; press Estimate Size to retry';
 return'Download size: Unknown'+(state==='unavailable'?' (not published by the source)':'');
}
async function estimateOfflineSizes(){
 const button=$('offline-manager-estimate');if(estimatingSizes||!offlineManagerInventory)return;
 estimatingSizes=true;if(button)button.disabled=true;
 const queue=(offlineManagerInventory.datasets||[]).filter(item=>offlineManagerSelectable(item)&&item.offline!=='bundle');
 let done=0;const total=queue.length;
 const worker=async()=>{for(let item;(item=queue.shift());){
  sizeEstimateState[item.key]='checking';renderOfflineManager(offlineManagerInventory);
  try{const result=await getJSON('/api/offline-manager/estimate?key='+encodeURIComponent(item.key));
   if(result.bytes)sizeEstimates[item.key]=result;sizeEstimateState[item.key]=result.stale?'failed':result.status;
  }catch(error){sizeEstimateState[item.key]='failed';}
  if(button)button.textContent='ESTIMATING '+(++done)+'/'+total;renderOfflineManager(offlineManagerInventory);
 }};
 try{await Promise.all([worker(),worker(),worker()]);}
 finally{estimatingSizes=false;if(button){button.disabled=false;button.textContent='ESTIMATE SIZE';}}
}
async function loadSavedSizeEstimates(){
 try{const saved=await getJSON('/api/offline-manager/estimate');sizeEstimates={...saved.estimates,...sizeEstimates};diskFreeBytes=saved.free_bytes;
  if(offlineManagerInventory)renderOfflineManager(offlineManagerInventory);}catch(error){console.debug('Saved size estimates unavailable',error);}
}
function offlineManagerSelectable(item){
 const actions=(item.actions||(item.action?[item.action]:[])).filter(Boolean);
 return actions.length>0||(item.offline==='bundle'&&String(item.key||'').startsWith('osm-'));
}
function syncOfflineManagerSelectionControls(){
 const inventory=offlineManagerInventory;if(!inventory)return;
 const pageSelection=window.__contextPageDatasetSelection;
 const osmItems=(inventory.datasets||[]).filter(item=>item.offline==='bundle'&&String(item.key||'').startsWith('osm-'));
 const osmChosen=Boolean(pageSelection?.has('bundle:osm-infrastructure'))||[...offlineManagerSelection].some(key=>String(key).startsWith('osm-'));
 if(osmChosen){for(const item of osmItems)offlineManagerSelection.add(item.key);pageSelection?.add('bundle:osm-infrastructure');}
 else{for(const item of osmItems)offlineManagerSelection.delete(item.key);pageSelection?.delete('bundle:osm-infrastructure');}
 if(pageSelection){
  for(const item of inventory.datasets||[]){
   const actions=(item.actions||(item.action?[item.action]:[])).filter(Boolean);
   if(!actions.length||item.offline==='bundle')continue;
   if(actions.some(url=>pageSelection.has(url)))offlineManagerSelection.add(item.key);
   else offlineManagerSelection.delete(item.key);
  }
 }
 const host=$('offline-manager-list');
 if(host)for(const input of host.querySelectorAll('[data-offline-dataset]')){input.checked=offlineManagerSelection.has(input.dataset.offlineDataset);input.disabled=Boolean(window.__contextGlobalAcquisitionRunning||window.__contextSnapshotQueueRunning);}
 const selected=(inventory.datasets||[]).filter(item=>offlineManagerSelection.has(item.key));
 const osmSelected=selected.filter(item=>item.offline==='bundle'&&String(item.key||'').startsWith('osm-'));
 const masterKeys=new Set(['spaceports-wikidata','airports-ourairports','energy-nuclear-wikidata']);
 const masterSelected=selected.filter(item=>masterKeys.has(item.key)||String(item.key||'').startsWith('osm-'));
 const snapshotSelected=selected.filter(item=>!masterKeys.has(item.key)&&!String(item.key||'').startsWith('osm-')&&(item.actions||(item.action?[item.action]:[])).filter(Boolean).length);
 const ids=masterSelected.map(item=>item.key);
 const labels=masterSelected.map(item=>item.label);
 let snapshotActions=snapshotSelected.flatMap(item=>(item.actions||(item.action?[item.action]:[])).filter(Boolean).map(url=>({key:item.key,label:item.label,url})));
 if(masterSelected.some(item=>item.key==='airports-ourairports'))snapshotActions=snapshotActions.filter(task=>task.key!=='ourairports');
 const snapshotLabels=[...new Set(snapshotActions.map(task=>task.label))];
 const snapshotActionCategories=new Set(snapshotActions.map(task=>task.key)).size;
 const sharedEstimates=osmSelected.map(item=>Number(item.estimate_bytes)).filter(n=>Number.isFinite(n)&&n>0);
 const totals=summarizeEstimates(selected,sizeEstimates,sharedEstimates.length?Math.max(...sharedEstimates):null);
 const knownBytes=totals.download||0,unknown=totals.unknown;
 const sizeText='Selected download payload: '+(totals.download===null?'Unknown':offlineManagerSize(totals.download)+(unknown?' plus unknown sizes':''))+
  ' · existing cached data: '+offlineManagerSize(totals.cached)+(unknown?' · '+unknown+' dataset(s) without a reliable estimate':'')+
  ' · extracted/imported storage growth: Unknown where providers do not publish it'+
  (totals.download===null?' · additional free space required: Unknown':' · minimum additional free space: '+offlineManagerSize(totals.download)+' (payload only; excludes unknown extraction/import growth)')+
  (osmSelected.length?' · shared-file reuse: one common OSM packet set counted once; completed packets reused':'')+
  (Number.isFinite(diskFreeBytes)?' · available disk space: '+offlineManagerSize(diskFreeBytes):'');
 window.__contextOfflineSelection={ids,include_osm:osmSelected.length>0,labels,snapshot_actions:snapshotActions,snapshot_labels:snapshotLabels,known_estimate_bytes:knownBytes,unknown_estimate_count:unknown,size_text:sizeText};
 const downloadButton=$('gd-start');if(downloadButton){downloadButton.textContent=window.__contextGlobalAcquisitionRunning?'DOWNLOADING…':window.__contextSnapshotQueueRunning?'REFRESHING…':'DOWNLOAD DATA';downloadButton.disabled=Boolean(window.__contextGlobalAcquisitionRunning||window.__contextSnapshotQueueRunning)||!(ids.length||snapshotActions.length);}
 const summary=$('offline-manager-selection-summary');
 if(summary){
  summary.textContent=selected.length
   ?selected.length+' logical categories selected · '+(osmSelected.length?'one shared OSM global packet set counted once · ':'')+
    sizeText+
    ' · '+masterSelected.length+' selected for global acquisition; '+snapshotActionCategories+' selected for snapshot refresh ('+snapshotActions.length+' refresh actions).'
   :'No downloadable datasets selected.';
 }
 const acquisitionBusy=Boolean(window.__contextGlobalAcquisitionRunning||window.__contextSnapshotQueueRunning);
 for(const id of ['offline-manager-select-all','offline-manager-select-all-not-local','offline-manager-clear-selection','offline-manager-refresh-selected']){const control=$(id);if(control)control.disabled=acquisitionBusy||control.id==='offline-manager-refresh-selected'&&!snapshotActions.length;}
 const refreshButton=$('offline-manager-refresh-selected');
 if(refreshButton)refreshButton.disabled=acquisitionBusy||!snapshotActions.length;
}
window.__contextSyncOfflineManagerSelection=syncOfflineManagerSelectionControls;
function renderOfflineManager(inventory){
 offlineManagerInventory=inventory;renderSharedPageDatasets();
 const host=$('offline-manager-list');if(!host)return;host.replaceChildren();
 const levelGroups=[
  {id:'global',title:'LEVEL 1 · GLOBAL OVERVIEW',description:'Worldwide snapshots and lightweight global datasets. Live-only feeds remain streamed and are not presented as complete offline archives.'},
  {id:'regional',title:'LEVEL 2 · REGIONAL / CONTINENTAL',description:'Geofabrik / OpenStreetMap regional and country extracts. Shared OSM layers use one physical packet set; sizes are not additive.'},
  {id:'local',title:'LEVEL 3 · LOCAL / HIGH DETAIL',description:'Viewport-specific infrastructure, map tiles and local detail cached as viewed; this is not a complete global archive.'}
 ];
 const grouped=new Map(levelGroups.map(level=>[level.id,(inventory.datasets||[]).filter(item=>(item.acquisition_level||'global')===level.id)]));
 const levelHosts=new Map();
 for(const level of levelGroups){const items=grouped.get(level.id)||[];if(!items.length)continue;const section=document.createElement('section');section.className='offline-manager-level';section.dataset.level=level.id;const heading=document.createElement('h3');heading.textContent=level.title;const description=document.createElement('p');description.textContent=level.description;section.append(heading,description);host.append(section);levelHosts.set(level.id,section);}
 for(const item of inventory.datasets||[]){
  const row=document.createElement('div');row.className='offline-manager-row';
  const main=document.createElement('div');main.className='offline-manager-row-main';
  const actions=(item.actions||(item.action?[item.action]:[])).filter(Boolean);
  if(offlineManagerSelectable(item)){
   const label=document.createElement('label'),checkbox=document.createElement('input');
   checkbox.type='checkbox';checkbox.dataset.offlineDataset=item.key;checkbox.checked=offlineManagerSelection.has(item.key);checkbox.disabled=Boolean(window.__contextGlobalAcquisitionRunning||window.__contextSnapshotQueueRunning);
   checkbox.setAttribute('aria-label','Select '+item.label+' for acquisition or refresh');
   const text=document.createElement('span');
   const shared=item.offline==='bundle'&&String(item.key||'').startsWith('osm-');
   text.innerHTML='<b>'+escapeHTML(item.label)+'</b><small>'+escapeHTML(item.provider||'Provider unavailable')+(shared?' · shared global OSM package; all OSM categories are imported together':'')+'</small>';
   label.append(checkbox,text);main.append(label);
   checkbox.addEventListener('change',()=>{
    if(shared){
     const choose=checkbox.checked;
     for(const candidate of inventory.datasets||[])if(candidate.offline==='bundle'&&String(candidate.key||'').startsWith('osm-'))choose?offlineManagerSelection.add(candidate.key):offlineManagerSelection.delete(candidate.key);
     const pageSelection=window.__contextPageDatasetSelection;
     if(choose)pageSelection?.add('bundle:osm-infrastructure');else pageSelection?.delete('bundle:osm-infrastructure');
    }else{
     if(checkbox.checked)offlineManagerSelection.add(item.key);else offlineManagerSelection.delete(item.key);
     const pageSelection=window.__contextPageDatasetSelection;
     for(const url of actions)if(checkbox.checked)pageSelection?.add(url);else pageSelection?.delete(url);
    }
    renderOfflineManager(inventory);
   });
  }else{
   const text=document.createElement('span');text.innerHTML='<b>'+escapeHTML(item.label)+'</b><small>'+escapeHTML(item.provider||'Provider unavailable')+'</small>';main.append(text);
  }
  const status=document.createElement('div');status.className='offline-manager-row-status';status.textContent=String(item.status||'unknown').replaceAll('_',' ');
  const size=document.createElement('div');size.className='offline-manager-row-size';size.textContent=Number(item.bytes)>0?offlineManagerSize(item.bytes):item.status==='not_cached'?'Not cached':'—';
  const small=document.createElement('small');
  const estimateText=item.estimate_bytes!==undefined&&item.estimate_bytes!==null
   ?(item.estimate_scope==='shared'?'Shared remaining packet set: '+offlineManagerSize(item.estimate_bytes):item.status==='cached'?'':'Estimated packet size: '+offlineManagerSize(item.estimate_bytes))
   :item.estimate_basis&&item.estimate_basis!=='not published by the source'?'Packet estimate: '+item.estimate_basis:item.offline==='live'||item.status==='live_only'?'Live only; no offline archive':item.offline==='viewport'?'Viewport cache only; no complete offline archive':'';
  small.textContent=[offlineManagerSelectable(item)&&item.offline!=='bundle'?estimateLabel(item):null,item.local_record_count!==undefined?fmt(item.local_record_count)+' local records':item.record_count!==undefined?fmt(item.record_count)+' records':item.cached_files!==undefined?fmt(item.cached_files)+' cached files':null,estimateText,item.modified_at?offlineManagerAge(item.age_seconds):null].filter(Boolean).join(' · ');
  size.append(small);row.append(main,status,size);(levelHosts.get(item.acquisition_level||'global')||host).append(row);
 }
 syncOfflineManagerSelectionControls();
 const selectedRefreshable=(inventory.datasets||[]).filter(item=>offlineManagerSelection.has(item.key)&&(item.actions||(item.action?[item.action]:[])).filter(Boolean).length).length;
 const refresh=$('offline-manager-refresh-selected');if(refresh)refresh.disabled=Boolean(window.__contextGlobalAcquisitionRunning)||!selectedRefreshable;
 const status=$('offline-manager-status'),totalBytes=(inventory.datasets||[]).reduce((sum,item)=>sum+(Number(item.bytes)||0),0),refreshable=(inventory.datasets||[]).filter(item=>(item.actions||(item.action?[item.action]:[])).filter(Boolean).length).length;
 if(status)status.textContent='Inventory updated '+new Date(inventory.retrieved_at||Date.now()).toLocaleString()+' · '+offlineManagerSize(totalBytes)+' measured cached payload across '+(inventory.datasets||[]).length+' datasets · '+refreshable+' datasets support source refresh. Live feeds are not full offline archives.';
}
async function refreshOfflineManagerInventory(){
 const status=$('offline-manager-status');if(status)status.textContent='Measuring local dataset caches and acquisition state…';
 try{
  const inventory=await getJSON('/api/offline-manager/status'),browserRows=await getCacheRowsSnapshot();
  const byteSize=row=>Number(row.value?.cache_bytes)||Number(row.value?.byteLength)||new TextEncoder().encode(JSON.stringify(row.value||{})).length;
  const infraRows=browserRows.filter(row=>String(row.key||'').startsWith('infra:'));
  const tileRows=browserRows.filter(row=>String(row.key||'').startsWith('tile:')||String(row.key||'').startsWith('maptile:'));
  const infraLatest=Math.max(0,...infraRows.map(row=>Number(row.savedAt)||0)),tileLatest=Math.max(0,...tileRows.map(row=>Number(row.savedAt)||0));
  inventory.datasets.push({key:'browser-infrastructure',label:'Browser persistent infrastructure cache',provider:'Context IndexedDB',status:infraRows.length?'cached':'not_cached',offline:'viewport',pages:['overview'],description:'Infrastructure features cached for map areas already viewed; not a complete global offline dataset.',estimate_bytes:null,estimate_basis:'viewport cache only',bytes:infraRows.reduce((sum,row)=>sum+byteSize(row),0),cached_files:infraRows.length,local_record_count:infraRows.reduce((sum,row)=>sum+(row.value?.geojson?.features?.length||0),0),modified_at:infraLatest?new Date(infraLatest).toISOString():null,age_seconds:infraLatest?Math.max(0,(Date.now()-infraLatest)/1000):null});
  inventory.datasets.push({key:'browser-map-tiles',label:'Browser basemap, vector, terrain and overlay tiles',provider:'Context IndexedDB',status:tileRows.length?'cached':'not_cached',offline:'viewport',pages:['overview'],description:'Basemap and overlay tiles cached for areas already viewed; not a complete global offline dataset.',estimate_bytes:null,estimate_basis:'viewport cache only',bytes:tileRows.reduce((sum,row)=>sum+byteSize(row),0),cached_files:tileRows.length,modified_at:tileLatest?new Date(tileLatest).toISOString():null,age_seconds:tileLatest?Math.max(0,(Date.now()-tileLatest)/1000):null});
  renderOfflineManager(inventory);
 }catch(error){if(status)status.textContent='Offline inventory unavailable: '+String(error?.message||error);}
}
let snapshotQueueCancelRequested=false;
async function refreshOfflineManagerSelected(taskOverride=null){
 const button=$('offline-manager-refresh-selected'),progress=$('offline-manager-progress');
 let tasks=taskOverride;
 if(!tasks){
  const host=$('offline-manager-list');
  const selected=[...host.querySelectorAll('[data-offline-dataset]:checked')].map(input=>offlineManagerInventory?.datasets?.find(item=>item.key===input.dataset.offlineDataset)).filter(Boolean);
  tasks=selected.flatMap(item=>(item.actions||(item.action?[item.action]:[])).filter(Boolean).map(url=>({key:item.key,label:item.label,url})));
  if(selected.some(item=>item.key==='airports-ourairports'))tasks=tasks.filter(task=>task.key!=='ourairports');
 }
 const unique=new Map((tasks||[]).filter(task=>task?.url).map(task=>[task.url,task]));
 tasks=[...unique.values()];
 if(!tasks.length){if(!taskOverride)notify('Select at least one refreshable dataset.');return{completed:0,failures:0,cancelled:0,cancelRequested:false};}
 snapshotQueueCancelRequested=false;window.__contextSnapshotQueueRunning=true;
 if(button)button.disabled=true;if(progress)progress.hidden=false;
 syncOfflineManagerSelectionControls();
 const started=performance.now();let failures=0,completed=0,cancelled=0;
 try{
  for(let index=0;index<tasks.length;index++){
   if(snapshotQueueCancelRequested){cancelled=tasks.length-index;break;}
   const task=tasks[index],detail=$('offline-manager-progress-detail'),stage=$('offline-manager-progress-stage');
   if(stage)stage.textContent='Refreshing '+task.label+' ('+(index+1)+'/'+tasks.length+')';
   let job;
   try{job=await acquisitionQueue().enqueue(task.url);}
   catch(error){job={state:'failed',error:error.message};}
   completed++;
   if(job.state==='cancelled'){cancelled++;}else if(job.state!=='complete'){failures++;console.warn('Offline snapshot refresh failed:',task.url,job.error);}
   const remaining=tasks.length-completed-cancelled,elapsed=(performance.now()-started)/1000,eta=completed?elapsed/completed*remaining:NaN;
   const pct=Math.round((completed+cancelled)/tasks.length*100),bar=$('offline-manager-progress-bar'),label=$('offline-manager-progress-percent'),etaLabel=$('offline-manager-progress-eta');
   if(bar)bar.value=pct;if(label)label.textContent=pct+'%';
   if(detail)detail.textContent=completed+' of '+tasks.length+' source refreshes processed · '+failures+' unavailable or failed · '+cancelled+' cancelled';
   if(etaLabel)etaLabel.textContent=remaining?'Estimated remaining: '+globalDataDurationLabel(eta):'Refresh queue complete';
  }
 }finally{
  window.__contextSnapshotQueueRunning=false;if(progress)progress.hidden=true;
  syncOfflineManagerSelectionControls();
 }
 const cancelRequested=snapshotQueueCancelRequested;
 const status=$('offline-manager-status');
 if(status)status.textContent='Selected snapshot refreshes processed: '+completed+' completed or attempted, '+failures+' failed or unavailable, '+cancelled+' cancelled.';
 await refreshOfflineManagerInventory();
 return{completed,failures,cancelled,cancelRequested};
}
window.__contextQueueSelectedSnapshots=async tasks=>refreshOfflineManagerSelected(tasks);
window.__contextSnapshotQueueCancelRequested=()=>snapshotQueueCancelRequested;
window.__contextResetSnapshotQueueCancel=()=>{snapshotQueueCancelRequested=false;};
window.__contextStopSnapshotQueue=()=>{snapshotQueueCancelRequested=true;acquisitionQueue().cancelPending();};
function initOfflineDataManager(){
 $('offline-manager-refresh')?.addEventListener('click',refreshOfflineManagerInventory);
 $('offline-manager-estimate')?.addEventListener('click',estimateOfflineSizes);
 loadSavedSizeEstimates();
 $('offline-manager-refresh-selected')?.addEventListener('click',refreshOfflineManagerSelected);
 $('offline-manager-select-all')?.addEventListener('click',()=>{
  for(const item of offlineManagerInventory?.datasets||[])if(offlineManagerSelectable(item))offlineManagerSelection.add(item.key);
  if((offlineManagerInventory?.datasets||[]).some(item=>offlineManagerSelection.has(item.key)&&item.offline==='bundle'&&String(item.key).startsWith('osm-')))window.__contextPageDatasetSelection?.add('bundle:osm-infrastructure');
  for(const item of offlineManagerInventory?.datasets||[])if(offlineManagerSelection.has(item.key))for(const url of (item.actions||(item.action?[item.action]:[])).filter(Boolean))window.__contextPageDatasetSelection?.add(url);
  renderOfflineManager(offlineManagerInventory);
 });
 $('offline-manager-select-all-not-local')?.addEventListener('click',()=>{
  for(const item of offlineManagerInventory?.datasets||[])if(offlineManagerSelectable(item)&&!['cached','complete'].includes(item.status))offlineManagerSelection.add(item.key);
  if((offlineManagerInventory?.datasets||[]).some(item=>offlineManagerSelection.has(item.key)&&item.offline==='bundle'&&String(item.key).startsWith('osm-')))window.__contextPageDatasetSelection?.add('bundle:osm-infrastructure');
  for(const item of offlineManagerInventory?.datasets||[])if(offlineManagerSelection.has(item.key))for(const url of (item.actions||(item.action?[item.action]:[])).filter(Boolean))window.__contextPageDatasetSelection?.add(url);
  renderOfflineManager(offlineManagerInventory);
 });
 $('offline-manager-clear-selection')?.addEventListener('click',()=>{
  offlineManagerSelection.clear();
  const pageSelection=window.__contextPageDatasetSelection;
  if(pageSelection){pageSelection.delete('bundle:osm-infrastructure');for(const item of offlineManagerInventory?.datasets||[])for(const url of (item.actions||(item.action?[item.action]:[])).filter(Boolean))pageSelection.delete(url);}
  renderOfflineManager(offlineManagerInventory);
 });
 $('offline-manager-stop')?.addEventListener('click',async()=>{
  const snapshotWasRunning=Boolean(window.__contextSnapshotQueueRunning);
  if(snapshotWasRunning){window.__contextStopSnapshotQueue?.();$('offline-manager-status').textContent='Stop requested for snapshot queue. The active provider request will finish or time out; queued requests are cancelled.';}
  try{const result=await postJSON('/api/global-data/master/stop',{});if(result.stop_requested)$('offline-manager-status').textContent='Global acquisition stop requested. Completed packages will be retained.';else if(!snapshotWasRunning)$('offline-manager-status').textContent=result.message||'No active acquisition to stop.';}
  catch(error){$('offline-manager-status').textContent='Stop request failed: '+error.message;}
 });
 $('offline-manager-cancel-pending')?.addEventListener('click',async()=>{
  const snapshotWasRunning=Boolean(window.__contextSnapshotQueueRunning);
  snapshotQueueCancelRequested=true;
  acquisitionQueue().cancelPending();
  const status=$('offline-manager-status');
  try{
   const result=await postJSON('/api/global-data/master/cancel-pending',{});
   const snapshotMessage=snapshotWasRunning?' The active snapshot refresh will finish; unstarted snapshot refreshes will be cancelled.':'';
   if(status)status.textContent=(result.status==='cancelling_pending'
    ?'The active global dataset will finish; all global datasets that have not started will then be cancelled.'
    :result.status==='cancelled'?'Cancelled '+fmt(result.cancelled)+' pending global datasets.'
    :'There were no pending global datasets to cancel.')+snapshotMessage;
  }catch(error){if(status)status.textContent='Could not cancel pending global datasets: '+error.message;}
 });
 refreshOfflineManagerInventory();
}
async function initGlobalDataPreflight(){
 const button=$('global-data-preflight-run');if(!button)return;
 try{const initial=await getJSON('/api/global-data/status');const initialReport=initial.preflight||{status:'not_run',tag_count_high_overlap_scenario:null,tag_count_no_overlap_scenario:null,download_size_bytes:null,temporary_processing_bytes:null,final_database_bytes:null};initialReport.local_global_database_bytes=initial.cache?.database_bytes??0;initialReport.local_global_record_count=initial.cache?.record_count??0;initialReport.local_global_spatial_index=initial.cache?.spatial_index||'—';renderGlobalDataPreflight(initialReport);}catch(error){console.warn('Global-data preflight status unavailable:',error);}
 button.addEventListener('click',async()=>{
  button.disabled=true;button.textContent='SAMPLING 6 CONTINENTS…';
  const status=$('global-data-preflight-status');if(status)status.textContent='Querying Taginfo metadata and six small representative geometry samples, one per continent. No global download will start.';
  try{const result=await postJSON('/api/global-data/preflight',{include_sample:true});renderGlobalDataPreflight(result);}
  catch(error){const result=error?.details;if(result)renderGlobalDataPreflight(result);else if(status)status.textContent='Preflight failed: '+String(error?.message||error)+'. No global download was started.';}
  finally{button.disabled=false;button.textContent='RUN ACQUISITION PREFLIGHT';scheduleInfrastructureSync();}
 });
}
let empireMap=null,empireSelectedOsmId=null,empireSelectedName=null,empireSelectedFeature=null,empireSelectionSequence=0,empireDetailsTimer=null,empireRegisterIds=null,empireRegisterLoadStatus='not loaded';
async function loadEmpireRegister(){
 if(Array.isArray(empireRegisterIds)&&empireRegisterIds.length)return{status:'loaded',count:empireRegisterIds.length};
 try{
  const response=await fetch('/assets/empire-register.json',{cache:'no-store'});
  if(!response.ok)throw new Error('Empire register HTTP '+response.status);
  const payload=await response.json(),ids=[...new Set((payload.records||[]).map(record=>Number(record.osm_id)).filter(id=>Number.isSafeInteger(id)&&id>0))];
  if(!ids.length)throw new Error('Empire register contains no usable boundary identifiers.');
  empireRegisterIds=ids;empireRegisterLoadStatus='loaded';
  window.__contextEmpireRegister={status:'loaded',count:ids.length,generated_at:payload.generated_at||null};
  return{status:'loaded',count:ids.length,generated_at:payload.generated_at||null};
 }catch(error){empireRegisterIds=[];empireRegisterLoadStatus='unavailable';window.__contextEmpireRegister={status:'fallback',count:0,error:String(error?.message||error)};console.warn('Historical Empire register unavailable; using the bounded OHM tile classification fallback:',error);return{status:'fallback',error:String(error?.message||error)};}
}
function empireYearLabel(year){const value=Number(year);return value<0?Math.abs(value)+' BCE':value===0?'Year 0':value+' CE';}
const EMPIRE_BOUNDARY_TYPES=['empire','caliphate','principate','sultanate','khanate','colony','protectorate','dominion','possession','overseas_territory','viceroyalty','eyalet','governorate','captaincy_general','kingdom'];
function empireDateFilter(year){
 const activeStart=['all',['has','start_decdate'],['!=',['get','start_decdate'],null],['<=',['to-number',['get','start_decdate'],999999],Number(year)]];
 const activeEnd=['any',['!', ['has','end_decdate']],['==',['get','end_decdate'],null],['>=',['to-number',['get','end_decdate'],-999999],Number(year)]];
 // OHM's vector-tile encoder stores relation osm_id values as negative numbers;
 // the generated relation register uses the canonical positive OSM IDs.
 const registerFilter=Array.isArray(empireRegisterIds)&&empireRegisterIds.length?['in',['abs',['to-number',['get','osm_id'],0]],['literal',empireRegisterIds]]:null;
 const tileClassification=['any',['in',['get','border_type'],['literal',EMPIRE_BOUNDARY_TYPES]],['all',['==',['to-number',['get','admin_level'],0],1],['any',['!=',['index-of','empire',['downcase',['to-string',['coalesce',['get','name'],['get','name_en'],'']]]],-1],['!=',['index-of','caliphate',['downcase',['to-string',['coalesce',['get','name'],['get','name_en'],'']]]],-1]]]];
 const empireOrSubordinate=registerFilter?['any',registerFilter,tileClassification]:tileClassification;
 return ['all',['in',['geometry-type'],['literal',['Polygon','MultiPolygon']]],empireOrSubordinate,activeStart,activeEnd];
}
const EMPIRE_PALETTE=['#e6584f','#4f8fe6','#57c26b','#b070d8','#e6c34f','#3fc3c3','#e67fb0','#8fae3f','#7f86e6','#c98455','#59b3e0','#b8b8a0'];
let empireFilterSequence=0;
let empireCliopatriaRequestSequence=0;
function updateEmpireMapYear(year){
 if(!empireMap||!empireMap.getLayer('empire-boundary-fill'))return;
 const filter=empireDateFilter(year),sequence=++empireFilterSequence;
 empireMap.setFilter('empire-boundary-fill',filter);
 empireMap.setFilter('empire-boundary-outline',filter);
 const chosen=empireSelectedFeature?.properties;
 if(empireSelectedOsmId!==null&&chosen&&((chosen.start_decdate!=null&&Number(chosen.start_decdate)>Number(year))||(chosen.end_decdate!=null&&Number(chosen.end_decdate)<Number(year)))){
  empireSelectedFeature=null;empireSelectedOsmId=null;empireSelectedName=null;empireSelectionSequence++;clearTimeout(empireDetailsTimer);
  empireMap.setFilter('empire-boundary-selected',['==',['get','osm_id'],0]);
  ['empire-selected-name','empire-territory','empire-seat','empire-ruler','empire-government','empire-aliases','empire-vassals'].forEach(id=>empireSetText(id,'—'));
  empireSetText('empire-selected-details','Select a historical boundary to inspect its source and date.');
  const old=$('empire-emblem');if(old){old.hidden=true;old.removeAttribute('src');}
 }
 if(empireSelectedOsmId!==null)empireMap.setFilter('empire-boundary-selected',['all',filter,['==',['abs',['to-number',['get','osm_id'],0]],Number(empireSelectedOsmId)]]);
 const fallbackSource=empireMap.getSource('empire-cliopatria-boundaries');
 if(fallbackSource)fallbackSource.setData({type:'FeatureCollection',features:[]});
 if(empireSelectedFeature?.properties?.data_source==='Aligned Cliopatria v1.2'){
  empireSelectedFeature=null;empireSelectedOsmId=null;empireSelectedName=null;empireMap.setFilter('empire-cliopatria-selected',['==',['get','OBJECTID'],-1]);
  ['empire-selected-name','empire-territory','empire-seat','empire-ruler','empire-government','empire-aliases','empire-vassals'].forEach(id=>empireSetText(id,'—'));
  const details=$('empire-selected-details');if(details)details.textContent='Select a historical boundary to inspect its source and date.';
 }
 const status=$('empire-map-status'),label=empireYearLabel(Number(year));
 if(status)status.textContent='Applying historical boundary filter for '+label+'…';
 clearEmpireCapitalMarkers();empireCliopatriaRequestSequence++;window.__contextCliopatriaFallback=null;clearTimeout(empireFallbackTimer);
 empireFallbackTimer=setTimeout(()=>loadEmpireCliopatriaFallback(Number(year),sequence),180);
 empireMap.once('idle',()=>{
  if(sequence!==empireFilterSequence||!empireMap)return;
  try{
   const visible=empireMap.queryRenderedFeatures({layers:['empire-boundary-fill']});
   const ids=new Set(visible.map(feature=>feature.properties?.osm_id??feature.id??JSON.stringify(feature.geometry)));
   if(ids.size){
    if(status)status.textContent=ids.size+' dated OpenHistoricalMap boundary polygons visible · '+label;
    void applyEmpireVectorPolityStyles(Number(year),sequence);
    return;
   }
  }catch(error){if(status)status.textContent='Historical filter applied for '+label+'; visible feature count unavailable.';console.debug('Empire visible-feature diagnostic unavailable',error);}
 });
}
let empireCapitalMarkers={ohm:[],cliopatria:[]},empireFallbackTimer=null,empireVectorStyleSequence=0;
const empireFlagColours=new Map();
function clearEmpireCapitalMarkers(source=null){const keys=source?[source]:Object.keys(empireCapitalMarkers);for(const key of keys){(empireCapitalMarkers[key]||[]).forEach(marker=>marker.remove());empireCapitalMarkers[key]=[];}}
function flagColourFromImage(url){
 if(!empireFlagColours.has(url))empireFlagColours.set(url,new Promise(resolve=>{
  const image=new Image();image.crossOrigin='anonymous';image.referrerPolicy='no-referrer';
  image.onload=()=>{try{const canvas=document.createElement('canvas');canvas.width=64;canvas.height=40;const context=canvas.getContext('2d',{willReadFrequently:true});context.drawImage(image,0,0,64,40);resolve(dominantColour(context.getImageData(0,0,64,40).data));}catch(error){console.warn('Flag colour could not be measured:',url,error);resolve(null);}};
  image.onerror=()=>{empireFlagColours.delete(url);resolve(null);};
  image.src=url;
 }));
 return empireFlagColours.get(url);
}
function addEmpireCapitalMarker(map,polity,name,source='cliopatria'){
 const button=document.createElement('button');button.type='button';button.className='empire-capital-marker';
 const emblem=polity.emblem;
 button.title=polity.capital.name;
 button.setAttribute('aria-label',polity.capital.name);
 if(emblem?.emblem_url){const image=document.createElement('img');image.src=emblem.emblem_url;image.alt='';image.referrerPolicy='no-referrer';image.onerror=()=>{image.remove();button.textContent='★';};button.append(image);}else button.textContent='★';
 const body=document.createElement('div');body.className='empire-capital-popup';
 body.textContent=polity.capital.name;
 button.addEventListener('click',event=>event.stopPropagation());
 empireCapitalMarkers[source].push(new maplibregl.Marker({element:button}).setLngLat([polity.capital.lon,polity.capital.lat]).setPopup(new maplibregl.Popup({offset:18}).setDOMContent(body)).addTo(map));
}
async function applyEmpirePolityStyles(map,source,collection,year,request){
 await new Promise(resolve=>setTimeout(resolve,250));
 if(request!==empireCliopatriaRequestSequence||map!==empireMap||Number($('empire-year')?.value||year)!==Number(year))return;
 const features=collection.features||[];
 const qids=[...new Set([...features].sort((a,b)=>Number(b.properties?.AreaSqKM||0)-Number(a.properties?.AreaSqKM||0)).map(feature=>String(feature.properties?.Wikidata||'')).filter(qid=>/^Q[1-9][0-9]*$/.test(qid)))].slice(0,40);
 if(!qids.length)return;
 const taskId='cliopatria-polity-styles-'+request;setMapDataTask('empire',taskId,true);
 try{
  const data=await getJSON('/api/empire/polity-styles?year='+encodeURIComponent(year)+'&qids='+qids.join(','));
  if(data.status==='partial'||data.status==='stale')setMapDataTask('empire',taskId,false,true);
  const colours=new Map();
  await Promise.all(Object.entries(data.polities||{}).map(async([qid,polity])=>{if(polity.flag?.emblem_url){const colour=await flagColourFromImage(polity.flag.emblem_url);if(colour)colours.set(qid,colour);}}));
  if(request!==empireCliopatriaRequestSequence||map!==empireMap)return;
  for(const feature of features){const colour=colours.get(feature.properties?.Wikidata);feature.properties.display_color=colour||normaliseColour(feature.properties?.Color);feature.properties.colour_basis=colour?'dated flag':'dataset colour (no dated flag verified)';}
  source.setData(collection);
  clearEmpireCapitalMarkers('cliopatria');
  for(const [qid,polity] of Object.entries(data.polities||{}))if(polity.capital)addEmpireCapitalMarker(map,polity,polity.name||features.find(feature=>feature.properties?.Wikidata===qid)?.properties?.Name||qid,'cliopatria');
  const note=$('empire-style-status');if(note)note.textContent=colours.size+' of '+qids.length+' linked polities coloured from a dated flag; others use the dataset colour. '+empireCapitalMarkers.cliopatria.length+' dated capitals shown.'+(data.status==='partial'||data.status==='stale'?' · Some provider data came from retained cache or remains unavailable.':'');
 }catch(error){setMapDataTask('empire',taskId,false,true);if(request!==empireCliopatriaRequestSequence)return;const note=$('empire-style-status');if(note)note.textContent='Flag and capital lookup unavailable; dataset colours shown.';console.warn('Historical polity styles unavailable:',error);}
 finally{setMapDataTask('empire',taskId,false);}
}
async function applyEmpireVectorPolityStyles(year,filterSequence){
 await new Promise(resolve=>setTimeout(resolve,250));
 if(filterSequence!==empireFilterSequence||Number($('empire-year')?.value||year)!==Number(year))return;
 const map=empireMap;if(!map||!map.getLayer('empire-boundary-fill'))return;
 const request=++empireVectorStyleSequence,taskId='ohm-polity-styles-'+request;setMapDataTask('empire',taskId,true);
 try{
  const visible=map.queryRenderedFeatures({layers:['empire-boundary-fill']});
  const byQid=new Map();
  for(const feature of visible){
   const properties=feature.properties||{},qid=String(properties.wikidata||properties.Wikidata||properties['wikidata:QID']||'').match(/Q[1-9][0-9]*/)?.[0];
   const id=feature.id??(properties.osm_id!==undefined?Number(properties.osm_id):null);
   if(!qid||id===null||!Number.isFinite(Number(id)))continue;
   if(!byQid.has(qid))byQid.set(qid,[]);
   byQid.get(qid).push({id:Number(id),properties});
  }
  const qids=[...byQid.keys()].slice(0,40);
  if(!qids.length)return;
  const data=await getJSON('/api/empire/polity-styles?year='+encodeURIComponent(year)+'&qids='+qids.join(','));
  if(data.status==='partial'||data.status==='stale')setMapDataTask('empire',taskId,false,true);
  const colours=new Map();
  await Promise.all(Object.entries(data.polities||{}).map(async([qid,polity])=>{
   if(polity.flag?.emblem_url){const colour=await flagColourFromImage(polity.flag.emblem_url);if(colour)colours.set(qid,colour);}
  }));
  if(request!==empireVectorStyleSequence||filterSequence!==empireFilterSequence||map!==empireMap||Number($('empire-year')?.value||year)!==Number(year))return;
  try{map.removeFeatureState({source:'empire-boundaries',sourceLayer:'boundaries'});}catch(error){console.debug('Could not clear historical feature-state colours:',error);}
  let coloured=0;
  for(const [qid,features] of byQid){
   const colour=colours.get(qid);if(!colour)continue;
   for(const feature of features){map.setFeatureState({source:'empire-boundaries',sourceLayer:'boundaries',id:feature.id},{display_color:colour});coloured++;}
  }
  clearEmpireCapitalMarkers('ohm');
  for(const [qid,polity] of Object.entries(data.polities||{}))if(polity.capital)addEmpireCapitalMarker(map,polity,polity.name||qid,'ohm');
  const note=$('empire-style-status');
  if(note)note.textContent=coloured+' visible OpenHistoricalMap boundary features coloured from date-qualified flags; unsupported or unlinked features retain the source palette. '+empireCapitalMarkers.ohm.length+' dated capital identities shown; coordinate dating is stated on each marker.'+(data.status==='partial'||data.status==='stale'?' · Some provider information is unavailable; retained cache may be in use.':'');
 }catch(error){
  setMapDataTask('empire',taskId,false,true);
  if(request!==empireVectorStyleSequence)return;
  console.warn('OpenHistoricalMap polity styling unavailable:',error);
  const note=$('empire-style-status');if(note)note.textContent='Date-qualified flag styling unavailable for this view; the source palette remains in use.';
 }
 finally{setMapDataTask('empire',taskId,false);}
}
// 1.3: keep the polity-details chevron below the zoom controls at any window size.
function trackEmpireDetailsOffset(map){
 const workspace=document.querySelector('.empire-workspace'),container=map.getContainer();if(!workspace)return;
 const place=()=>{const group=container.querySelector('.maplibregl-ctrl-top-right .maplibregl-ctrl-group');if(!group)return;
  const bottom=group.getBoundingClientRect().bottom,top=workspace.getBoundingClientRect().top;
  if(bottom>top)workspace.style.setProperty('--empire-details-top',Math.ceil(bottom-top+8)+'px');};
 if(window.ResizeObserver){const observer=new ResizeObserver(place);observer.observe(workspace);observer.observe(container);}
 window.addEventListener('resize',place);requestAnimationFrame(place);
}
async function loadEmpireTimelineBar(){
 const host=$('empire-dominance-bar'),slider=$('empire-year');if(!host||!slider||host.dataset.loaded==='1'||host.dataset.loading==='1')return;
 if(Number(host.dataset.retryAfter||0)>Date.now())return;
 host.dataset.loading='1';setMapDataTask('empire','cliopatria-timeline',true);
 try{
  const data=await getJSON('/api/empire/cliopatria-timeline');
  if(data.status==='unavailable'){
   setMapDataTask('empire','cliopatria-timeline',false,true);host.dataset.retryAfter=String(Date.now()+(data.retry_after_seconds||60)*1000);
   host.title=data.message;host.setAttribute('aria-label',host.title);return;
  }
  if(data.status==='partial'||data.status==='stale')setMapDataTask('empire','cliopatria-timeline',false,true);
  host.replaceChildren(...timelineBlocks(data.segments||[],Number(slider.min),Number(slider.max)).map(block=>{
   const cell=document.createElement('span'),segment=block.segment,range=empireYearLabel(block.start)+' – '+empireYearLabel(block.end);
   cell.style.flexGrow=String(block.width);
   if(segment){cell.style.backgroundColor=normaliseColour(segment.colour);if(segment.approximate)cell.className='is-approximate';cell.title=segment.name+' · '+range+(segment.approximate?' · approximate':'')+' · largest area in the dataset';}
   else{cell.className='is-gap';cell.title='No dataset evidence · '+range;}
   return cell;
  }));
  host.dataset.loaded='1';delete host.dataset.retryAfter;host.title=data.status==='stale'?'Dominant-polity timeline from cached source data':'Dominant-polity timeline';
 }catch(error){setMapDataTask('empire','cliopatria-timeline',false,true);host.dataset.retryAfter=String(Date.now()+60000);host.title='Dominant-polity timeline unavailable; retry is delayed to avoid repeated provider requests';host.setAttribute('aria-label',host.title);console.warn('Dominant-polity timeline unavailable:',error);}
 finally{delete host.dataset.loading;setMapDataTask('empire','cliopatria-timeline',false);}
}
async function loadEmpireCliopatriaFallback(year,sequence){
 await new Promise(resolve=>setTimeout(resolve,250));
 if(sequence!==empireFilterSequence||Number($('empire-year')?.value||year)!==Number(year))return;
 const map=empireMap,source=map?.getSource('empire-cliopatria-boundaries');
 if(!map||!source)return;
 const bounds=map.getBounds(),bbox=[bounds.getWest(),bounds.getSouth(),bounds.getEast(),bounds.getNorth()];
 const params=new URLSearchParams({year:String(year),bbox:bbox.join(',')});
 const status=$('empire-map-status');
 if(status)status.textContent='Loading historical polities for '+empireYearLabel(year)+'…';
 const request=++empireCliopatriaRequestSequence,taskId='cliopatria-boundaries-'+request;
 setMapDataTask('empire',taskId,true);
 window.__contextCliopatriaFallback=null;
 try{
  const result=await getJSON('/api/empire/cliopatria?'+params.toString());
  if(result.status==='partial'||result.status==='stale')setMapDataTask('empire',taskId,false,true);
  if(request!==empireCliopatriaRequestSequence||sequence!==empireFilterSequence||map!==empireMap||Number($('empire-year')?.value||year)!==year)return;
  const collection=result.geojson||{type:'FeatureCollection',features:[]};
  for(const feature of collection.features||[])feature.properties.display_color=normaliseColour(feature.properties?.Color);
  source.setData(collection);
  applyEmpirePolityStyles(map,source,collection,year,request);
  const snapshot=Number(result.snapshot_year),offset=Math.abs(Number(result.snapshot_offset_years)||0);
  const fallbackState={status:result.status,count:collection.features.length,rendered_feature_count:0,source_feature_count:collection.features.length,snapshot_year:snapshot,requested_year:year,offset_years:offset,source:result.source,license:result.license};
  // Publish the provider result immediately. Waiting for the whole map's idle
  // event can stall this layer when an unrelated OHM/vector-tile source is slow.
  window.__contextCliopatriaFallback=fallbackState;
  const updateFallbackDisplay=()=>{
   if(request!==empireCliopatriaRequestSequence||sequence!==empireFilterSequence||window.__contextCliopatriaFallback!==fallbackState)return;
   let visible=[];
   try{visible=map.queryRenderedFeatures({layers:['empire-cliopatria-fill']});}catch(_){}
   const ids=new Set(visible.map(feature=>feature.properties?.OBJECTID??feature.id??JSON.stringify(feature.geometry)));
   fallbackState.count=ids.size;fallbackState.rendered_feature_count=ids.size;
   if(status)status.textContent=ids.size
    ?'Showing '+ids.size+' supplemental polity boundaries from '+empireYearLabel(snapshot)+' (nearest published snapshot; '+offset+' year difference) · '+(result.status==='stale'?'cached copy':'Cliopatria v1.2')+'. Indicative boundaries; select a polygon for source details.'
    :collection.features.length
     ?'Loaded '+collection.features.length+' supplemental polity records for '+empireYearLabel(snapshot)+'; map rendering is still settling.'
     :'No supplemental polity polygons in the current view for '+empireYearLabel(year)+'. '+(result.status==='stale'?'Cached data was used.':'The nearest Cliopatria snapshot was '+empireYearLabel(snapshot)+'.');
  };
  requestAnimationFrame(()=>requestAnimationFrame(updateFallbackDisplay));
  setTimeout(updateFallbackDisplay,350);
  setTimeout(updateFallbackDisplay,1200);
  map.once('idle',updateFallbackDisplay);
 }catch(error){
  setMapDataTask('empire',taskId,false,true);
  if(request!==empireCliopatriaRequestSequence||sequence!==empireFilterSequence)return;
  window.__contextCliopatriaFallback={status:'unavailable',count:0,requested_year:year,error:String(error?.message||error)};
  if(status)status.textContent=empireYearLabel(year)+': Supplemental Cliopatria data is unavailable: '+String(error?.message||error);
 }
 finally{setMapDataTask('empire',taskId,false);}
}
async function loadCliopatriaSelection(feature,requestedYear){
 const properties=feature?.properties||{},sourceName=String(properties.Name||properties.name||'Historical polity');
 const snapshot=Number(properties.snapshot_year??properties.Year),requested=Number(requestedYear);
 const offset=Number(properties.snapshot_offset_years??(snapshot-requested));
 const qid=String(properties.Wikidata||properties.wikidata||'').match(/^Q[1-9][0-9]*$/)?.[0]||null;
 const requestSequence=++empireSelectionSequence;
 empireSelectedFeature=feature;empireSelectedOsmId=null;empireSelectedName=sourceName;
 if(empireMap?.getLayer('empire-cliopatria-selected'))empireMap.setFilter('empire-cliopatria-selected',['==',['get','OBJECTID'],Number(properties.OBJECTID)]);
 if(empireMap?.getLayer('empire-boundary-selected')){empireMap.setFilter('empire-boundary-selected',['==',['get','osm_id'],-1]);}
 empireSetText('empire-selected-name',sourceName);
 empireSetText('empire-territory',sourceName+' · '+empireYearLabel(snapshot)+' snapshot · selected '+empireYearLabel(requested));
 ['empire-seat','empire-ruler','empire-government','empire-aliases','empire-vassals'].forEach(id=>empireSetText(id,'Not supplied for this period'));
 const details=$('empire-selected-details');
 if(details)details.textContent=sourceName+' is shown from the nearest published Cliopatria v1.2 snapshot, '+empireYearLabel(snapshot)+', which is '+Math.abs(offset)+' years from the selected date '+empireYearLabel(requested)+'. This is an indicative reconstruction (approximately 7 km at best), not an exact year-by-year border or a legal territorial claim.';
 const source=$('empire-sources');
 if(source)source.textContent='Source: '+(properties.data_source||'Aligned Cliopatria v1.2')+' · Licence: CC BY 4.0 · Attribution: GIS Center, UC Merced Library; Bennett et al. (2025).';
 const links=['https://github.com/ucmerced-giscenter/cliopatria/releases/tag/v1.2-dev','https://creativecommons.org/licenses/by/4.0/'];
 const emblem=$('empire-emblem');if(emblem){emblem.hidden=true;emblem.removeAttribute('src');emblem.alt='Verified historical heraldry or emblem';}
 if(!qid){
  if(details)details.textContent+=' No Wikidata identifier was supplied for this polity, so additional English historical metadata and heraldry cannot be verified.';
  empireAddLinks(links);
  if($('empire-map-status'))$('empire-map-status').textContent='Selected supplemental polity: '+sourceName+' · '+empireYearLabel(snapshot)+' snapshot for '+empireYearLabel(requested)+'.';
  return;
 }
 if(details)details.textContent+=' Retrieving English-language historical metadata and date-qualified heraldry from Wikidata…';
 if($('empire-map-status'))$('empire-map-status').textContent='Loading English Wikidata details for '+sourceName+'…';
 const taskId='cliopatria-selection-'+requestSequence;setMapDataTask('empire',taskId,true);
 try{
  const data=await getJSON('/api/empire/wikidata-details?qid='+encodeURIComponent(qid)+'&year='+encodeURIComponent(requested));
  if(data.status==='partial'||data.status==='stale')setMapDataTask('empire',taskId,false,true);
  if(requestSequence!==empireSelectionSequence)return;
  const displayName=data.name_language==='en'&&data.name?data.name:sourceName;
  empireSelectedName=displayName;
  empireSetText('empire-selected-name',displayName);
  empireSetText('empire-seat',data.administrative_seat||'Not supplied for this period');
  empireSetText('empire-ruler',data.head_of_state||'Not supplied for this period');
  empireSetText('empire-government',data.government||'Not supplied for this period');
  empireSetText('empire-aliases',data.aliases||[]);
  empireSetText('empire-vassals',data.subordinate_territories||[]);
  if(details){
   const providerWarnings=[...(Array.isArray(data.provider_warnings)?data.provider_warnings:[]),data.provider_warning].filter(Boolean);
   if(data.boundary_snapshot_available===false)providerWarnings.unshift('No boundary snapshot for this polity in the selected year.');
   const paragraphs=[data.name_language==='en'?null:'English Wikidata label unavailable; original source name retained.',data.summary,data.summary_note,data.historical_claims_note,'Boundary snapshot: '+empireYearLabel(snapshot)+'; selected period: '+empireYearLabel(requested)+'.',...providerWarnings];
   details.textContent=paragraphs.filter(Boolean).join(' ');
  }
  if(source)source.textContent='Source: Aligned Cliopatria v1.2 (CC BY 4.0) · Wikidata (CC0)'+(data.offline?' · locally stored Empire package':'')+(data.summary_source_license?' · English Wikipedia '+data.summary_source_license:'')+(data.emblem_license?' · Heraldry licence: '+data.emblem_license:'')+(data.emblem_attribution?' · Heraldry attribution: '+data.emblem_attribution:'');
  if(data.wikidata_url)links.push(data.wikidata_url);
  if(data.wikipedia_url)links.push(data.wikipedia_url);
  if(data.emblem_commons_url)links.push(data.emblem_commons_url);
  if(data.emblem_license_url)links.push(data.emblem_license_url);
  empireAddLinks(links);
  if(emblem&&data.emblem_url&&data.emblem_license_eligible){
   emblem.hidden=false;emblem.src=data.emblem_url;
   emblem.alt='Verified '+(data.emblem_type||'historical emblem')+' for '+displayName;
   emblem.title=(data.emblem_license||'Licence verified')+(data.emblem_attribution?' · '+data.emblem_attribution:'');
  }else if(emblem){emblem.hidden=true;emblem.removeAttribute('src');}
  if($('empire-map-status'))$('empire-map-status').textContent='Selected supplemental polity: '+displayName+' · '+empireYearLabel(snapshot)+' snapshot for '+empireYearLabel(requested)+'. '+(data.emblem_license_eligible?'Heraldry licence verified.':'No reusable heraldry image verified.');
 }catch(error){
  setMapDataTask('empire',taskId,false,true);
  if(requestSequence!==empireSelectionSequence)return;
  if(details)details.textContent=sourceName+' is shown from the nearest published Cliopatria v1.2 snapshot, '+empireYearLabel(snapshot)+'. English Wikidata metadata could not be retrieved: '+String(error?.message||error)+'. The original source name is retained; no historical details or heraldry have been inferred.';
  empireAddLinks(links.concat('https://www.wikidata.org/wiki/'+qid));
  if($('empire-map-status'))$('empire-map-status').textContent='Selected supplemental polity: '+sourceName+' · Wikidata details unavailable.';
 }
 finally{setMapDataTask('empire',taskId,false);}
}
function empireSetText(id,value){const el=$(id);if(el)el.textContent=value===null||value===undefined||value===''?'—':Array.isArray(value)?(value.length?value.join(', '):'—'):String(value);}
function empireAddLinks(links){
 const host=$('empire-links');if(!host)return;host.innerHTML='';
 for(const url of links||[]){try{const parsed=new URL(url);if(!['https:'].includes(parsed.protocol))continue;const link=document.createElement('a');link.href=parsed.href;link.target='_blank';link.rel='noopener noreferrer';link.textContent=parsed.hostname==='www.openhistoricalmap.org'?'OpenHistoricalMap record':parsed.hostname==='www.wikidata.org'?'Wikidata record':parsed.hostname==='en.wikipedia.org'?'Wikipedia article':parsed.hostname;host.append(link);}catch{}}
}
async function loadEmpireSelection(feature,year){
 const properties=feature.properties||{},osmId=Math.abs(Number(properties.osm_id)),selectedYear=Number(year);if(!Number.isSafeInteger(osmId)||osmId<=0||!Number.isInteger(selectedYear))return;
 clearTimeout(empireDetailsTimer);empireSelectedFeature=feature;empireSelectedOsmId=osmId;empireSelectedName=String(properties.name_en||properties.name||'Historical polity');
 const requestSequence=++empireSelectionSequence;
 const name=$('empire-selected-name');if(name)name.textContent=empireSelectedName;
 empireSetText('empire-territory',empireSelectedName+' · '+(properties.start_date||'start date not recorded')+' – '+(properties.end_date||'end date not recorded')+(properties.border_type?' · '+properties.border_type:'')+(properties.disputed?' · disputed':''));
 empireSetText('empire-seat','Loading…');empireSetText('empire-ruler','Loading…');empireSetText('empire-government','Loading…');empireSetText('empire-aliases','Loading…');empireSetText('empire-vassals','Loading…');
 const detailsBox=$('empire-selected-details');if(detailsBox)detailsBox.textContent='Retrieving '+empireYearLabel(selectedYear)+' details for the selected OpenHistoricalMap relation…';
 if(empireMap&&empireMap.getLayer('empire-boundary-selected')){empireMap.setFilter('empire-boundary-selected',['all',empireDateFilter(selectedYear),['==',['abs',['to-number',['get','osm_id'],0]],osmId]]);empireMap.setPaintProperty('empire-boundary-selected','fill-color','#d9b85e');}
 const status=$('empire-map-status');if(status)status.textContent='Loading '+empireYearLabel(selectedYear)+' historical metadata…';
 const taskId='ohm-empire-details-'+requestSequence;setMapDataTask('empire',taskId,true);
 try{
  const query='/api/empire/details?osm_id='+encodeURIComponent(osmId)+'&year='+encodeURIComponent(selectedYear)+'&name='+encodeURIComponent(empireSelectedName);
  const data=await getJSON(query);
  if(data.status==='partial'||data.status==='stale')setMapDataTask('empire',taskId,false,true);
  if(requestSequence!==empireSelectionSequence||empireSelectedOsmId!==osmId||Number($('empire-year')?.value||selectedYear)!==selectedYear)return;
  const displayName=data.name_language==='en'&&data.name?String(data.name):'English name unavailable';
  empireSetText('empire-selected-name',displayName);
  empireSetText('empire-territory',displayName+' · '+(properties.start_date||'start date not recorded')+' – '+(properties.end_date||'end date not recorded')+(properties.border_type?' · '+properties.border_type:'')+(properties.disputed?' · disputed':''));
  empireSetText('empire-seat',data.administrative_seat);
  empireSetText('empire-ruler',data.head_of_state);
  empireSetText('empire-government',data.government);
  empireSetText('empire-aliases',data.aliases);
  empireSetText('empire-vassals',data.subordinate_territories);
  if(detailsBox){const parts=[data.summary,data.summary_note,data.historical_claims_note,data.subordinate_territories_note].filter(Boolean);const sourceNameNote=data.name_language==='en'?'':' English name unavailable; source-language name recorded by OpenHistoricalMap: '+String(data.source_name||data.name||'not supplied')+'.';detailsBox.textContent=parts.join(' ')+sourceNameNote+(data.wikidata_id?' Linked Wikidata entity: '+data.wikidata_id+'.':' No linked Wikidata entity was supplied by this boundary record.');}
  const source=$('empire-sources');if(source)source.textContent='Source: '+(data.source||'OpenHistoricalMap')+' · Boundary licence: '+(data.source_license||'not specified')+' · Heraldry: '+(data.emblem_license||data.emblem_status||'not verified')+(data.emblem_attribution?' · Heraldry credit: '+data.emblem_attribution:'')+' · Summary: '+(data.summary_source_license||'Wikidata description')+(data.summary_attribution?' · '+data.summary_attribution:'')+' · Status: '+(data.status||'partial');
  empireAddLinks(data.references||[]);
  const emblem=$('empire-emblem'),imageUrl=data.emblem_url||data.logo_url;
  if(emblem){emblem.hidden=true;emblem.removeAttribute('src');if(imageUrl&&data.emblem_license_eligible){emblem.onload=()=>{emblem.hidden=false;};emblem.onerror=()=>{emblem.hidden=true;};emblem.src=imageUrl;}}
  if(data.license_eligible===false&&empireMap&&empireMap.getLayer('empire-boundary-selected')){empireMap.setFilter('empire-boundary-selected',['==',['abs',['to-number',['get','osm_id'],0]],0]);}
  if(status)status.textContent=data.status==='excluded'?'Selected boundary excluded by feature licence.':('Selected: '+displayName+' · '+empireYearLabel(selectedYear)+' · '+(data.status==='ok'?'Wikidata linked':'OHM tags only'));
 }catch(error){
  setMapDataTask('empire',taskId,false,true);
  if(requestSequence!==empireSelectionSequence)return;
  if(detailsBox)detailsBox.textContent='Historical metadata could not be retrieved for '+empireYearLabel(selectedYear)+': '+String(error?.message||error)+'. The boundary remains visible, but no ruler, capital, government or heraldry has been inferred.';
  const source=$('empire-sources');if(source)source.textContent='Source lookup unavailable; try selecting the territory again later.';
  if($('empire-map-status'))$('empire-map-status').textContent='Boundary selected; metadata unavailable for '+empireYearLabel(selectedYear)+'.';
 }
 finally{setMapDataTask('empire',taskId,false);}
}
function scheduleEmpireSelectionRefresh(year){
 if(!empireSelectedFeature)return;
 clearTimeout(empireDetailsTimer);
 const sequence=++empireSelectionSequence;
 const selectedFeature=empireSelectedFeature;
 empireDetailsTimer=setTimeout(()=>{if(sequence===empireSelectionSequence)loadEmpireSelection(selectedFeature,Number(year));},500);
}
function initEmpireMap(){
 const host=$('empire-map');if(!host||empireMap||!maplibregl?.Map)return;
 try{
  empireMap=new maplibregl.Map({container:host,style:MAP_STYLES.liberty,center:[0,22],zoom:1.55,attributionControl:false,transformRequest:mapResourceTransform});
  installMapDataIndicator(empireMap,'empire-map-data-indicator','Historical World Map data');
  window.__contextEmpireMap=empireMap;
  empireMap.addControl(new maplibregl.NavigationControl({showCompass:true}),'top-right');
  trackEmpireDetailsOffset(empireMap);
  empireMap.addControl(new maplibregl.AttributionControl({compact:true,customAttribution:'OpenFreeMap © OpenMapTiles · Data from OpenStreetMap · OpenHistoricalMap contributors (CC0 unless otherwise noted) · Mapzen Terrain Tiles · SRTM / 3DEP / GMTED / ETOPO1'}),'bottom-right');
  empireMap.on('load',async()=>{
   const register=await loadEmpireRegister();
   empireMap.addSource('empire-terrain-dem',{type:'raster-dem',tiles:['ctxcache://tile/https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png'],tileSize:256,maxzoom:15,encoding:'terrarium',attribution:'Mapzen Terrain Tiles · SRTM / 3DEP / GMTED / ETOPO1'});
   empireMap.addLayer({id:'empire-terrain-layer',type:'hillshade',source:'empire-terrain-dem',paint:{'hillshade-exaggeration':0.55,'hillshade-shadow-color':'#171b16','hillshade-highlight-color':'#c9bd9c','hillshade-accent-color':'#8c967b'}});
   empireMap.addSource('empire-boundaries',{type:'vector',tiles:['https://vtiles.openhistoricalmap.org/maps/ohm_admin/{z}/{x}/{y}'],minzoom:0,maxzoom:20,promoteId:{boundaries:'osm_id'},attribution:'OpenHistoricalMap boundary polygons (CC0 unless otherwise noted)'});
   const filter=empireDateFilter(Number($('empire-year')?.value||new Date().getFullYear()));
   empireMap.addLayer({id:'empire-boundary-fill',type:'fill',source:'empire-boundaries','source-layer':'boundaries',filter,paint:{'fill-color':['to-color',['feature-state','display_color'],['at',['%',['abs',['to-number',['get','osm_id'],0]],12],['literal',EMPIRE_PALETTE]]],'fill-opacity':0.34,'fill-outline-color':'#d9b85e'}});
   empireMap.addLayer({id:'empire-boundary-selected',type:'fill',source:'empire-boundaries','source-layer':'boundaries',filter:['==',['get','osm_id'],-1],paint:{'fill-color':'#d9b85e','fill-opacity':0.48}});
   empireMap.addLayer({id:'empire-boundary-outline',type:'line',source:'empire-boundaries','source-layer':'boundaries',filter,paint:{'line-color':'#e0c16d','line-width':['interpolate',['linear'],['zoom'],1,0.8,5,1.7],'line-opacity':0.96}});
   empireMap.addSource('empire-cliopatria-boundaries',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
   empireMap.addLayer({id:'empire-cliopatria-fill',type:'fill',source:'empire-cliopatria-boundaries',layout:{'fill-sort-key':['-',0,['to-number',['get','AreaSqKM'],0]]},paint:{'fill-color':['to-color',['get','display_color'],FALLBACK_POLITY_COLOUR],'fill-opacity':0.36,'fill-outline-color':'#d9b85e'}},'empire-boundary-fill');
   empireMap.addLayer({id:'empire-cliopatria-outline',type:'line',source:'empire-cliopatria-boundaries',paint:{'line-color':'#e0c16d','line-width':['interpolate',['linear'],['zoom'],1,0.8,5,1.7],'line-opacity':0.92,'line-dasharray':[2,2]}});
   empireMap.addLayer({id:'empire-cliopatria-selected',type:'line',source:'empire-cliopatria-boundaries',filter:['==',['get','OBJECTID'],-1],paint:{'line-color':'#fff0a0','line-width':3,'line-opacity':1}});
   empireMap.on('click','empire-boundary-fill',event=>{const feature=event.features?.[0];if(feature)loadEmpireSelection(feature,Number($('empire-year')?.value||new Date().getFullYear()));});
   empireMap.on('click','empire-cliopatria-fill',event=>{if(empireMap.queryRenderedFeatures(event.point,{layers:['empire-boundary-fill']}).length)return;const feature=event.features?.[0];if(feature)loadCliopatriaSelection(feature,Number($('empire-year')?.value||new Date().getFullYear()));});
   empireMap.on('mouseenter','empire-boundary-fill',()=>{empireMap.getCanvas().style.cursor='pointer';});
   empireMap.on('mouseleave','empire-boundary-fill',()=>{empireMap.getCanvas().style.cursor='';});
   empireMap.on('mouseenter','empire-cliopatria-fill',()=>{empireMap.getCanvas().style.cursor='pointer';});
   empireMap.on('mouseleave','empire-cliopatria-fill',()=>{empireMap.getCanvas().style.cursor='';});
   const territoryTooltip=document.createElement('div');
   territoryTooltip.className='empire-territory-tooltip';
   territoryTooltip.hidden=true;
   host.append(territoryTooltip);
   empireMap.on('mousemove',event=>{
    const layers=['empire-boundary-fill','empire-cliopatria-fill'].filter(id=>empireMap.getLayer(id));
    if(!layers.length)return;
    const feature=layers.length?empireMap.queryRenderedFeatures(event.point,{layers}).find(item=>item?.properties):null;
    const properties=feature?.properties||{};
    const label=String(properties.name_en||properties.name||properties.Name||properties.NAME||properties['name:en']||properties.polity_name||'').trim();
    if(!label){territoryTooltip.hidden=true;return;}
    territoryTooltip.textContent=label;
    territoryTooltip.style.left=Math.max(8,Math.min(host.clientWidth-220,event.point.x+12))+'px';
    territoryTooltip.style.top=Math.max(8,Math.min(host.clientHeight-42,event.point.y+12))+'px';
    territoryTooltip.hidden=false;
   });
   empireMap.on('mouseout',()=>{territoryTooltip.hidden=true;});
   const status=$('empire-map-status');if(status)status.textContent=register.status==='loaded'?'Empire register loaded · '+register.count+' candidate boundaries · select a territory':'Empire register unavailable; using OHM tile classification · select a territory';
   updateEmpireMapYear(Number($('empire-year')?.value||new Date().getFullYear()));
  });
  empireMap.on('error',event=>{
   const message=String(event?.error?.message||event?.message||'Map resource failed.');
   const url=String(event?.url||event?.error?.url||'');
   console.warn('Empire map source error:',event?.error||event);
   const status=$('empire-map-status');
   if(status)status.textContent='Historical map resource error: '+message.slice(0,140);
  });
 }catch(error){console.error('Empire map initialisation failed:',error);const status=$('empire-map-status');if(status)status.textContent='Map initialisation failed.';}
}
function initEmpireTimeline(){
 const slider=$('empire-year');if(!slider)return;
 const currentYear=new Date().getFullYear();slider.max=String(currentYear);slider.value=String(currentYear);
 const currentLabel=$('empire-current-year-label');if(currentLabel)currentLabel.textContent=currentYear+' CE';
 const update=()=>{const year=Number(slider.value),label=empireYearLabel(year);empireSetText('empire-year-value',label);empireSetText('empire-date-label',label);updateEmpireMapYear(year);scheduleEmpireSelectionRefresh(year);};
 slider.addEventListener('input',update);update();
 document.querySelectorAll('[data-view="empire"]').forEach(button=>button.addEventListener('click',()=>{loadEmpireTimelineBar();requestAnimationFrame(()=>{initEmpireMap();if(empireMap)empireMap.resize();});}));
 const panel=document.querySelector('.empire-details-panel'),toggle=$('empire-details-collapse');
 if(panel&&toggle){
  const apply=collapsed=>{panel.classList.toggle('is-collapsed',collapsed);panel.closest('.empire-workspace')?.classList.toggle('details-collapsed',collapsed);toggle.setAttribute('aria-expanded',String(!collapsed));toggle.setAttribute('aria-label',collapsed?'Expand polity details':'Collapse polity details');toggle.title=toggle.getAttribute('aria-label');toggle.textContent=collapsed?'›':'⌄';LOCAL.setItem('context.polityDetailsCollapsed',String(collapsed));requestAnimationFrame(()=>empireMap?.resize());};
  apply(LOCAL.getItem('context.polityDetailsCollapsed')!=='false');
  toggle.addEventListener('click',()=>apply(!panel.classList.contains('is-collapsed')));
 }
}
initGlobalDataPreflight();
initGlobalBulkAcquisition();
initOfflineDataManager();

async function getNavalIconManifest(){if(!navalIconManifestPromise)navalIconManifestPromise=getJSON('/assets/icons/naval/manifest.json');return navalIconManifestPromise;}
async function ensureNavalMapIcon(iconKey){
 const m=state.map.instance,id='ctx-naval-'+iconKey;if(!m||!mapStyleReady(m))return null;if(m.hasImage(id))return id;if(navalIconPromises.has(id))return navalIconPromises.get(id);
 const task=(async()=>{const manifest=await getNavalIconManifest(),entry=manifest[iconKey];if(!entry||!entry.file)throw new Error('Supplied naval icon is missing from its manifest: '+iconKey);const image=await new Promise((resolve,reject)=>m.loadImage('/assets/icons/naval/'+entry.file,(error,result)=>error?reject(error):resolve(result)));if(!m.hasImage(id))m.addImage(id,image,{pixelRatio:2});return id;})();
 navalIconPromises.set(id,task);try{return await task;}catch(error){navalIconPromises.delete(id);throw error;}
}
function clusterNavalFormationFeatures(features,m){
 const groups=new Map();for(const feature of features){const id=feature.properties?.formation_id;if(!id)continue;if(!groups.has(id))groups.set(id,[]);groups.get(id).push(feature);}
 const clustered=new Set(),clusters=[];
 for(const [id,members] of groups){if(members.length<2)continue;const points=members.map(item=>m.project(item.geometry.coordinates)),cx=points.reduce((sum,p)=>sum+p.x,0)/points.length,cy=points.reduce((sum,p)=>sum+p.y,0)/points.length,spread=Math.max(...points.map(p=>Math.hypot(p.x-cx,p.y-cy)));
  const times=members.map(item=>Date.parse(item.properties.observed_at||'')).filter(Number.isFinite),timeCoherent=times.length===members.length&&(Math.max(...times)-Math.min(...times)<=24*60*60*1000);if(spread<=48&&timeCoherent){const centre=m.unproject([cx,cy]),first=members[0].properties;clusters.push({type:'Feature',id:'naval-formation-'+id,geometry:{type:'Point',coordinates:[centre.lng,centre.lat]},properties:{formation_id:id,formation_name:first.formation_name,formation_type:first.formation_type,country_code:first.country_code,count:members.length,member_ids:members.map(item=>item.properties.vessel_id),icon_id:'ctx-naval-strike-group'}});members.forEach(item=>clustered.add(item.id));}
 }
 return{individuals:features.filter(item=>!clustered.has(item.id)),clusters};
}
async function refreshNavalMapLayer(){
 const m=state.map.instance;if(!m||!mapStyleReady(m)||!m.getSource('naval-assets'))return;
 const selected=NAVAL_GROUPS.flatMap(group=>group.items.map(item=>({group,item}))).filter(entry=>state.layerEnabled['naval-'+entry.item.key]);
 const visible=selected.length>0;
 for(const id of ['naval-assets-symbol','naval-assets-country-flag','naval-formation-clusters-circle','naval-formation-clusters-symbol','naval-formation-clusters-count'])if(m.getLayer(id))m.setLayoutProperty(id,'visibility',visible?'visible':'none');
 if(!visible){m.getSource('naval-assets').setData({type:'FeatureCollection',features:[]});m.getSource('naval-formation-clusters').setData({type:'FeatureCollection',features:[]});navalMapRequestKey=null;return;}
 const bounds=m.getBounds(),bbox=[bounds.getWest(),bounds.getSouth(),bounds.getEast(),bounds.getNorth()].map(value=>Number(value.toFixed(4))).join(','),types=[...new Set(selected.map(entry=>entry.item.icon))].join(','),key=bbox+'|'+types;
 if(key===navalMapRequestKey&&Date.now()-navalMapLastFetchedAt<12000)return;if(navalMapRefreshPromise){navalMapRefreshPending=true;return navalMapRefreshPromise;}
 navalMapRefreshPromise=(async()=>{const collection=await getJSON('/api/naval/assets?bbox='+encodeURIComponent(bbox)+'&types='+encodeURIComponent(types)),features=Array.isArray(collection.features)?collection.features:[],prepared=[];
  for(const feature of features){try{const icon=await ensureNavalMapIcon(feature.properties.icon_key);if(!icon)continue;feature.properties.icon_id=icon;feature.properties.flag_icon=ensureCountryFlagIcon(feature.properties.country_code)||'';prepared.push(feature);}catch(error){console.warn('Supplied naval icon could not be loaded:',feature.properties.icon_key,error);}}
  const clustered=clusterNavalFormationFeatures(prepared,m);if(clustered.clusters.length)await ensureNavalMapIcon('strike-group');
  m.getSource('naval-assets').setData({type:'FeatureCollection',features:clustered.individuals});
  m.getSource('naval-formation-clusters').setData({type:'FeatureCollection',features:clustered.clusters});
  navalMapRequestKey=key;navalMapLastFetchedAt=Date.now();
 })().finally(()=>{navalMapRefreshPromise=null;if(navalMapRefreshPending){navalMapRefreshPending=false;refreshNavalMapLayer().catch(error=>console.warn('Naval map refresh retry failed:',error));}});
 return navalMapRefreshPromise;
}
function navalEscapeHtml(value){return String(value??'Unknown').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));}
function navalFlagEmoji(code){const value=String(code||'').toUpperCase();if(!/^[A-Z]{2}$/.test(value))return '';return [...value].map(char=>String.fromCodePoint(127397+char.charCodeAt(0))).join('');}
function showNavalVesselPopup(properties,coordinates){
 const m=state.map.instance;if(!m||!window.maplibregl?.Popup)return;const p=properties||{},country=navalFlagEmoji(p.country_code)+' '+(p.country_code||'Unknown'),coordinateText=Array.isArray(coordinates)?Number(coordinates[1]).toFixed(4)+', '+Number(coordinates[0]).toFixed(4):'Unknown';
 const rows=[['Name',p.name],['Country and flag',country],['Hull number',p.hull_number],['MMSI',p.mmsi],['Category',p.category_key],['Vessel type',p.vessel_type],['Class',p.vessel_class],['Operator',p.operator],['Service status',p.service_status],['Commissioning date',p.commissioning_date],['Home port',p.home_port],['Naval base',p.naval_base],['Fleet assignment',p.fleet_assignment],['Operational command',p.operational_command],['Formation',p.formation_name],['Formation type',p.formation_type],['Formation role',p.formation_role],['Position',coordinateText],['Observation timestamp',p.observed_at],['Observation type',p.position_kind],['Position source',p.position_source],['Data age',p.data_age_seconds==null?null:Math.round(p.data_age_seconds/86400)+' days'],['Identification source',p.identification_source],['Last verified',p.last_verified_at],['Confidence / uncertainty',p.confidence],['Conflicting sources',Array.isArray(p.conflicting_sources)?p.conflicting_sources.join('; ')||'None recorded':'Not recorded']];
 const html='<div class="naval-map-popup"><h3>'+navalEscapeHtml(p.name)+'</h3><dl>'+rows.map(([key,value])=>'<div><dt>'+navalEscapeHtml(key)+'</dt><dd>'+navalEscapeHtml(value)+'</dd></div>').join('')+'</dl><p>Sources: '+navalEscapeHtml((p.sources||[]).map(item=>item.name).join('; ')||'Unknown')+'</p><button type="button" data-naval-open-vessel="'+navalEscapeHtml(p.vessel_id)+'">OPEN VESSEL RECORD</button></div>';
 const popup=new maplibregl.Popup({closeButton:true,closeOnClick:true,maxWidth:'380px'}).setLngLat(coordinates).setHTML(html).addTo(m);
 popup.getElement()?.querySelector('[data-naval-open-vessel]')?.addEventListener('click',()=>openNavalVesselRecord(p.vessel_id));
}
async function showNavalFormationPopup(properties,location){
 const m=state.map.instance;if(!m||!window.maplibregl?.Popup)return;try{if(!navalCatalogueCache)await loadNavalCatalogue();const formation=navalCatalogueCache.formations.find(item=>item.id===properties.formation_id);if(!formation)return;const members=formation.members.map(id=>navalCatalogueCache.vessels.find(item=>item.id===id)).filter(Boolean),html='<div class="naval-map-popup"><h3>'+navalEscapeHtml(formation.name)+'</h3><p>'+navalEscapeHtml(formation.formation_type)+' · '+navalEscapeHtml(navalFlagEmoji(formation.country_code)+' '+(formation.country_code||'Unknown'))+' · historical observation '+navalEscapeHtml(formation.observed_on)+'</p><p>'+navalEscapeHtml(formation.flagship_status||'Flagship not documented')+'</p><p>'+Number(properties.count||0)+' geographically and temporally coherent member positions represented in this cluster.</p><ul>'+members.map(item=>'<li>'+navalEscapeHtml(item.name)+' ('+navalEscapeHtml(item.hull_number)+') · '+navalEscapeHtml((formation.member_roles||{})[item.id]||item.vessel_type||'Role not documented')+'</li>').join('')+'</ul><p>Sources: '+navalEscapeHtml((formation.sources||[]).map(item=>item.name).join('; '))+'</p><button type="button" data-naval-open-formation="'+navalEscapeHtml(formation.id)+'">OPEN FORMATION RECORD</button></div>';const popup=new maplibregl.Popup({closeButton:true,maxWidth:'380px'}).setLngLat(location).setHTML(html).addTo(m);popup.getElement()?.querySelector('[data-naval-open-formation]')?.addEventListener('click',()=>openNavalFormationRecord(formation.id));}catch(error){console.warn('Naval formation details unavailable:',error);}
}
async function loadNavalCatalogue(){navalCatalogueCache=await getJSON('/api/naval/catalogue');return navalCatalogueCache;}
async function openNavalVesselRecord(id){
 if(!navalCatalogueCache)await loadNavalCatalogue();
 switchView('sources');
 requestAnimationFrame(()=>{showNavalVesselDetails(id);$('naval-assets-data-panel')?.scrollIntoView({behavior:'smooth',block:'start'});$('naval-vessel-detail')?.scrollIntoView({behavior:'smooth',block:'nearest'});});
}
async function openNavalFormationRecord(id){
 if(!navalCatalogueCache)await loadNavalCatalogue();
 switchView('sources');
 requestAnimationFrame(()=>{const select=$('naval-formation-select');if(select)select.value=id;showNavalFormationDetails(id);$('naval-assets-data-panel')?.scrollIntoView({behavior:'smooth',block:'start'});$('naval-formation-detail')?.scrollIntoView({behavior:'smooth',block:'nearest'});});
}
function showNavalVesselDetails(id){
 const host=$('naval-vessel-detail');if(!host||!navalCatalogueCache)return;const vessel=navalCatalogueCache.vessels.find(item=>item.id===id);if(!vessel)return;
 const memberships=(vessel.formation_memberships||[]).map(fid=>navalCatalogueCache.formations.find(item=>item.id===fid)).filter(Boolean),country=navalFlagEmoji(vessel.country_code)+' '+(vessel.country_code||'Unknown');
 const rows=[['Name',vessel.name],['Country and national flag',country],['Hull number',vessel.hull_number],['MMSI',vessel.mmsi],['Category',vessel.category_key],['Vessel type',vessel.vessel_type],['Class',vessel.vessel_class],['Operator',vessel.operator],['Service status',vessel.service_status],['Commissioning date',vessel.commissioning_date],['Home port',vessel.home_port],['Naval base',vessel.naval_base],['Fleet assignment',vessel.fleet_assignment],['Operational command',vessel.operational_command],['Position',vessel.position?Number(vessel.position.latitude).toFixed(4)+', '+Number(vessel.position.longitude).toFixed(4):'No verified historical position is installed'],['Position timestamp',vessel.position?.observed_at],['Position type',vessel.position?.position_kind],['Data age',vessel.position?.observed_at?Math.max(0,Math.floor((Date.now()-Date.parse(vessel.position.observed_at))/86400000))+' days':null],['Position source',vessel.position?.source_name||vessel.position?.sources?.[0]?.name]];
 const membershipLinks=memberships.map(formation=>'<div class="naval-related-record"><button type="button" data-naval-open-formation="'+navalEscapeHtml(formation.id)+'">'+navalEscapeHtml(formation.name)+' ('+navalEscapeHtml(formation.observed_on)+')</button><span>'+navalEscapeHtml((formation.member_roles||{})[vessel.id]||'Role not documented')+' · other members: '+navalEscapeHtml(formation.members.map(mid=>navalCatalogueCache.vessels.find(item=>item.id===mid)).filter(item=>item&&item.id!==vessel.id).map(item=>item.name+' ('+item.hull_number+')').join(', '))+'</span></div>').join('')||'None recorded';
 host.innerHTML='<div class="naval-detail-card"><h3>'+navalEscapeHtml(vessel.name)+'</h3><dl>'+rows.map(([key,value])=>'<div><dt>'+navalEscapeHtml(key)+'</dt><dd>'+navalEscapeHtml(value)+'</dd></div>').join('')+'</dl><p><b>Documented formations:</b></p>'+(membershipLinks==='None recorded'?'<p>None recorded</p>':membershipLinks)+'<p><b>Identification source:</b> '+navalEscapeHtml((vessel.sources||[]).map(item=>item.name).join('; '))+'</p><p><b>Last verified:</b> '+navalEscapeHtml(vessel.last_verified_at||'Not recorded')+'</p><p><b>Confidence / uncertainty:</b> '+navalEscapeHtml(vessel.confidence||'Not assessed')+'</p><p><b>Conflicting-source warnings:</b> '+navalEscapeHtml((vessel.conflicting_sources||[]).join('; ')||'None recorded')+'</p></div>';
}
function showNavalFormationDetails(id){
 const host=$('naval-formation-detail');if(!host||!navalCatalogueCache)return;const formation=navalCatalogueCache.formations.find(item=>item.id===id);if(!formation){host.textContent='No documented formation is available.';return;}
 const members=formation.members.map(mid=>navalCatalogueCache.vessels.find(item=>item.id===mid)).filter(Boolean);
 host.innerHTML='<div class="naval-detail-card"><h3>'+navalEscapeHtml(formation.name)+'</h3><dl><div><dt>Formation type</dt><dd>'+navalEscapeHtml(formation.formation_type)+'</dd></div><div><dt>Country</dt><dd>'+navalEscapeHtml(navalFlagEmoji(formation.country_code)+' '+(formation.country_code||'Unknown'))+'</dd></div><div><dt>Documented on</dt><dd>'+navalEscapeHtml(formation.observed_on)+'</dd></div><div><dt>Flagship</dt><dd>'+navalEscapeHtml(formation.flagship_id?members.find(item=>item.id===formation.flagship_id)?.name:formation.flagship_status)+'</dd></div></dl><b>Documented members</b><ul>'+members.map(item=>'<li><button type="button" data-naval-open-vessel="'+navalEscapeHtml(item.id)+'">'+navalEscapeHtml(item.name)+' ('+navalEscapeHtml(item.hull_number)+') · '+navalEscapeHtml((formation.member_roles||{})[item.id]||item.vessel_type||'Role not documented')+'</button></li>').join('')+'</ul><p><b>Temporal limitation:</b> '+navalEscapeHtml(formation.temporal_status)+'</p><p><b>Sources:</b> '+navalEscapeHtml((formation.sources||[]).map(item=>item.name+' · '+item.verified_on).join('; '))+'</p></div>';
}
function renderNavalCatalogue(){
 if(!navalCatalogueCache)return;const stateData=navalCatalogueCache.status||{},status=$('naval-assets-status'),select=$('naval-formation-select'),sources=$('naval-source-register');
 if(status)status.textContent=(stateData.record_count||0)+' vessel records · '+(stateData.formation_count||0)+' documented formations · '+(stateData.position_count||0)+' eligible historical positions · global coverage: no';
 if(select){select.replaceChildren();const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Select a documented formation';select.append(placeholder);for(const formation of navalCatalogueCache.formations||[]){const option=document.createElement('option');option.value=formation.id;option.textContent=formation.name+' · '+formation.observed_on+' (historical)';select.append(option);}}
 if(sources){sources.replaceChildren();for(const source of stateData.sources||[]){const row=document.createElement('div');row.className='naval-source-row';const name=document.createElement('b');name.textContent=source.name;const note=document.createElement('span');note.textContent='Coverage: '+(source.coverage||'Not documented')+' Licence: '+(source.licence||'Not documented')+' Retrieval: '+(source.method||'Not documented')+' Update frequency: '+(source.update_frequency||'Not documented')+' Limitations: '+(source.limitation||'Not documented');sources.append(name,note);}}
 const limitations=$('naval-source-limitations');if(limitations)limitations.textContent=(stateData.limitations||[]).join(' ');
}
function renderNavalVesselSearch(){
 const query=String($('naval-vessel-query')?.value||'').trim().toLocaleLowerCase(),host=$('naval-vessel-results');if(!host||!navalCatalogueCache)return;host.replaceChildren();const matches=(navalCatalogueCache.vessels||[]).filter(item=>!query||String(item.name).toLocaleLowerCase().includes(query)||String(item.hull_number).toLocaleLowerCase().includes(query));
 if(!matches.length){host.textContent='No matching vessel in the locally verified catalogue.';return;}for(const item of matches){const button=document.createElement('button');button.type='button';button.className='naval-vessel-result';button.textContent=item.name+' ('+item.hull_number+') · '+(item.vessel_type||'type not recorded');button.addEventListener('click',()=>showNavalVesselDetails(item.id));host.append(button);}
}
async function trackNavalFormation(){
 const id=$('naval-formation-select')?.value;if(!id||!navalCatalogueCache)return;const formation=navalCatalogueCache.formations.find(item=>item.id===id);if(!formation)return;showNavalFormationDetails(id);
 const members=formation.members.map(mid=>navalCatalogueCache.vessels.find(item=>item.id===mid)).filter(Boolean),positions=members.filter(item=>item.position&&Number.isFinite(item.position.longitude)&&Number.isFinite(item.position.latitude)&&isNavalMembershipValidAt(formation,item.position.observed_at));
 if(!positions.length){const host=$('naval-formation-detail');if(host){const note=document.createElement('p');note.textContent='No verified historical position observations are installed for this formation. No artificial group position has been created.';host.append(note);}return;}
 for(const vessel of positions){const item=NAVAL_GROUPS.flatMap(group=>group.items).find(entry=>entry.icon===vessel.icon_key);if(item)state.layerEnabled['naval-'+item.key]=true;}
 persistMapSettings();renderLayerControls();renderMap();refreshNavalMapLayer().catch(()=>{});
 const m=state.map.instance;if(m){if(positions.length>1){const bounds=new maplibregl.LngLatBounds();positions.forEach(item=>bounds.extend([item.position.longitude,item.position.latitude]));m.fitBounds(bounds,{padding:90,maxZoom:8});}else m.flyTo({center:[positions[0].position.longitude,positions[0].position.latitude],zoom:7});}
}
function initNavalTracker(){
 const panel=$('naval-assets-data-panel');if(panel&&!panel.dataset.navalNavigationBound){panel.addEventListener('click',event=>{const formationButton=event.target.closest('[data-naval-open-formation]');if(formationButton){const id=formationButton.getAttribute('data-naval-open-formation');const select=$('naval-formation-select');if(select)select.value=id;showNavalFormationDetails(id);return;}const vesselButton=event.target.closest('[data-naval-open-vessel]');if(vesselButton)showNavalVesselDetails(vesselButton.getAttribute('data-naval-open-vessel'));});panel.dataset.navalNavigationBound='1';}
 $('naval-vessel-search')?.addEventListener('click',renderNavalVesselSearch);$('naval-vessel-query')?.addEventListener('keydown',event=>{if(event.key==='Enter')renderNavalVesselSearch();});
 $('naval-formation-select')?.addEventListener('change',event=>showNavalFormationDetails(event.target.value));$('naval-formation-track')?.addEventListener('click',()=>trackNavalFormation());
 $('naval-catalogue-refresh')?.addEventListener('click',async()=>{try{await loadNavalCatalogue();renderNavalCatalogue();renderNavalVesselSearch();}catch(error){$('naval-assets-status').textContent='Catalogue refresh failed: '+error.message;}});
 $('naval-import-submit')?.addEventListener('click',async()=>{const file=$('naval-import-file')?.files?.[0],label=$('naval-import-status');if(!file){if(label)label.textContent='Select a verified JSON bundle first.';return;}try{const bundle=JSON.parse(await file.text());const result=await postJSON('/api/naval/import',bundle);if(label)label.textContent='Imported; schema and safety checks passed. '+(result.naval?.record_count||0)+' vessel records are now available.';await loadNavalCatalogue();renderNavalCatalogue();renderNavalVesselSearch();navalMapRequestKey=null;refreshNavalMapLayer().catch(()=>{});if(typeof refreshOfflineManagerInventory==='function')refreshOfflineManagerInventory();}catch(error){if(label)label.textContent='Import rejected: '+error.message;}});
 loadNavalCatalogue().then(()=>{renderNavalCatalogue();renderNavalVesselSearch();}).catch(error=>{const status=$('naval-assets-status');if(status)status.textContent='Naval catalogue unavailable: '+error.message;});
}

initEmpireTimeline();
let empirePackagePollTimer=null;
async function refreshEmpirePackagePanel(){
 clearTimeout(empirePackagePollTimer);
 const state=await getJSON('/api/empire/package');
 const label=$('empire-package-status'),bar=$('empire-package-progress'),percent=$('empire-package-percent');
 const detail=$('empire-package-progress-detail'),bytes=$('empire-package-bytes'),components=$('empire-package-components');
 const start=$('empire-package-start'),pause=$('empire-package-pause');
 if(label)label.textContent=String(state.state||'unknown').replaceAll('_',' ').toUpperCase()+' · '+(state.stage||'Status unavailable')+(state.current?' · '+state.current:'');
 if(bar){if(Number.isFinite(state.progress_percent)){bar.value=state.progress_percent;bar.setAttribute('aria-valuenow',String(Math.round(state.progress_percent)));}else{bar.removeAttribute('value');bar.removeAttribute('aria-valuenow');}}
 if(percent)percent.textContent=Number.isFinite(state.progress_percent)?Math.round(state.progress_percent)+'% of processing tasks':'Indeterminate';
 if(detail)detail.textContent='Snapshots '+(state.snapshots_done||0)+'/'+(state.snapshots_total||0)+' · '+(state.polity_count||0).toLocaleString()+' polities · '+(state.qid_count||0).toLocaleString()+' Wikidata identifiers · total provider payload not published';
 if(bytes)bytes.textContent='Downloaded '+offlineManagerSize(state.downloaded_bytes||0)+' · '+offlineManagerSize(state.download_speed_bytes_per_second||0)+'/s · remaining bytes and byte-based ETA unavailable · local package '+offlineManagerSize(state.local_bytes||0);
 if(components){components.replaceChildren();for(const item of state.components||[]){const row=document.createElement('div');row.className='empire-package-component';const name=document.createElement('span');name.textContent=item.label;const value=document.createElement('b');value.textContent=item.complete?'COMPLETE':item.present?'ACQUIRED / GAPS':'NOT ACQUIRED';row.append(name,value);components.append(row);}}
 const gaps=state.gaps||{};
 const gapText='Briefs unavailable: '+(gaps.briefs_unavailable||0)+' · capital records unknown: '+(gaps.capitals_unknown||0)+' · heraldry unavailable: '+(gaps.heraldry_unavailable||0)+' · heraldry excluded/failed: '+(gaps.heraldry_excluded_or_failed||0);
 const gapHost=$('empire-package-gaps');if(gapHost)gapHost.textContent=gapText;
 if(start){start.disabled=state.state==='downloading';start.textContent=state.complete?'DATASET COMPLETE':state.state==='downloading'?'ACQUIRING…':state.state==='incomplete'?'RETRY FAILED COMPONENTS':'DOWNLOAD COMPLETE DATASET';}
 if(pause)pause.hidden=state.state!=='downloading';
 if(state.state==='downloading')empirePackagePollTimer=setTimeout(()=>refreshEmpirePackagePanel().catch(error=>{if(label)label.textContent='Status refresh failed: '+error.message;}),1500);
 return state;
}
function initEmpirePackageManager(){
 const start=$('empire-package-start'),pause=$('empire-package-pause');
 start?.addEventListener('click',async()=>{start.disabled=true;try{await requestPageDataset('/api/empire/package/start');}catch(error){const label=$('empire-package-status');if(label)label.textContent=error.message;}finally{refreshEmpirePackagePanel().catch(()=>{});}});
 pause?.addEventListener('click',async()=>{pause.disabled=true;try{await postJSON('/api/empire/package/pause',{});}catch(error){const label=$('empire-package-status');if(label)label.textContent='Pause request failed: '+error.message;}finally{pause.disabled=false;refreshEmpirePackagePanel().catch(()=>{});}});
 refreshEmpirePackagePanel().catch(error=>{const label=$('empire-package-status');if(label)label.textContent='Package status unavailable: '+error.message;});
}
initEmpirePackageManager();
initNavalTracker();
// Most of the stylesheet uses pixel sizes, so scale elements rather than a root font size.
// Map containers and their ancestors stay unscaled: CSS zoom would shift MapLibre click positions.
const UNSCALED_MAPS='#maplibre-map,#empire-map,.maplibregl-map';
function scaleInterface(node,scale){
 if(!node)return;
 for(const child of node.children){
  if(child.matches(UNSCALED_MAPS+',.sidebar-logo,.sidebar-collapse'))continue;
  if(child.querySelector(UNSCALED_MAPS)){child.style.zoom='';scaleInterface(child,scale);}
  else child.style.zoom=scale===1?'':String(scale);
 }
}
function initInterfaceZoom(){
 const control=$('ui-zoom-control'),button=$('ui-zoom-toggle'),popover=$('ui-zoom-popover'),slider=$('ui-zoom-slider'),label=$('ui-zoom-value');
 if(!control||!button||!popover||!slider||button.dataset.bound==='1')return;
 button.dataset.bound='1';
 const apply=(raw,persist=true)=>{const value=Math.max(80,Math.min(125,Math.round(Number(raw)/5)*5));for(const root of document.querySelectorAll('.sidebar,.main-area'))scaleInterface(root,value/100);document.documentElement.dataset.interfaceZoom=String(value);slider.value=String(value);if(label)label.textContent=value+'%';if(persist)LOCAL.setItem('context.interfaceZoom',String(value));};
 const open=()=>{popover.hidden=false;};
 const close=()=>{if(!control.contains(document.activeElement))popover.hidden=true;};
 button.addEventListener('mouseenter',open);button.addEventListener('focus',open);button.addEventListener('click',()=>popover.hidden=!popover.hidden);
 control.addEventListener('mouseleave',()=>{if(!control.contains(document.activeElement))popover.hidden=true;});
 control.addEventListener('focusout',event=>{if(!control.contains(event.relatedTarget))popover.hidden=true;});
 slider.addEventListener('input',()=>apply(slider.value));
 $('ui-zoom-reset')?.addEventListener('click',()=>apply(100));
 apply(LOCAL.getItem('context.interfaceZoom')||100,false);
}
initInterfaceZoom();
const OPERATIONAL_COUNTER_DEFAULTS=['conflict-records','naval-assets','space-stations','satellites','renewable-generation-kwh','nonrenewable-generation-kwh','electricity-consumption-kwh','oil-reserves-barrels'];
const OPERATIONAL_COUNTER_DATASETS=[
 {id:'conflict-records',label:'Conflict Records',group:'Events',kind:'conflict'},
 {id:'naval-assets',label:'Naval Warfare Assets',group:'Naval',kind:'naval'},
 {id:'space-stations',label:'Space Stations',group:'Orbital Objects',kind:'stations'},
 {id:'satellites',label:'Satellites',group:'Orbital Objects',kind:'satellites'},
 {id:'renewable-generation-kwh',label:'Renewable electricity generated (kWh)',group:'Energy Statistics',kind:'energy'},
 {id:'nonrenewable-generation-kwh',label:'Non-renewable electricity generated (kWh)',group:'Energy Statistics',kind:'energy'},
 {id:'electricity-consumption-kwh',label:'Electricity consumption (kWh)',group:'Energy Statistics',kind:'energy'},
 {id:'oil-reserves-barrels',label:'Estimated remaining proven oil reserves (barrels)',group:'Energy Statistics',kind:'energy'},
 {id:'earthquakes',label:'Earthquakes',group:'Terrestrial Events',kind:'feed'},
 {id:'natural-events',label:'Other terrestrial events',group:'Terrestrial Events',kind:'feed'},
 {id:'weather-alerts',label:'Weather Alerts',group:'Weather',kind:'feed'},
 {id:'aircraft',label:'Aircraft observations',group:'Aerospace',kind:'feed'},
 {id:'orbital-objects',label:'All orbital objects',group:'Orbital Objects',kind:'orbital-all'},
 ...[
  ['comms-data-centres','Data Centres'],['energy-solar','Solar generation sites'],['energy-wind','Wind generation sites'],['energy-hydro','Hydro generation sites'],['energy-bioenergy','Bioenergy generation sites'],['energy-geothermal','Geothermal generation sites'],['energy-oil','Oil generation sites'],['energy-gas','Gas generation sites'],['energy-coal','Coal generation sites'],['energy-nuclear','Nuclear generation sites'],['energy-pipelines','Oil and gas pipelines'],['energy-refineries','Refineries'],['energy-substations','Substations'],['energy-lng-terminals','LNG terminals'],['energy-storage-facilities','Energy storage facilities'],['ports-airports','Airports and airfields'],['ports-seaports','Seaports and major harbours'],['ports-border-crossings','Land border crossings'],['ports-spaceports','Spaceports']
 ].map(([id,label])=>({id:'layer:'+id,label,group:'Map Layers',kind:'layer',layer:id})),
 ...[
  ['SP.POP.TOTL','Population','Demographics'],['NY.GDP.MKTP.CD','GDP','Economy'],['NY.GDP.PCAP.CD','GDP per capita','Economy'],['NY.GDP.MKTP.KD.ZG','GDP growth','Economy'],['FP.CPI.TOTL.ZG','Inflation','Economy'],['SL.UEM.TOTL.ZS','Unemployment','Economy'],['SP.DYN.LE00.IN','Life expectancy','Health'],['SH.DYN.MORT','Under-five mortality','Health'],['SH.XPD.CHEX.GD.ZS','Health expenditure','Health'],['EG.FEC.RNEW.ZS','Renewable energy consumption share','Energy'],['EG.ELC.ACCS.ZS','Access to electricity','Energy'],['EN.ATM.CO2E.PC','CO₂ emissions per capita','Environment'],['AG.LND.FRST.ZS','Forest area','Environment'],['ER.H2O.FWAG.ZS','Agricultural freshwater withdrawals','Water'],['IT.NET.USER.ZS','Internet use','Connectivity'],['SE.ADT.LITR.ZS','Adult literacy','Education'],['SP.URB.TOTL.IN.ZS','Urban population','Demographics'],['SP.DYN.TFRT.IN','Fertility rate','Demographics'],['NV.AGR.TOTL.ZS','Agriculture value added share','Agriculture'],['NV.AGR.TOTL.CD','Agriculture value added','Agriculture'],['AG.PRD.FOOD.XD','Food production index','Agriculture'],['AG.LND.ARBL.ZS','Arable land','Agriculture'],['AG.YLD.CREL.KG','Cereal yield','Agriculture'],['AG.LND.AGRI.ZS','Agricultural land','Agriculture'],['NE.EXP.GNFS.ZS','Exports of goods and services','Trade'],['NE.IMP.GNFS.ZS','Imports of goods and services','Trade'],['GC.DOD.TOTL.GD.ZS','Government debt','Public Finance'],['SH.STA.MMRT','Maternal mortality','Health'],['SH.MED.PHYS.ZS','Physicians','Health'],['EG.USE.COMM.KT.OE','Total energy use','Energy'],['EG.USE.PCAP.KG.OE','Energy use per capita','Energy'],['EG.ELC.RNEW.ZS','Renewable electricity output share','Energy']
 ].map(([code,label,group])=>({id:'wdi:'+code,label,group:'Statistics · '+group,kind:'wdi',code}))
];
let operationalCounterConfig=null,operationalCounterEditIndex=null,operationalCounterLastRefresh=0,operationalCounterRefreshPromise=null;
function operationalCounterConfigLoad(){if(operationalCounterConfig)return operationalCounterConfig;const saved=safeParse('context.operationalCounters',null);operationalCounterConfig=Array.isArray(saved)?saved.filter(id=>OPERATIONAL_COUNTER_DATASETS.some(item=>item.id===id)).slice(0,16):OPERATIONAL_COUNTER_DEFAULTS.slice();if(!operationalCounterConfig.length)operationalCounterConfig=OPERATIONAL_COUNTER_DEFAULTS.slice();return operationalCounterConfig;}
function saveOperationalCounterConfig(){LOCAL.setItem('context.operationalCounters',JSON.stringify(operationalCounterConfig));}
function renderOperationalCounters(){
 const host=$('dashboard-metrics');if(!host)return;const config=operationalCounterConfigLoad();host.querySelectorAll('.metric-chip').forEach(node=>node.remove());
 config.forEach((id,index)=>{const item=OPERATIONAL_COUNTER_DATASETS.find(candidate=>candidate.id===id);if(!item)return;
  const card=document.createElement('article');card.className='metric-chip';card.dataset.metricId=id;card.dataset.sortId=id;card.dataset.counterId=id;
  const drag=document.createElement('button');drag.className='metric-drag-handle';drag.type='button';drag.textContent='⠿';drag.title='Drag to reorder';drag.setAttribute('aria-label','Drag '+item.label+' counter');
  const main=document.createElement('div');main.className='counter-main';const label=document.createElement('span');label.textContent=item.label.toUpperCase();const value=document.createElement('b');value.dataset.counterValue=id;value.textContent='—';const foot=document.createElement('small');foot.dataset.counterFoot=id;foot.textContent='Waiting for data';main.append(label,value,foot);
  const actions=document.createElement('div');actions.className='counter-actions';const edit=document.createElement('button');edit.type='button';edit.textContent='EDIT';edit.setAttribute('aria-label','Edit '+item.label);edit.addEventListener('click',()=>openOperationalCounterEditor(index));const remove=document.createElement('button');remove.type='button';remove.textContent='×';remove.title='Remove counter';remove.setAttribute('aria-label','Remove '+item.label);remove.addEventListener('click',()=>{operationalCounterConfig.splice(index,1);saveOperationalCounterConfig();renderOperationalCounters();});actions.append(edit,remove);card.append(drag,main,actions);host.append(card);
 });
 const add=$('operational-counter-add');if(add)add.disabled=config.length>=16;
 void refreshOperationalCounters(true);
}
function openOperationalCounterEditor(index=null){operationalCounterEditIndex=index;const panel=$('operational-counter-editor'),title=$('operational-counter-editor-title'),search=$('operational-counter-search');if(!panel||!search)return;panel.hidden=false;if(title)title.textContent=index===null?'ADD OPERATIONAL COUNTER':'CHANGE COUNTER DATASET';search.value='';renderOperationalCounterOptions();search.focus();}
function renderOperationalCounterOptions(){
 const host=$('operational-counter-options'),search=$('operational-counter-search');if(!host||!search)return;host.replaceChildren();const query=search.value.trim().toLowerCase(),config=operationalCounterConfigLoad();
 const options=OPERATIONAL_COUNTER_DATASETS.filter(item=>(operationalCounterEditIndex!==null||!config.includes(item.id))&&(!query||(item.label+' '+item.group+' '+item.id).toLowerCase().includes(query)));
 if(!options.length){const empty=document.createElement('div');empty.className='small-status';empty.textContent='No matching datasets.';host.append(empty);return;}
 for(const item of options){const button=document.createElement('button');button.type='button';button.className='counter-option';button.setAttribute('role','option');const label=document.createElement('b');label.textContent=item.label;const group=document.createElement('small');group.textContent=item.group;button.append(label,group);button.addEventListener('click',()=>{if(operationalCounterEditIndex===null)operationalCounterConfig.push(item.id);else operationalCounterConfig[operationalCounterEditIndex]=item.id;saveOperationalCounterConfig();$('operational-counter-editor').hidden=true;renderOperationalCounters();});host.append(button);}
}
function setOperationalCounterValue(id,value,foot,title=''){document.querySelectorAll('[data-counter-value]').forEach(node=>{if(node.dataset.counterValue===id)node.textContent=value;});document.querySelectorAll('[data-counter-foot]').forEach(node=>{if(node.dataset.counterFoot===id){node.textContent=foot||'';node.title=title||foot||'';}});}
function compactOperationalValue(value,unit){const n=Number(value);if(!Number.isFinite(n))return'Unavailable';return new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2}).format(n)+' '+unit;}
async function refreshOperationalCounters(force=false){
 if(operationalCounterRefreshPromise){return force?operationalCounterRefreshPromise.then(()=>refreshOperationalCounters(true)):operationalCounterRefreshPromise;}
 if(!force&&Date.now()-operationalCounterLastRefresh<5000)return;
 operationalCounterLastRefresh=Date.now();
 operationalCounterRefreshPromise=(async()=>{
  const ids=operationalCounterConfigLoad(),needed=new Set(ids),hasEnergy=[...needed].some(id=>OPERATIONAL_COUNTER_DATASETS.find(item=>item.id===id)?.kind==='energy'),hasLayer=[...needed].some(id=>id.startsWith('layer:'));
  let energy=null,cache=null;
  if(hasEnergy){try{energy=await getJSON('/api/operational-counters/energy');}catch(error){energy={items:{},errors:{energy:error.message}};}}
  if(hasLayer){try{cache=(await getJSON('/api/global-data/status')).cache;}catch{}}
  for(const id of ids){const item=OPERATIONAL_COUNTER_DATASETS.find(candidate=>candidate.id===id);if(!item)continue;
   try{
    if(item.kind==='conflict'){const rows=state.feeds['conflict-event']||[];setOperationalCounterValue(id,fmt(rows.length),state.loaded.conflicts?'UCDP candidate records':'Conflict dataset loading');}
    else if(item.kind==='naval'){if(!navalCatalogueCache)await loadNavalCatalogue();const n=navalCatalogueCache?.vessels?.length;setOperationalCounterValue(id,n===undefined?'Unavailable':fmt(n),'Catalogue records · not live vessel positions');}
    else if(item.kind==='stations'){if(!state.loaded.satellites)await loadSpaceStations();const n=(state.feeds.satellite||[]).filter(x=>classifyOrbitalObject(x)==='stations').length;setOperationalCounterValue(id,fmt(n),'CelesTrak station catalogue · orbital elements');}
    else if(item.kind==='satellites'){if(!state.loaded.satelliteVisual){setOperationalCounterValue(id,'Not loaded','Satellite catalogues are loaded when the Orbital Objects layer is requested.');}else{const n=(state.feeds.satellite||[]).filter(x=>classifyOrbitalObject(x)!=='stations').length;setOperationalCounterValue(id,fmt(n),'Loaded satellite catalogues · groups may be partial');}}
    else if(item.kind==='energy'){const key=id.replace(/-/g,'_'),data=energy?.items?.[key],reason=energy?.errors?.[key]||(id.includes('generation')?energy?.errors?.generation:'')||energy?.errors?.energy;setOperationalCounterValue(id,data?compactOperationalValue(data.value,data.unit):'Unavailable',data?'Global annual observation · '+data.year:reason||'No verified source value is currently available',data?.source_note||data?.source||'');}
    else if(item.kind==='feed'){const key={earthquakes:'earthquake','natural-events':'natural-event','weather-alerts':'weather-alert',aircraft:'aircraft'}[id],rows=state.feeds[key]||[];setOperationalCounterValue(id,state.loaded[key]===false?'Loading':fmt(rows.length),rows.length?'Loaded records · '+key:'No loaded records or source unavailable');}
    else if(item.kind==='orbital-all'){setOperationalCounterValue(id,fmt((state.feeds.satellite||[]).length),state.loaded.satelliteVisual?'Loaded orbital objects':'Orbital catalogues not loaded');}
    else if(item.kind==='layer'){const n=cache?.records_by_layer?.[item.layer];setOperationalCounterValue(id,n===undefined?'Not cached':fmt(n),'Local cached records only · '+item.layer+' · does not imply global source completeness');}
    else if(item.kind==='wdi'){const data=state.worldMetrics?.WLD?.metrics?.find(metric=>metric.id===item.code);setOperationalCounterValue(id,data?.latest?fmt(data.latest.value)+' '+(data.unit||''):'Not loaded',data?.latest?'World Bank / registered Statistics series · '+data.latest.year:'Open Statistics and load World data to populate this counter');}
   }catch(error){setOperationalCounterValue(id,'Unavailable',String(error?.message||error));}
  }
 })().finally(()=>{operationalCounterRefreshPromise=null;});
 return operationalCounterRefreshPromise;
}
function initOperationalCounterManager(){
 const host=$('dashboard-metrics');if(!host||host.dataset.counterManagerBound==='1')return;host.dataset.counterManagerBound='1';
 $('operational-counter-add')?.addEventListener('click',()=>openOperationalCounterEditor(null));
 $('operational-counter-cancel')?.addEventListener('click',()=>{$('operational-counter-editor').hidden=true;});
 $('operational-counter-search')?.addEventListener('input',renderOperationalCounterOptions);
 renderOperationalCounters();
}
function initMapControlsCollapse(){
 const panel=document.querySelector('.map-controls-panel'),button=$('map-controls-collapse');if(!panel||!button||button.dataset.bound==='1')return;
 button.dataset.bound='1';
 const apply=collapsed=>{panel.classList.toggle('is-collapsed',collapsed);button.setAttribute('aria-expanded',String(!collapsed));button.setAttribute('aria-label',collapsed?'Expand map configuration':'Collapse map configuration');button.title=collapsed?'Expand map configuration':'Collapse map configuration';LOCAL.setItem('context.mapControlsCollapsed',String(collapsed));requestAnimationFrame(()=>{try{state.map.instance?.resize();}catch{}});};
 apply(LOCAL.getItem('context.mapControlsCollapsed')==='true');
 button.addEventListener('click',()=>apply(!panel.classList.contains('is-collapsed')));
}
initMapControlsCollapse();
initOperationalCounterManager();
initAircraftBudgetIndicator();
