from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT if (ROOT / "app.js").exists() else ROOT / "Source" / "App"

class Context086AcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")
        cls.css = (APP / "styles.css").read_text(encoding="utf-8")
        cls.start = (APP / "START.bat").read_text(encoding="utf-8")
        cls.geocoding = (APP / "geocoding.py").read_text(encoding="utf-8")

    def test_release_identity(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "1.3.1")
        self.assertIn("<title>Context 1.3.1 — OSINT</title>", self.html)
        self.assertIn('"version": "1.3.1"', self.server)
        self.assertIn("ContextLocal/1.3", self.server)
        self.assertIn("title Context", self.start)

    def test_global_activity_default_is_dominant_and_preserves_custom_layout(self):
        self.assertNotIn("<h2>Global Activity Map</h2>", self.html)
        self.assertIn("id=\"map-controls-collapse\"", self.html)
        self.assertIn("function initMapControlsCollapse()", self.js)
        self.assertIn(".map-controls-panel.is-collapsed", self.css)
        self.assertIn("function defaultDashboardSpans(){return {map:12,'map-controls':5", self.js)
        self.assertIn("function applyDashboardLayout()", self.js)
        apply = self.js[self.js.index("function applyDashboardLayout()"):self.js.index("function saveDashboardLayout()")]
        self.assertIn("hasSaved", apply)
        self.assertIn("if(!hasSaved||version==='045')LOCAL.setItem('context.dashboardLayoutVersion','046')", apply)
        self.assertNotIn("if(version!=='046')", apply)
        self.assertNotIn("order.splice(0,order.length,...defaultDashboardOrder())", apply)
        self.assertIn("context.dashboardLayoutVersion','046'", apply)
        self.assertIn("window.innerHeight*.8", self.js)
        self.assertIn("clamp(Math.round(resize.span+dx/resize.cell),7,12", self.js)
        self.assertIn("grid-column:span var(--widget-span,10)", self.css)

    def test_radius_interface_has_one_address_action_and_one_clear(self):
        self.assertEqual(self.html.count('id="radius-address"'), 1)
        self.assertIn('placeholder="Paste address"', self.html)
        self.assertEqual(self.html.count('id="add-radius-address"'), 1)
        self.assertEqual(self.html.count('id="clear-radii"'), 1)
        for obsolete in ('export-coordinates', 'clear-export-coordinates', 'export-format', 'export-selected'):
            self.assertNotIn('id="' + obsolete + '"', self.html)
            self.assertNotIn("$('" + obsolete + "')", self.js)
        self.assertIn("/api/geocode/search", self.js)
        self.assertIn("/api/geocode/reverse", self.js)
        self.assertNotIn("https://nominatim.openstreetmap.org", self.js)
        self.assertIn('path == "/api/geocode/search"', self.server)
        self.assertIn('path == "/api/geocode/reverse"', self.server)
        self.assertIn("Context/1.3", self.geocoding)
        self.assertIn("MIN_REQUEST_INTERVAL_SECONDS = 1.0", self.geocoding)
        self.assertIn("CACHE_PATH", self.geocoding)
        self.assertIn("state.circles=[];persistMapSettings();updateCircles()", self.js)

    def test_military_subtypes_have_independent_marker_ids_and_shared_cluster(self):
        atlas = self.js[self.js.index("const APPROVED_MAP_ICON_INDEX="):self.js.index("function registerApprovedMapIcons()")]
        self.assertNotIn("aircraftMilitaryCargo:2", atlas)
        self.assertNotIn("aircraftMilitaryBomber:2", atlas)
        self.assertNotIn("aircraftMilitaryFighter:2", atlas)
        self.assertNotIn("aircraftMilitaryDrone:2", atlas)
        self.assertIn("function approvedIconId(kind)", self.js)
        self.assertIn("const fallback=ensureFallbackMapIcon(color),id=approvedIconId(kind)", self.js)
        self.assertIn('"id":"aircraft-military"', self.js)
        self.assertIn('"icon":"ctx-approved-military"', self.js)
        self.assertIn("['cargo','Cargo / Transport']", self.js)
        self.assertIn("Other / Special Mission", self.js)
        self.assertIn("return'aircraftMilitaryOther';", self.js)

    def test_icon_failures_are_diagnosable_and_fallback_remains(self):
        self.assertIn("function registerSvgMarkerIcon(id,kind,svg)", self.js)
        self.assertIn("function normaliseTerrestrialSvg(svg)", self.js)
        self.assertIn("translate(2 2) scale(.875)", self.js)
        self.assertIn("orbital-canvas-registration", self.js)
        for stage in ("image-load-or-svg-decode", "image-decode", "maplibre-addImage", "map-style-not-ready"):
            self.assertIn(stage, self.js)
        self.assertIn("Individual map icon failed; using fallback marker", self.js)
        self.assertIn("ensureFallbackMapIcon(color)", self.js)
        self.assertIn("asset:'/assets/context-map-icons.png'", self.js)

    def test_terrestrial_event_categories_and_category_clusters(self):
        block = self.js[self.js.index("const TERRESTRIAL_LAYERS="):self.js.index("];", self.js.index("const TERRESTRIAL_LAYERS=")) + 2]
        keys = re.findall(r"\{key:'([^']+)'", block)
        labels = re.findall(r"\{key:'([^']+)',label:'([^']+)'", block)
        self.assertEqual(len(keys), 14)
        self.assertEqual(set(keys), {"snow","floods","drought","manmade","tsunamis","volcanoes","wildfires","landslides","earthquakes","water-color","dust-haze","severe-storms","sea-lake-ice","temperature-extremes"})
        self.assertEqual(dict(labels), {"snow":"Snow","floods":"Floods","drought":"Drought","manmade":"Manmade events","tsunamis":"Tsunamis","volcanoes":"Volcanoes","wildfires":"Wildfires","landslides":"Landslides","earthquakes":"Earthquakes","water-color":"Water Colour anomalies","dust-haze":"Dust and Haze","severe-storms":"Severe Storms","sea-lake-ice":"Sea and Lake Ice","temperature-extremes":"Temperature Extremes"})
        self.assertIn("function mapClusterGroupKey(item,iconKind)", self.js)
        self.assertIn("if(key==='water-color')return'terrestrial-water-color'", self.js)
        self.assertIn("if(key==='temperature-extremes')return iconKind==='event-temperature-hot'?'temperature-hot':iconKind==='event-temperature-cold'?'temperature-cold':null", self.js)
        for group in ("earthquake","conflict","severe-storms","wildfire","volcano","flood","terrestrial-snow","terrestrial-drought","terrestrial-manmade","terrestrial-tsunami","terrestrial-landslide","terrestrial-water-color","terrestrial-dust-haze","terrestrial-sea-lake-ice","temperature-hot"):
            self.assertIn('"id":"' + group + '"', self.js)

    def test_satellite_types_order_and_palette(self):
        rows = self.js[self.js.index("const SATELLITE_TYPE_ROWS="):self.js.index("const MILITARY_AIRCRAFT_ROWS=")]
        labels = re.findall(r"\['(navigation|communications|military|other|science|weather)','([^']+)'\]", rows)
        self.assertEqual([x[0] for x in labels], ["navigation","communications","military","other","science","weather"])
        self.assertIn("'satellite-navigation':'#a78bfa'", self.js)
        self.assertIn("'satellite-communications':'#4da3e8'", self.js)
        self.assertIn("'satellite-military':'#d96a6a'", self.js)
        self.assertIn("'satellite-other':'#bfc8d5'", self.js)
        self.assertIn("'satellite-science':'#e5b45b'", self.js)
        self.assertIn("'satellite-weather':'#58bd83'", self.js)
        self.assertIn('"id":"space-station"', self.js)
        self.assertIn('"id":"satellite-unknown"', self.js)

    def test_global_preflight_is_separate_from_bounded_enabled_layer_refresh_and_cache_preserved(self):
        self.assertIn("const MVP_INFRASTRUCTURE_ENABLED=true", self.js)
        self.assertIn("function initGlobalDataPreflight", self.js)
        self.assertIn("/api/global-data/preflight", self.js)
        self.assertIn("/api/global-data/status", self.js)
        self.assertIn("GLOBAL_INFRASTRUCTURE_LOCAL_ONLY", self.js)
        self.assertIn("no global feature dataset was downloaded", self.js)
        self.assertIn("function scheduleInfrastructurePrefetch", self.js)
        local_reader_start = self.js.index("async function runInfrastructurePrefetchOnce")
        local_reader_end = self.js.index("async function runInfrastructurePrefetch(", local_reader_start)
        local_reader = self.js[local_reader_start:local_reader_end]
        self.assertIn("const localCacheResult=await loadLocalGlobalCacheViewport(requestedLayers)", local_reader)
        self.assertIn("if(GLOBAL_INFRASTRUCTURE_LOCAL_ONLY)return localCacheResult", local_reader)
        self.assertIn("filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key])", local_reader)
        self.assertIn("tasks.length>48", local_reader)
        self.assertIn("function infrastructureTilesForViewport()", self.js)
        self.assertIn("const GLOBAL_INFRASTRUCTURE_LOCAL_ONLY=false", self.js)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)
        self.assertNotIn("localStorage.clear(", self.js)
        self.assertNotIn("LOCAL.clear(", self.js)

    def test_package_does_not_include_local_data(self):
        self.assertNotIn("data/", (ROOT / ".gitignore").read_text(encoding="utf-8") if (ROOT / ".gitignore").exists() else "")
