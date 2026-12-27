from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class Context083OrbitalAndDefaultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")
        cls.css = (APP / "styles.css").read_text(encoding="utf-8")

    def test_release_identity(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.8.8")
        self.assertIn("<title>Context 0.8.7 — OSINT</title>", self.html)
        self.assertIn('"version": "0.8.7"', self.server)
        self.assertIn("ContextLocal/0.8.7", self.server)
        self.assertIn("title Context 0.8.7 OSINT", (APP / "START.bat").read_text(encoding="utf-8"))

    def test_requested_fresh_install_defaults_preserve_saved_choices(self):
        self.assertIn("LOCAL.getItem('context.mapStyle')||'liberty'", self.js)
        self.assertIn("LOCAL.getItem('context.mapOverlay')===null?'terrain'", self.js)
        self.assertIn("language:'en'", self.js)
        self.assertIn("LOCAL.getItem('context.mapLanguage')||'en'", self.js)
        self.assertIn('<option value="liberty">Standard</option>', self.html)
        self.assertIn('<option value="default">Flat</option>', self.html)
        self.assertIn('<option value="terrain">Terrain shading</option>', self.html)
        self.assertLess(self.html.index('<option value="en" selected>English</option>'), self.html.index('<option value="local">Native/local name</option>'))

    def test_visible_inspector_and_asset_pin_actions(self):
        self.assertIn('class="map-selection-panel"', self.html)
        self.assertIn('id="map-center-detail"', self.html)
        self.assertNotIn('<span id="map-center-detail"></span>', self.html)
        self.assertIn("function togglePinned(item)", self.js)
        self.assertIn("function toggleTracking(item)", self.js)
        self.assertIn("state.onlyPinned&&['aircraft','satellite'].includes(kind)&&!pinned", self.js)
        self.assertIn("CLEAR ALL PINS", self.js)
        self.assertIn("legacySatellite=saved.satellites!==undefined?!!saved.satellites:true", self.js)
        self.assertIn("position:absolute;right:12px;bottom:12px", self.css)

    def test_aircraft_class_label(self):
        self.assertIn("['private','Private','private']", self.js)
        self.assertNotIn("Private / general", self.js)

    def test_orbital_types_are_classified_separately(self):
        for category in ("stations", "spacecraft", "communications", "weather", "navigation", "science", "military", "other"):
            self.assertIn("'" + category + "'", self.js)
        for name in ("ISS", "TIANGONG", "CREW DRAGON", "SOYUZ", "PROGRESS", "CYGNUS", "STARLINER", "DUPLEX"):
            self.assertIn(name, self.js)
        self.assertIn("function classifyOrbitalObject(item)", self.js)
        self.assertIn("if(kind==='satellite'&&!state.orbitalTypes[classifyOrbitalObject(item)])continue", self.js)

    def test_specialist_catalogues_and_deduplication(self):
        for group in ("visual", "geo", "starlink", "oneweb", "kuiper", "qianfan", "hulianwang", "iridium-next", "gnss", "weather", "resource", "sar", "sarsat", "argos", "planet", "spire", "tdrss", "geodetic", "education", "science", "military", "cubesat"):
            self.assertIn("'" + group + "'", self.js)
            self.assertIn('"' + group + '"', self.server)
        self.assertIn("const priority={stations:100", self.js)
        self.assertIn("starlink:60", self.js)
        self.assertIn("'other-comm':60", self.js)
        self.assertIn("merged.set(key,item)", self.js)

    def test_station_spacecraft_and_satellite_clusters_are_distinct(self):
        for group in ("space-station", "spacecraft", "satellite-communications", "satellite-weather", "satellite-navigation", "satellite-science", "satellite-military", "satellite-other"):
            self.assertIn('"id":"' + group + '"', self.js)
        self.assertIn("ctx-orbital-spacecraft", self.js)
        self.assertIn("ctx-orbital-communications", self.js)
        self.assertIn("ctx-orbital-weather", self.js)
        self.assertIn("ctx-orbital-navigation", self.js)
        self.assertIn("ctx-orbital-science", self.js)
        self.assertIn("ctx-orbital-military", self.js)

    def test_satellite_icons_keep_base_satellite_and_add_small_category_accent(self):
        self.assertIn("m.getImage('ctx-approved-satellite')", self.js)
        self.assertIn("ctx-approved-space-station", self.js)
        self.assertIn("satellite-communications", self.js)
        self.assertIn("ctx-orbital-spacecraft", self.js)

    def test_duplex_description_uses_primary_nasa_source(self):
        self.assertIn("Dual Propulsion Experiment (DUPLEX), a 6U CubeSat", self.js)
        self.assertIn("fiber-fed pulsed plasma", self.js)
        self.assertIn("monofilament vaporization", self.js)
        self.assertIn("nasa.gov/centers-and-facilities/ames/nasas-two-in-one-satellite-propulsion-demo-begins-in-space-test/", self.js)

    def test_station_complex_relationships_and_non_destructive_cache(self):
        self.assertIn("const stationComplex", self.js)
        self.assertIn("Related station catalogue records", self.js)
        self.assertIn("context-local-cache-v1", self.js)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)
        self.assertNotIn("localStorage.clear(", self.js)
        self.assertNotIn("LOCAL.removeItem('context.pinnedAssets'", self.js)

if __name__ == "__main__":
    unittest.main()
