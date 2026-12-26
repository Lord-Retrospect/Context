from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1];APP=ROOT/"Source"/"App"
class Context084Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.js=(APP/"app.js").read_text(encoding="utf-8");cls.html=(APP/"index.html").read_text(encoding="utf-8");cls.server=(APP/"server.py").read_text(encoding="utf-8");cls.css=(APP/"styles.css").read_text(encoding="utf-8")
 def test_identity(self):
  self.assertEqual((APP/"VERSION.txt").read_text(encoding="utf-8").strip(),"0.8.6");self.assertIn("<title>Context 0.8.6 — OSINT</title>",self.html);self.assertIn('"version": "0.8.6"',self.server);self.assertIn("ContextLocal/0.8.6",self.server)
 def test_image_dimensions_and_per_icon_fallback(self):
  self.assertIn("registerSvgMarkerIcon(id,kind,normaliseTerrestrialSvg(TERRESTRIAL_ICON_SVGS[kind]))",self.js);self.assertIn("m.addImage(id,image,{pixelRatio:1})",self.js);self.assertNotIn("if(!m.hasImage('ctx-approved-commercial')){",self.js);self.assertIn("Map marker icon registration failed; using fallback marker",self.js)
 def test_capsule(self):
  self.assertIn("ctx.shadowBlur=4",self.js);self.assertIn("ctx.createLinearGradient(0,-7,0,7)",self.js);self.assertIn("ctx-orbital-spacecraft",self.js)
 def test_nested_parent_controls(self):
  self.assertIn("makeDetails('Terrestrial Events'",self.js);self.assertIn("makeDetails('Aerospace'",self.js);self.assertIn("state.orbitalTypes[k]=value",self.js);self.assertIn("dataset.layerRole",self.js)
  start=self.js.index("function renderLayerControls(){");end=self.js.index("function renderEventTabs()",start);renderer=self.js[start:end]
  self.assertNotIn("SELECT ALL",renderer);self.assertNotIn("DESELECT ALL",renderer)
 def test_native_language_default(self):
  self.assertIn("LOCAL.getItem('context.mapLanguage')||'local'",self.js);self.assertNotIn("if(!LOCAL.getItem('context.mapLanguage'))LOCAL.setItem('context.mapLanguage','en')",self.js)
 def test_coordinate_copy(self):
  self.assertIn("map.on('contextmenu'",self.js);self.assertIn("COPY LONGITUDE, LATITUDE",self.js);self.assertIn("lon.toFixed(6)+', '+lat.toFixed(6)",self.js)
 def test_radius_address_controls(self):
  for e in ('id="radius-address"','id="add-radius-address"','id="clear-radii"'):self.assertIn(e,self.html)
  for e in ('export-coordinates','clear-export-coordinates','export-format','export-selected'):self.assertNotIn('id="'+e+'"',self.html)
  self.assertIn("nominatim.openstreetmap.org/search",self.js)
 def test_celestrak_stale_diagnostics(self):
  self.assertIn("[Context CelesTrak]",self.server);self.assertIn('cache="persistent-stale"',self.server);self.assertIn("retained last successful",self.server)
 def test_no_cache_reset(self):
  self.assertNotIn("indexedDB.deleteDatabase",self.js);self.assertNotIn("localStorage.clear(",self.js);self.assertNotIn("LOCAL.clear(",self.js)
if __name__=="__main__":unittest.main()
