from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class Context085LayerControlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")
        cls.css = (APP / "styles.css").read_text(encoding="utf-8")
        cls.start = (APP / "START.bat").read_text(encoding="utf-8")

    def test_release_identity(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.8.5")
        self.assertIn("<title>Context 0.8.5 — OSINT</title>", self.html)
        self.assertIn('"version": "0.8.5"', self.server)
        self.assertIn("ContextLocal/0.8.5", self.server)
        self.assertIn("Context 0.8.5 OSINT", self.start)

    def test_top_level_group_order(self):
        block = self.js[self.js.index("const LAYER_GROUPS=["):self.js.index("];", self.js.index("const LAYER_GROUPS=[")) + 2]
        titles = re.findall(r"\{title:'([^']+)'", block)
        self.assertEqual(titles, ["Conflict Records", "Terrestrial Events", "Aerospace"])

    def test_terrestrial_categories_and_order(self):
        block = self.js[self.js.index("const TERRESTRIAL_LAYERS=["):self.js.index("];", self.js.index("const TERRESTRIAL_LAYERS=[")) + 2]
        keys = re.findall(r"\{key:'([^']+)'", block)
        self.assertEqual(keys, [
            "snow", "floods", "drought", "manmade", "tsunamis", "volcanoes", "wildfires",
            "landslides", "earthquakes", "water-color", "dust-haze", "severe-storms",
            "sea-lake-ice", "temperature-extremes"
        ])
        self.assertEqual(len(keys), 14)

    def test_weather_alerts_are_classified_by_event_and_keep_source(self):
        self.assertIn("function terrestrialEventLayer(item)", self.js)
        self.assertIn("if(has(/\\b(floods?", self.js)
        self.assertIn("if(has(/\\b(severe storms?", self.js)
        self.assertIn("['Event type',TERRESTRIAL_LABELS[terrestrialEventLayer(item)]||'Unclassified alert']", self.js)
        self.assertIn("['Source',item.source||'Source not supplied']", self.js)
        self.assertIn('"source":"NOAA / NWS"', self.server)
        self.assertIn('"source":"GDACS"', self.server)
        self.assertIn('"source":"Uganda Department of Meteorology"', self.server)

    def test_icebergs_are_in_sea_and_lake_ice(self):
        self.assertIn("icebergs?", self.js)
        self.assertIn("'sea-lake-ice'", self.js)
        self.assertIn("terrestrial-sea-lake-ice", self.js)

    def test_requested_new_iconography(self):
        for icon in (
            "terrestrial-snow", "terrestrial-drought", "terrestrial-manmade",
            "terrestrial-tsunami", "terrestrial-landslide", "terrestrial-water-color",
            "terrestrial-dust-haze", "terrestrial-sea-lake-ice",
            "terrestrial-temperature-extremes"
        ):
            self.assertIn(icon, self.js)
        self.assertIn('fill="#ed4b55"', self.js)
        self.assertIn("M16 3L28 10v13l-12 6L4 23V10z", self.js)
        self.assertIn("ctx-approved-flood", self.js)
        self.assertIn("ctx-approved-earthquake", self.js)
        self.assertIn("ctx-approved-volcano", self.js)
        self.assertIn("ctx-approved-wildfire", self.js)

    def test_no_select_all_or_deselect_all_buttons(self):
        start = self.js.index("function renderLayerControls(){")
        end = self.js.index("function renderEventTabs()", start)
        renderer = self.js[start:end]
        self.assertNotIn("SELECT ALL", renderer)
        self.assertNotIn("DESELECT ALL", renderer)
        self.assertIn("check.indeterminate", renderer)
        self.assertIn("dataset.layerRole", renderer)

    def test_aerospace_hierarchy_and_sorted_satellite_categories(self):
        self.assertIn("MILITARY_AIRCRAFT_ROWS", self.js)
        self.assertIn("Cargo / Transport", self.js)
        self.assertIn("Other / Special Mission", self.js)
        rows = re.findall(r"\['(navigation|communications|military|other|science|weather)','([^']+)'\]", self.js[self.js.index("const SATELLITE_TYPE_ROWS="):self.js.index("const MILITARY_AIRCRAFT_ROWS=")])
        self.assertEqual([label for _, label in rows], [
            "Navigation", "Communications", "Military / Defence", "Other / Unclassified",
            "Science / Technology", "Weather / Earth Observation"
        ])
        self.assertIn("makeDetails('Aerospace'", self.js)
        self.assertIn("label:'Tracked Orbital Objects'", self.js)
        self.assertIn("label:'Satellites'", self.js)

    def test_parent_and_child_filters_are_persisted(self):
        for token in ("militaryAircraftFilters", "context.militaryAircraftFilters", "context.orbitalTypes", "context.layerEnabled"):
            self.assertIn(token, self.js)
        self.assertIn("state.layerEnabled.aircraft=Object.values(state.aircraftFilters).some(Boolean)", self.js)
        self.assertIn("state.layerEnabled.satellite=Object.values(state.orbitalTypes).some(Boolean)", self.js)

    def test_radius_circle_has_one_concise_address_input(self):
        self.assertEqual(self.html.count('id="radius-address"'), 1)
        self.assertIn('id="radius-address" type="search"', self.html)
        self.assertIn('placeholder="Paste address"', self.html)
        self.assertIn('placeholder="Coordinates to export (longitude, latitude)"', self.html)
        self.assertIn('id="add-radius-address"', self.html)
        self.assertIn("nominatim.openstreetmap.org/search", self.js)

    def test_legacy_settings_and_local_caches_are_preserved(self):
        self.assertIn("legacyTerrestrialDefault", self.js)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)
        self.assertNotIn("localStorage.clear(", self.js)
        self.assertNotIn("LOCAL.clear(", self.js)

if __name__ == "__main__":
    unittest.main()
