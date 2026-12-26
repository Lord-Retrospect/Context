from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class Context071CorrectiveBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")

    def test_release_identity_and_approved_asset(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.7.1")
        self.assertIn("<title>Context 0.7.1 — OSINT</title>", self.html)
        self.assertIn('"version": "0.7.1"', self.server)
        self.assertTrue((APP / "assets" / "context-map-icons.png").is_file())

    def test_approved_icon_artwork_and_icon_only_individual_markers(self):
        self.assertIn("image.src='/assets/context-map-icons.png'", self.js)
        self.assertIn("APPROVED_MAP_ICON_INDEX", self.js)
        self.assertIn("map-legend-approved-icon", self.js)
        self.assertIn("map-legend-approved-icon", (APP / "styles.css").read_text(encoding="utf-8"))
        for icon in ("commercial","private","military","unknown","satellite","space-station","conflict","earthquake","wildfire","volcano","flood","natural-event","weather"):
            self.assertIn("ctx-approved-" + icon, self.js)
        self.assertIn("'circle-radius':0,'circle-opacity':0,'circle-stroke-width':0", self.js)

    def test_clusters_show_approved_icon_and_count(self):
        self.assertIn("context-event-cluster-icon", self.js)
        self.assertIn("context-asset-cluster-icon", self.js)
        self.assertIn("ctx-approved-mixed-events", self.js)
        self.assertIn("ctx-approved-mixed-assets", self.js)
        self.assertIn("'text-field':['to-string',['get','point_count']]", self.js)

    def test_aircraft_query_is_viewport_derived_and_controls_moved(self):
        self.assertIn("getBounds?.()", self.js)
        self.assertIn("Math.max(25,Math.ceil", self.js)
        self.assertNotIn('id="aircraft-query-radius"', self.html)
        self.assertNotIn('id="load-aircraft"', self.html)
        self.assertIn('id="refresh-aircraft-data"', self.html)
        self.assertIn('id="aircraft-map-render-status"', self.html)
        self.assertIn("aircraftPlotted", self.js)
        self.assertIn("aircraftReturned", self.js)
        data = self.html[self.html.index('id="view-sources"'):]
        self.assertIn('id="aircraft-results-panel"', data)

    def test_aircraft_and_orbital_catalogues_are_on_data_page(self):
        data = self.html[self.html.index('id="view-sources"'):]
        for name in ("aircraft-data-panel","orbital-data-panel","aircraft-live-status","aircraft-map-render-status","aircraft-list","satellite-list","refresh-orbital-data"):
            self.assertIn(name, data)
        overview = self.html[self.html.index('id="view-overview"'):self.html.index('id="view-statistics"')]
        self.assertNotIn("aircraft-results-panel", overview)
        self.assertNotIn("satellite-results-panel", overview)

    def test_map_feature_rendering_does_not_wait_for_all_tiles(self):
        start = self.js.index("function renderMapMarkers()")
        end = self.js.index("function renderMapLegend()", start)
        renderer = self.js[start:end]
        self.assertIn("mapStyleReady(state.map.instance)", renderer)
        self.assertNotIn("isStyleLoaded()", renderer)

    def test_satellite_basemap_and_overlay_choices_are_separate(self):
        styles = self.html[self.html.index('id="map-style"'):self.html.index('id="map-orientation"')]
        overlays = self.html[self.html.index('id="map-overlay"'):self.html.index('id="map-language"')]
        self.assertIn('value="satellite"', styles)
        self.assertNotIn('value="satellite"', overlays)
        self.assertIn("state.map.satellite=style==='satellite'", self.js)
        self.assertIn("m.setStyle(MAP_STYLES[baseStyle],{diff:true})", self.js)

    def test_3d_buildings_removed_but_globe_retained(self):
        orientation = self.html[self.html.index('id="map-orientation"'):self.html.index('id="map-overlay"')]
        self.assertIn('value="default"', orientation)
        self.assertIn('value="globe"', orientation)
        self.assertNotIn('value="buildings"', orientation)

    def test_language_handler_and_station_navigation(self):
        self.assertIn("function changeMapLanguage(language)", self.js)
        self.assertIn("scrollIntoView({behavior:'smooth',block:'center'})", self.js)

    def test_deferred_infrastructure_cache_is_preserved(self):
        preserve = self.js[self.js.index("async function preserveDeferredInfrastructureCache()"):self.js.index("async function restoreInfrastructureCache()")]
        self.assertNotIn(".delete(", preserve)
        self.assertNotIn("indexedDB", preserve)
        self.assertNotIn("LOCAL.removeItem", preserve)
        self.assertIn("context.0.7.1.infrastructure-cache-preserved", preserve)

    def test_cache_database_is_not_deleted_or_reset(self):
        self.assertIn("context-local-cache-v1", self.js)
        self.assertIn("CACHE_STORE='datasets'", self.js)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)
        self.assertNotIn("localStorage.clear(", self.js)
        self.assertIn('PORT = int(os.environ.get("CONTEXT_PORT", "8787"))', self.server)

if __name__ == "__main__":
    unittest.main()
