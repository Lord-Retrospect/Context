from __future__ import annotations
import json, time, urllib.parse, urllib.request

URL='https://overpass-api.de/api/interpreter'
BBOXES={
 'airports':'nwr["aeroway"~"^(aerodrome|heliport|airstrip)$"](-0.2,32.3,0.2,32.7);',
 'ports':'nwr["industrial"="port"](-4.2,39.5,-3.8,39.9);',
 'border_crossings':'nwr["barrier"="border_control"](0.5,34.0,1.1,34.7);',
 'gas_pipelines':'way["man_made"="pipeline"]["substance"~"^(gas|natural_gas)$"](50.8,6.8,51.4,7.4);',
 'energy_storage':'nwr["man_made"="storage_tank"]["content"~"."](50.8,6.8,51.4,7.4);',
 'submarine_cables':'way["communication"="line"]["submarine"="yes"](-5.0,38.0,-3.5,41.0);',
 'cable_landings':'nwr["telecom"="cable_landing_station"](-5.0,38.0,-3.5,41.0);',
 'internet_exchanges':'nwr["telecom"="internet_exchange"](-1.5,36.6,-1.1,37.0);',
 'data_centres':'nwr["telecom"="data_center"](50.8,6.8,51.4,7.4);'
}
def main():
 query='[out:json][timeout:35];('+''.join(BBOXES.values())+');out body geom;';
 body=urllib.parse.urlencode({'data':query}).encode()
 request=urllib.request.Request(URL,data=body,headers={'User-Agent':'Context-OSINT/0.9.1 source validation','Accept':'application/json','Content-Type':'application/x-www-form-urlencoded'},method='POST')
 started=time.monotonic()
 try:
  with urllib.request.urlopen(request,timeout=45) as response:
   payload=json.loads(response.read().decode('utf-8-sig'))
   if not isinstance(payload,dict) or not isinstance(payload.get('elements'),list): raise RuntimeError('Overpass returned an invalid elements payload')
   elements=payload['elements']; result={name:0 for name in BBOXES}
   for item in elements:
    tags=item.get('tags') or {}; kind=item.get('type')
    if tags.get('aeroway') in {'aerodrome','heliport','airstrip'}: result['airports']+=1
    if tags.get('industrial')=='port' or tags.get('landuse')=='port' or tags.get('harbour'): result['ports']+=1
    if tags.get('barrier')=='border_control': result['border_crossings']+=1
    if tags.get('man_made')=='pipeline' and (tags.get('substance') in {'gas','natural_gas'} or tags.get('content') in {'gas','natural gas'}): result['gas_pipelines']+=1
    if tags.get('man_made')=='storage_tank' and (tags.get('content') or tags.get('substance')): result['energy_storage']+=1
    if kind=='way' and (tags.get('communication')=='line' and (tags.get('submarine')=='yes' or tags.get('location') in {'underwater','undersea'}) or tags.get('seamark:type')=='cable_submarine'): result['submarine_cables']+=1
    if tags.get('telecom')=='cable_landing_station': result['cable_landings']+=1
    if tags.get('telecom')=='internet_exchange': result['internet_exchanges']+=1
    if tags.get('telecom')=='data_center': result['data_centres']+=1
   print(json.dumps({'provider':URL,'http_status':response.status,'elapsed_seconds':round(time.monotonic()-started,2),'returned_elements':len(elements),'layer_counts':result,'empty_layers':[k for k,v in result.items() if not v],'retrieved_at_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())},indent=2))
 except Exception as exc:
  print(json.dumps({'provider':URL,'status':'unavailable','elapsed_seconds':round(time.monotonic()-started,2),'error':str(exc),'retrieved_at_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())},indent=2))
  raise
if __name__=='__main__': main()
