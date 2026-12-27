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
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.9.0")
        self.assertIn("<title>Context 0.9.0 — OSINT</title>", self.html)
        self.assertIn('"version": "0.9.0"', self.server)
        self.assertTrue((APP / "assets" / "context-map-icons.png").is_file())

    def test_approved_icon_artwork_and_icon_only_individual_markers(self):
        self.assertIn("image.src='/assets/context-map-icons.png'", self.js)
        self.assertIn("APPROVED_MAP_ICON_INDEX", self.js)
        self.assertIn("map-legend-approved-icon", self.js)
        self.assertIn("map-legend-approved-icon", (APP / "styles.css").read_text(encoding="utf-8"))
        for icon in ("commercial","private","military","unknown","satellite","space-station","conflict","earthquake","wildfire","volcano","flood","natural-event","weather"):
            self.assertIn("ctx-approved-" + icon, self.js)
        self.assertIn("'circle-radius':0,'circle-opacity':0,'circle-stroke-width':0", self.js)

    def test_clusters_are_category_specific_transparent_and_counted(self):
        for source in ("context-event-cluster-earthquake","context-event-cluster-conflict","context-event-cluster-weather","context-event-cluster-wildfire","context-event-cluster-volcano","context-event-cluster-flood","context-asset-cluster-commercial","context-asset-cluster-private","context-asset-cluster-military","context-asset-cluster-unknown","context-asset-cluster-spacecraft","context-asset-cluster-communications","context-asset-cluster-weather","context-asset-cluster-navigation","context-asset-cluster-science","context-asset-cluster-military-space","context-asset-cluster-other","context-asset-cluster-station"):
            self.assertIn(source, self.js)
        self.assertIn("'circle-opacity':0", self.js)
        self.assertIn("'circle-stroke-color':group.color", self.js)
        self.assertIn("'text-field':['to-string',['get','point_count']]", self.js)
        self.assertIn("mapClusterGroupKey", self.js)
        self.assertIn("cluster:false", self.js)

    def test_aircraft_query_is_viewport_derived_and_controls_moved(self):
        self.assertIn("getBounds?.()", self.js)
        self.assertIn("buildAircraftViewportPlan", self.js)
        self.assertIn("areas:plan.map(point=>point.key)", self.js)
        self.assertIn("retainedByKey", self.js)
        self.assertIn("now-seen<=180000", self.js)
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
        self.assertIn("matrix='GoogleMapsCompatible_Level9'", self.js)
        self.assertIn("BlueMarble_NextGeneration", self.js)
        self.assertIn("GoogleMapsCompatible_Level8", self.js)
        self.assertIn("${matrix}/{z}/{y}/{x}.${format}", self.js)
        self.assertIn("GoogleMapsCompatible_Level9", self.js)
        self.assertIn("expected JPEG resource", self.js)

    def test_3d_buildings_removed_but_globe_retained(self):
        orientation = self.html[self.html.index('id="map-orientation"'):self.html.index('id="map-overlay"')]
        self.assertIn('value="default">Flat</option>', orientation)
        self.assertIn('value="globe"', orientation)
        self.assertNotIn('value="buildings"', orientation)

    def test_language_handler_and_station_navigation(self):
        self.assertIn("function changeMapLanguage(language)", self.js)
        self.assertIn("scrollIntoView({behavior:'smooth',block:'center'})", self.js)


    def test_072_dashboard_defaults_to_wider_left_aligned_controls(self):
        self.assertIn("return ['map','map-controls','sync','operational-tools','event-reports']", self.js)
        self.assertIn("const defaultSpans={map:7,'map-controls':5", self.js)
        self.assertIn("function defaultDashboardSpans(){return {map:7,'map-controls':5", self.js)
        self.assertIn("clamp(Math.round(resize.span+dx/resize.cell),7,11)", self.js)
        self.assertIn("clamp(Math.round(resize.span+dx/resize.cell),1,5)", self.js)
        styles = (APP / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".dashboard-map-widget{display:flex;flex-direction:column;height:var(--widget-height,80vh);min-height:80vh", styles)
        self.assertIn(".map-controls-panel{min-height:0;height:var(--widget-height,auto);align-self:stretch", styles)
        self.assertIn("counterpart.style.setProperty('--widget-height'", self.js)
        self.assertIn("grid-auto-flow:row dense", styles)
        self.assertIn(".map-top-controls{align-items:flex-start;left:12px;right:auto", styles)
        self.assertIn(".map-controls-panel #map-control-popover{width:100%", styles)

    def test_072_aircraft_viewport_plan_is_zoom_aware_and_bounded(self):
        self.assertIn("z<2.8?3:z<5?2:1", self.js)
        self.assertIn("radius:250", self.js)
        self.assertIn("slice(0,15000)", self.js)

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
