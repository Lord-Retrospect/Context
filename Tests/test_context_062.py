from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class Context063SituationMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")

    def test_all_version_surfaces_are_087(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.8.9")
        self.assertIn("<title>Context 0.8.9 — OSINT</title>", self.html)
        self.assertIn("CONTEXT 0.8.9", self.html)

    def test_3d_uses_valid_base_style(self):
        self.assertNotIn("'3d':'https://tiles.openfreemap.org/styles/liberty'", self.js)
        self.assertIn("function applyMapViewMode(mode", self.js)
        self.assertIn("state.map.viewMode==='buildings'", self.js)
        self.assertIn("m.setProjection({type:state.map.globe?'globe':'mercator'})", self.js)
        self.assertNotIn("https://tiles.openfreemap.org/styles/3d", self.js)

    def test_style_changes_are_serialised(self):
        self.assertIn("let mapStyleTransition=Promise.resolve()", self.js)
        self.assertIn("mapStyleTransition=mapStyleTransition.catch", self.js)
        self.assertIn("m.setStyle(MAP_STYLES[baseStyle],{diff:true})", self.js)

    def test_dem_sources_are_separate(self):
        start = self.js.index("function addRasterOverlays(){")
        end = self.js.index("function applyMapLanguage()", start)
        overlay = self.js[start:end]
        self.assertIn("context-dem-hillshade", overlay)
        self.assertIn("source:'context-dem-hillshade'", overlay)
        self.assertIn("type:'hillshade'", overlay)
        self.assertIn("m.setTerrain(null)", overlay)
        self.assertNotIn("m.setTerrain({", overlay)

    def test_event_cluster_popup_has_summary_and_selectable_records(self):
        self.assertIn("events in cluster", self.js)
        self.assertIn("cluster-record-list", self.js)
        self.assertIn("data-cluster-index", self.js)
        self.assertIn("result.then(processLeaves)", self.js)
        self.assertIn("openEventReport(item)", self.js)

    def test_group_and_child_visibility_are_separate(self):
        self.assertIn("data-subwidget-group", self.js)
        self.assertIn("data-subwidget-visible", self.js)
        self.assertIn("context.dashboardGroupHidden", self.js)
        self.assertIn("context.dashboardSubHidden", self.js)
        self.assertIn("box.indeterminate", self.js)
        self.assertIn("event.preventDefault()", self.js)

    def test_aircraft_refresh_is_silent_and_backed_off(self):
        self.assertIn("async function loadAircraft(options={})", self.js)
        self.assertIn("loadAircraft({silent:true,auto:true})", self.js)
        self.assertIn("aircraftNextRefreshAt", self.js)
        self.assertIn("aircraftRefreshFailures", self.js)


    def test_map_instance_is_not_blocked_by_style_network(self):
        init = self.js[self.js.index("function initMap()"):self.js.index("function mapSize()", self.js.index("function initMap()"))]
        self.assertNotIn("await loadCachedMapStyle", init)
        self.assertIn("new maplibregl.Map", init)
        self.assertIn("MapLibre initialisation failed", init)

    def test_style_json_uses_persistent_map_protocol(self):
        self.assertIn("'Style','Source','Tile','Glyphs','SpriteImage','SpriteJSON'", self.js)
        self.assertIn("maptile:'+url", self.js)
        self.assertIn("Unexpected map resource content type", self.js)
        self.assertIn("OpenFreeMap style JSON could not be normalised", self.js)
        self.assertIn("function decodeMapProtocolData", self.js)
        self.assertIn("type==='json'", self.js)
        self.assertIn("fetchMapResource", self.js)

    def test_sync_progress_and_skips_are_explicit(self):
        self.assertIn('id="sync-now-progress-bar"', self.html)
        self.assertIn("updateCoreSyncProgress", self.js)
        self.assertIn("runInfrastructurePrefetch(selectedInfra)", self.js)
        self.assertIn("MapLibre did not create a map instance", self.js)

    def test_visible_window_groups_are_horizontal(self):
        css = (APP / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".dashboard-subvisibility-group{grid-column:1/-1", css)
        self.assertIn("flex-direction:row;flex-wrap:wrap", css)

    def test_sync_prepares_styles_and_overlays_with_bounds(self):
        self.assertIn("prefetchMapStyleCatalog", self.js)
        self.assertIn("prefetchRasterOverlayTiles", self.js)
        self.assertIn("maxTiles=900", self.js)
        self.assertIn("urls.size>=3000", self.js)

if __name__ == "__main__":
    unittest.main()
