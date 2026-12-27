from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/"Source"/"App"
class Context089Acceptance(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.js=(APP/"app.js").read_text(encoding="utf-8")
  cls.html=(APP/"index.html").read_text(encoding="utf-8")
  cls.css=(APP/"styles.css").read_text(encoding="utf-8")
  cls.server=(APP/"server.py").read_text(encoding="utf-8")
 def test_version_and_infrastructure(self):
  self.assertEqual((APP/"VERSION.txt").read_text().strip(),"0.8.9")
  self.assertIn("const MVP_INFRASTRUCTURE_ENABLED=true",self.js)
  self.assertIn("runInfrastructurePrefetch(selectedInfra)",self.js)
  self.assertNotIn("Infrastructure remains excluded.",self.js)
  self.assertIn('path == "/api/infrastructure"',self.server)
  keys=["ports-airports","ports-seaports","ports-border-crossings","energy-wind","energy-solar","energy-hydro","energy-bioenergy","energy-geothermal","energy-marine","energy-oil","energy-gas","energy-coal","energy-nuclear","energy-pipelines","energy-refineries","energy-substations","energy-lng-terminals","energy-storage-facilities","comms-data-centres","comms-telecom-towers","comms-submarine-cables","comms-cable-landing-stations","comms-internet-exchanges"]
  for key in keys:self.assertIn('"'+key+'"',self.server)
 def test_events_and_conflicts(self):
  self.assertIn('id="events-unified-stream"',self.html)
  for key in ["events-category-filter","events-time-filter","conflict-group-mode"]:self.assertIn('id="'+key+'"',self.html)
  for fn in ["renderEventsWorkspace","renderConflictRecords","trackNewConflictRecords","eventRecordTime"]:self.assertIn("function "+fn,self.js)
  self.assertIn("raw<1e12?raw*1000:raw",self.js)
  self.assertIn("conflict-location-filter",self.html)
  self.assertIn("conflict-type-filter",self.html)
  self.assertIn("conflict-time-filter",self.html)
  self.assertIn('option value="floods"',self.html)
 def test_layout_and_preservation(self):
  self.assertIn("applyMapLanguageWhenReady",self.js)
  self.assertIn("context-logo-new.webp",self.html)
  self.assertIn("context-logo-favicon.png",self.html)
  self.assertIn(".maplibregl-popup-content{background:#0d110c!important",self.css)
  self.assertIn("head.querySelectorAll('.panel-drag-handle,.widget-drag-handle,.subwidget-drag-handle')",self.js)
  self.assertIn("dashboard-widget[data-widget-id=\"map-controls\"]",self.css)
  self.assertNotIn("indexedDB.deleteDatabase",self.js)
  self.assertNotIn("localStorage.clear(",self.js)
if __name__=="__main__":unittest.main()
