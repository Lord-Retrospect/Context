from pathlib import Path
import unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
APP=ROOT
class Context110Acceptance(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.js=(APP/'app.js').read_text(encoding='utf-8'); cls.server=(APP/'server.py').read_text(encoding='utf-8'); cls.html=(APP/'index.html').read_text(encoding='utf-8')
 def test_version_and_active_layer_catalogue(self):
  self.assertEqual((APP/'VERSION.txt').read_text().strip(),'1.3.1')
  self.assertIn('<title>Context 1.3.1 — OSINT</title>',self.html)
  self.assertIn('const MVP_INFRASTRUCTURE_ENABLED=true',self.js)
  self.assertIn("makeDetails('Ports'",self.js)
  self.assertIn("makeDetails('Energy Infrastructure'",self.js)
  self.assertIn("label:'Data Centres'",self.js)
  self.assertIn("'ports-airports'",self.js)
  self.assertIn("'energy-pipelines'",self.js)
  self.assertNotIn("comms-submarine-cables",self.js)
  self.assertNotIn('refresh-data-cache',self.html)
  self.assertIn('CONTEXT 1.3',self.html)
 def test_category_specific_icons_and_no_generic_fallback(self):
  self.assertIn("'event-severe-storms':'weather'",self.js)
  self.assertIn("'natural-event':null",self.js)
  self.assertIn("if(kind==='natural-event')return null",self.js)
  self.assertIn("if(!mk){window.__contextUnmappedTerrestrialEvents",self.js)
  for key in ['earthquake','wildfire','volcano','flood','event-snow','event-drought','event-tsunami','event-landslide','event-manmade','event-water-colour','event-dust-haze','event-sea-lake-ice','event-temperature-hot','event-temperature-cold']:
   self.assertIn(key,self.js)
 def test_hot_and_cold_are_disjoint_cluster_sources(self):
  self.assertIn('"id":"temperature-hot","source":"context-event-cluster-temperature-hot"',self.js)
  self.assertIn('"id":"temperature-cold","source":"context-event-cluster-temperature-cold"',self.js)
  self.assertIn("iconKind==='event-temperature-hot'?'temperature-hot'",self.js)
  self.assertIn("iconKind==='event-temperature-cold'?'temperature-cold'",self.js)
 def test_orbital_unknown_and_spacecraft_mapping(self):
  self.assertIn("c==='spacecraft'?'spacecraft'",self.js)
  self.assertIn("'spacecraft':'spacecraft'",self.js)
  self.assertIn('"id":"satellite-unknown"',self.js)
  self.assertIn('"id":"spacecraft"',self.js)
 def test_cluster_icon_scale_and_atlas_validation(self):
  self.assertIn("function mapClusterIconSizeExpression()",self.js)
  self.assertIn("'icon-size':mapClusterIconSizeExpression()",self.js)
  self.assertNotIn("'icon-size':['interpolate'",self.js)
  self.assertIn("image.naturalWidth!==640||image.naturalHeight!==1536",self.js)
  self.assertIn("APPROVED_MAP_ICON_NAMES.length!==53",self.js)
  self.assertIn("iconCanvas.width=96;iconCanvas.height=96",self.js)
  self.assertIn("m.addImage(id,{width:96,height:96,data:output.data},{pixelRatio:2})",self.js)
  self.assertIn("const size=48,canvas=document.createElement('canvas')",self.js)
  self.assertIn("'circle-radius':['step',['get','point_count'],32,10,36,50,40,200,44]",self.js)
  self.assertIn("'text-size':['interpolate',['linear'],['zoom'],1,11,10,13,16,15]",self.js)
 def test_replacement_icon_atlas_and_control_mappings(self):
  atlas=APP/'assets'/'context-map-icons.png'
  with Image.open(atlas) as image:
   self.assertEqual(image.size,(640,1536))
   rgba=image.convert('RGBA')
   for i in range(56):
    x=(i%5)*128; y=(i//5)*128
    self.assertIsNotNone(rgba.crop((x,y,x+128,y+128)).getbbox(),f'empty icon cell {i}')
  for name in ['commercial','private','military','cargo','bomber','fighter','drone','special-mission','satellite-navigation','satellite-communications','satellite-military','satellite-science','satellite-weather','satellite-unknown','conflict','event-snow','event-drought','event-tsunami','event-landslide','event-manmade','event-water-colour','event-dust-haze','event-sea-lake-ice','event-temperature-hot','event-temperature-cold','energy-solar','energy-wind','energy-hydro','ports-airports','ports-seaports','ports-border-crossings','comms-data-centres']:
   self.assertIn('"'+name+'"',self.js)
  self.assertIn("(spriteIndex%5)*30",self.js)
  self.assertIn("background-position:-'+(i%5)*18",self.js)
  self.assertNotIn("makeDetails('Aircraft','aircraft'",self.js)
  self.assertIn('id="aircraft-query"',self.html)
  self.assertIn("radiusKm:250*1.852",self.js)
  self.assertIn("makeDetails('Orbital Objects','orbital-objects'",self.js)
  self.assertIn("makeDetails('Satellites','orbital-satellites'",self.js)
 def test_backend_reactivates_infrastructure_and_preserves_cache(self):
  self.assertNotIn('path.startswith("/api/infrastructure")',self.server)
  self.assertIn('if path == "/api/infrastructure":',self.server)
  self.assertIn('def load_infrastructure(',self.server)
  self.assertIn("preserveDeferredInfrastructureCache",self.js)
 def test_aircraft_role_corrections(self):
  self.assertIn("'F5E'",self.js)
  self.assertIn("'KC135'",self.js)
  self.assertIn("return'aircraftUnknown'",self.js)
  self.assertIn("return'Aerial refuelling tanker'",self.js)
 def test_1111_composite_clusters_and_complete_cluster_records(self):
  self.assertIn("EVENT_COMPOSITE_GROUPS",self.js)
  self.assertIn("context-event-cluster-composite",self.js)
  self.assertIn("context-asset-cluster-orbital-composite",self.js)
  self.assertIn("clusterProperties",self.js)
  self.assertIn("icon:approvedIconId(iconKind)",self.js)
  self.assertIn("getClusterLeaves(id,limit,offset)",self.js)
  self.assertIn("items.map((item,index)=>",self.js)
 def test_1111_cache_indexing_and_provenance(self):
  self.assertIn("indexedDB.open(CACHE_DB,2)",self.js)
  self.assertIn("byLayer",self.js)
  self.assertIn("byTypeValues",self.js)
  self.assertIn("geoIndex.minLat",self.js)
  self.assertIn("source_ids:sources",self.js)
  self.assertIn("provenance:uniqueProvenance",self.js)
 def test_1111_infrastructure_markers_and_selection(self):
  self.assertIn("'circle-opacity':0,'circle-stroke-color':ringColor",self.js)
  self.assertIn("cluster-icon",self.js)
  self.assertIn("'cluster-count','cluster-icon'",self.js)
  self.assertIn("infrastructure records",self.js)
  self.assertIn("m.on('mouseenter',id",self.js)
  self.assertIn("1,.72,3,.88,6,1.08,10,1.32,15,1.55",self.js)
 def test_1111_aircraft_registration_only(self):
  self.assertIn("def load_aircraft_registration(registration: str)",self.server)
  self.assertIn("AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT = 400",self.server)
  self.assertIn("CREATE TABLE IF NOT EXISTS aircraft_provider_requests",self.server)
  self.assertIn("CREATE TABLE IF NOT EXISTS aircraft_provider_state",self.server)
  self.assertIn("function readAircraftRequestBudget(now=Date.now())",self.js)
  self.assertIn("now-86400000",self.js)
  self.assertNotIn("Math.floor(now/86400000)",self.js)
  self.assertIn("https://api.adsb.lol/v2/reg/{registration}",self.server)
  self.assertIn('if path == "/api/aircraft/registration":',self.server)
  self.assertIn("/api/aircraft/registration?registration=",self.js)
  self.assertNotIn("includeCivil:true",self.js)
  self.assertIn("discarded_civilian_count",self.js)
  self.assertIn("do not disk-cache raw civilian observations",self.server)
 def test_1111_diagnostics_splash_and_chart_axis(self):
  self.assertIn('id="data-diagnostics-panel"',self.html)
  self.assertIn('id="toggle-data-diagnostics"',self.html)
  self.assertIn('id="context-splash"',self.html)
  self.assertIn('/api/diagnostics/logs',self.server)
  self.assertIn('/api/diagnostics/client',self.server)
  self.assertIn('transform="rotate(-90 22',self.js)
  self.assertIn('CORE-ENABLED LAYERS IN SYNC NOW',self.html)
 def test_currency_chart_bottom_spacing(self):
  self.assertIn('const w=1100,h=430',self.js)
  self.assertIn('bottom=165',self.js)
  self.assertIn('top+plotH+bottom-12',self.js)
  self.assertIn('TIME</text>',self.js)
if __name__=='__main__': unittest.main()
