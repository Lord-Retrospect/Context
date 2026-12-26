from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class Context064MapDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")

    def test_all_application_identity_surfaces_are_064(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.8.0")
        self.assertIn("<title>Context 0.8.0 — OSINT</title>", self.html)
        self.assertIn("CONTEXT 0.8.0", self.html)
        self.assertIn("ContextLocal/0.8.0", self.server)
        self.assertIn('"version": "0.8.0"', self.server)
        self.assertIn("title Context 0.8.0 OSINT", (APP / "START.bat").read_text(encoding="utf-8"))

    def test_maplibre_runtime_is_local_not_a_cdn_import(self):
        self.assertIn("import * as maplibregl from './vendor/maplibre-gl.mjs';", self.js)
        self.assertNotIn("unpkg.com/maplibre-gl", self.js)
        self.assertIn('href="vendor/maplibre-gl.css"', self.html)

    def test_satellite_dependency_failure_isolated_from_map_boot(self):
        self.assertIn("const satellitejsReady = import('./vendor/satellite-js.js')", self.js)
        self.assertIn("Satellite propagation module unavailable; map startup will continue.", self.js)
        self.assertIn("window.__contextSatelliteModuleLoaded = true", self.js)
        self.assertIn("await satellitejsReady", self.js)

    def test_local_module_mime_type_is_explicit(self):
        self.assertIn('mimetypes.add_type("text/javascript", ".mjs")', self.server)

    def test_map_cache_reuse_requires_matching_provider_version(self):
        start = self.js.index("async function cacheMapDependency(url)")
        end = self.js.index("\nlet coreSyncProgressState", start)
        fn = self.js[start:end]
        self.assertIn("cached.value.version===policy.version", fn)
        self.assertIn("cached.value.expiresAt>now", fn)
        self.assertIn("provider returned HTML instead of a map resource", fn)
        self.assertIn("expected JSON resource", fn)

    def test_persistent_cache_database_and_store_are_preserved(self):
        self.assertIn("context-local-cache-v1", self.js)
        self.assertIn("CACHE_STORE='datasets'", self.js)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)
        self.assertNotIn("objectStore(CACHE_STORE).clear()", self.js)

    def test_style_and_overlay_cache_preparation_remain_enabled(self):
        self.assertIn("prefetchMapStyleCatalog", self.js)
        self.assertIn("prefetchRasterOverlayTiles", self.js)
        self.assertIn("async function resolveGibsAvailableDate()", self.js)
        self.assertIn("wmts/epsg3857/best/VIIRS_SNPP_CorrectedReflectance_TrueColor", self.js)
        self.assertNotIn("gibs.earthdata.nasa.gov/wms/", self.js)
        self.assertIn("for(let offset=1;offset<=7;offset++)", self.js)
        self.assertIn("nasaDate:day", self.js)
        self.assertNotIn("new Date(Date.now()-86400000).toISOString().slice(0,10)", self.js)
        self.assertIn("prefetchOpenFreeMapArea", self.js)
        self.assertIn("Map resources were NOT synchronised", self.js)
        self.assertIn("coreSyncProgressState.stageIndex=mapReady?9:5", self.js)
        self.assertIn("progress reflects the five completed feed stages", self.js)

    def test_map_resource_protocol_caches_style_dependencies(self):
        self.assertIn("['Style','Source','Tile','Glyphs','SpriteImage','SpriteJSON']", self.js)
        self.assertIn("maplibregl.addProtocol('ctxcache'", self.js)
        self.assertIn("maptile:${remote}", self.js)

if __name__ == "__main__":
    unittest.main()
