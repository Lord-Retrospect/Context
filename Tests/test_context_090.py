from pathlib import Path
import unittest
import struct
import zlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/"Source"/"App"
class Context090Acceptance(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.js=(APP/"app.js").read_text(encoding="utf-8")
  cls.html=(APP/"index.html").read_text(encoding="utf-8")
  cls.css=(APP/"styles.css").read_text(encoding="utf-8")
  cls.server=(APP/"server.py").read_text(encoding="utf-8")
 def test_version_and_infrastructure(self):
  self.assertEqual((APP/"VERSION.txt").read_text().strip(),"0.9.1")
  self.assertIn("const MVP_INFRASTRUCTURE_ENABLED=true",self.js)
  self.assertIn("filter:['in',['geometry-type'],['literal',['Point','MultiPoint']]]",self.js)
  self.assertIn("filter:['in',['geometry-type'],['literal',['LineString','MultiLineString']]]",self.js)
  self.assertIn("filter:['in',['geometry-type'],['literal',['Polygon','MultiPolygon']]]",self.js)
  self.assertNotIn("filter:['in',['geometry-type'],'Point','MultiPoint']",self.js)
  self.assertIn("icon:key,checked:!!state.layerEnabled[key]",self.js)
  self.assertIn("[...INFRA_KEYS].filter(k=>state.layerEnabled[k]).length",self.js)
  self.assertIn("1,.72,3,.88,6,1.08,10,1.32,15,1.55",self.js)
  self.assertIn("1,.68,4,.82,8,.96,12,1.10,16,1.22",self.js)
  self.assertIn("(spriteIndex%5)*30",self.js)
  self.assertIn("backgroundSize='30px 30px'",self.js)
  self.assertIn("grid-template-columns:minmax(0,1fr)",self.css)
  self.assertIn("overflow-x:hidden",self.css)
  self.assertIn("runInfrastructurePrefetch(selectedInfra)",self.js)
  self.assertNotIn("Infrastructure remains excluded.",self.js)
  self.assertIn('path == "/api/infrastructure"',self.server)
  keys=["ports-airports","ports-seaports","ports-border-crossings","energy-wind","energy-solar","energy-hydro","energy-bioenergy","energy-geothermal","energy-marine","energy-oil","energy-gas","energy-coal","energy-nuclear","energy-pipelines","energy-refineries","energy-substations","energy-lng-terminals","energy-storage-facilities","comms-data-centres","comms-telecom-towers","comms-submarine-cables","comms-cable-landing-stations","comms-internet-exchanges"]
  for key in keys:self.assertIn('"'+key+'"',self.server)
 def test_infrastructure_091_routes_clustering_and_metadata(self):
  self.assertIn('function infrastructureLineColorExpression',self.js)
  self.assertIn("if(key==='comms-submarine-cables')return '#c8a64b'",self.js)
  self.assertIn("'#36bd73'",self.js)
  self.assertIn("'#ed9b42'",self.js)
  self.assertIn('cluster:true,clusterRadius:54,clusterMaxZoom:8',self.js)
  self.assertIn('getClusterExpansionZoom',self.js)
  self.assertIn('function bindInfrastructureClicks()',self.js)
  self.assertIn('Feedstock source',self.js)
  self.assertIn('Connects',self.js)
  self.assertIn('"submarine"="yes"',self.server)
  self.assertIn('"telecom"="internet_exchange"',self.server)
  self.assertIn('"industrial"="port"',self.server)
  self.assertIn('"content"~"."',self.server)
  self.assertNotIn('"telecom"="exchange"',self.server)
 def test_events_and_conflicts(self):
  self.assertIn('id="events-unified-stream"',self.html)
  for key in ["events-category-filter","events-time-filter","conflict-group-mode"]:self.assertIn('id="'+key+'"',self.html)
  for fn in ["renderEventsWorkspace","renderConflictRecords","trackNewConflictRecords","eventRecordTime"]:self.assertIn("function "+fn,self.js)
  self.assertIn("raw<1e12?raw*1000:raw",self.js)
  self.assertIn("conflict-location-filter",self.html)
  self.assertIn("conflict-type-filter",self.html)
  self.assertIn("conflict-time-filter",self.html)
  self.assertIn('option value="floods"',self.html)
  self.assertIn('option value="temperature-hot"',self.html)
  self.assertIn('option value="temperature-cold"',self.html)
 def test_layout_and_preservation(self):
  self.assertIn("applyMapLanguageWhenReady",self.js)
  self.assertIn("context-logo-outline.png",self.html)
  logo=APP/"assets"/"context-logo-outline.png"
  self.assertTrue(logo.is_file())
  with Image.open(logo) as rendered:
   self.assertEqual(rendered.format,"PNG")
   self.assertGreater(rendered.width,0);self.assertGreater(rendered.height,0)
   self.assertEqual(rendered.mode,"RGBA")
   self.assertLess(sum(1 for alpha in rendered.getchannel("A").getdata() if alpha==0),rendered.width*rendered.height)
   self.assertGreater(sum(1 for alpha in rendered.getchannel("A").getdata() if alpha==0),0)
  self.assertTrue((APP/"assets"/"brand-palette.css").is_file())
  palette=(APP/"assets"/"brand-palette.css").read_text(encoding="utf-8")
  self.assertIn("--brand-black:",palette)
  self.assertIn("--bg:",palette)
  self.assertIn("assets/brand-palette.css",self.html)
  self.assertIn("width:76px;height:76px",self.css)
  self.assertIn("width:68px;height:68px",self.css)
  self.assertIn("function applyMapLanguageWhenReady",self.js)
  self.assertIn("setTimeout(apply,50)",self.js)
  self.assertIn("applyMapLanguageWhenReady(m)",self.js)
  atlas=(APP/"assets"/"context-map-icons.png").read_bytes()
  self.assertEqual(atlas[:8],b"\x89PNG\r\n\x1a\n")
  self.assertEqual(struct.unpack(">II",atlas[16:24]),(120,288))
  offset=8;idat=bytearray()
  while offset<len(atlas):
   length=struct.unpack(">I",atlas[offset:offset+4])[0];kind=atlas[offset+4:offset+8];chunk=atlas[offset+8:offset+8+length];crc=struct.unpack(">I",atlas[offset+8+length:offset+12+length])[0]
   self.assertEqual(zlib.crc32(kind+chunk)&0xffffffff,crc)
   if kind==b"IDAT":idat.extend(chunk)
   offset+=12+length
   if kind==b"IEND":break
  self.assertGreater(len(zlib.decompress(bytes(idat))),0)
  self.assertIn("setupMapTabs();",self.js)
  self.assertIn("energy-storage-facilities",self.js)
  self.assertIn("ports-airports",self.js)
  self.assertIn("comms-data-centres",self.js)
  self.assertIn(".maplibregl-popup-content{background:#0d110c!important",self.css)
  self.assertIn("safe per-run limit is 48",self.js)
  self.assertIn("head.querySelectorAll('.panel-drag-handle,.widget-drag-handle,.subwidget-drag-handle')",self.js)
  self.assertIn("dashboard-widget[data-widget-id=\"map-controls\"]",self.css)
  self.assertNotIn("indexedDB.deleteDatabase",self.js)
  self.assertNotIn("localStorage.clear(",self.js)
if __name__=="__main__":unittest.main()
