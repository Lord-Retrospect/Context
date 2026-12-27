from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class Context070MapControlAndLayerTests(unittest.TestCase):
    # Regression coverage for the first 0.7.x iteration.
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")

    def test_release_identity(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.9.0")
        self.assertIn("<title>Context 0.9.0 — OSINT</title>", self.html)
        self.assertIn('"version": "0.9.0"', self.server)

    def test_style_orientation_and_overlay_are_separate_single_choice_controls(self):
        self.assertIn('id="map-style"', self.html)
        self.assertIn('id="map-orientation"', self.html)
        self.assertIn('id="map-overlay"', self.html)
        self.assertIn("function setMapStyle(style)", self.js)
        self.assertIn("function setMapViewMode(mode)", self.js)
        self.assertIn("function setMapOverlay(overlay)", self.js)
        self.assertIn("state.map.satellite=state.map.style==='satellite'", self.js)
        self.assertIn("state.map.terrain=overlay==='terrain'", self.js)
        self.assertIn("state.map.bathymetry=overlay==='bathymetry'", self.js)
        self.assertNotIn('id="toggle-globe"', self.html)
        self.assertNotIn('id="toggle-terrain"', self.html)

    def test_terrain_shading_does_not_enable_3d_terrain_geometry(self):
        start = self.js.index("function addRasterOverlays(){")
        end = self.js.index("function applyMapLanguage()", start)
        overlay_fn = self.js[start:end]
        self.assertIn("type:'hillshade'", overlay_fn)
        self.assertNotIn("m.setTerrain({", overlay_fn)
        self.assertIn("m.setTerrain(null)", overlay_fn)

    def test_old_3d_and_topographic_style_values_are_migrated(self):
        self.assertIn("legacyStyle==='3d'", self.js)
        self.assertIn("legacyStyle==='topographic'", self.js)
        self.assertIn("state.map.viewMode='default'", self.js)
        self.assertIn("state.map.style='bright'", self.js)

    def test_event_individual_markers_are_visible_and_clickable_after_cluster_zoom(self):
        self.assertIn("clusterMaxZoom:group.kind==='aircraft'||group.kind==='satellite'?7:6", self.js)
        self.assertIn("'icon-size':['interpolate',['linear'],['zoom'],1,.68,4,.82,8,.96,12,1.10,16,1.22]", self.js)
        self.assertIn("'icon-allow-overlap':true,'icon-ignore-placement':true", self.js)
        self.assertIn("group.source+'-count'", self.js)
        self.assertIn("context-asset-cluster-commercial", self.js)
        self.assertIn("data-cluster-index", self.js)
        self.assertIn("const processLeaves = leaves =>", self.js)
        self.assertIn("result.then(processLeaves)", self.js)
        self.assertGreaterEqual(self.js.count("'icon-allow-overlap':true,'icon-ignore-placement':true"), 2)

    def test_satellite_propagation_is_locally_bundled(self):
        self.assertIn("import('./vendor/satellite-js.js')", self.js)
        self.assertNotIn("cdn.jsdelivr.net/npm/satellite.js", self.js)
        self.assertIn("window.__contextSatelliteModuleLoaded = true", self.js)

    def test_aircraft_refresh_is_area_aware_and_keeps_periodic_updates(self):
        self.assertIn("state.aircraftLastQuery={lat,lon,radius,areas:plan.map(point=>point.key)}", self.js)
        self.assertIn("state.aircraftMoveRefreshTimer=setTimeout", self.js)
        self.assertIn("loadAircraft({silent:true,auto:true,reason:zoomChanged?'map zoom changed':'map area changed'})", self.js)
        self.assertIn("state.aircraftNextRefreshAt=Date.now()", self.js)
        self.assertIn("Date.now()>=(state.aircraftNextRefreshAt||0)", self.js)
        self.assertIn("setInterval(()=>{if(state.layerEnabled.aircraft", self.js)

    def test_persistent_cache_identity_is_preserved(self):
        self.assertIn("context-local-cache-v1", self.js)
        self.assertIn("CACHE_STORE='datasets'", self.js)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)
        self.assertIn('PORT = int(os.environ.get("CONTEXT_PORT", "8787"))', self.server)

if __name__ == "__main__":
    unittest.main()
