from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class Context087AcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")
        cls.css = (APP / "styles.css").read_text(encoding="utf-8")
        cls.workflow = (ROOT / ".github" / "workflows" / "validate-087.yml").read_text(encoding="utf-8")

    def test_release_identity(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "0.8.7")
        self.assertIn("<title>Context 0.8.7 — OSINT</title>", self.html)
        self.assertIn('"version": "0.8.7"', self.server)
        self.assertIn("ContextLocal/0.8.7", self.server)

    def test_workspace_order_and_events_page(self):
        nav = re.findall(r'data-view="([^"]+)"', self.html.split('</nav>', 1)[0])
        self.assertEqual(nav, ["overview","research","commodities","finances","statistics","events","news","sources"])
        self.assertNotIn("<kbd>", self.html)
        self.assertIn('id="view-events"', self.html)
        self.assertIn('id="events-report-panels"', self.html)
        self.assertIn("events:'EVENTS'", self.js)
        self.assertIn("panel.dataset.panelId!=='conflict-events'", self.js)
        self.assertIn("panel.dataset.panelId==='conflict-events'", self.js)

    def test_infrastructure_taxonomy_exact_order(self):
        block = self.js[self.js.index("const INFRA_GROUPS="):self.js.index("const INFRA_KEYS=", self.js.index("const INFRA_GROUPS="))]
        expected = ["ports-airports","ports-seaports","ports-border-crossings",
            "energy-wind","energy-solar","energy-hydro","energy-bioenergy","energy-geothermal","energy-marine",
            "energy-oil","energy-gas","energy-coal","energy-nuclear",
            "energy-pipelines","energy-refineries","energy-substations","energy-lng-terminals","energy-storage-facilities",
            "comms-data-centres","comms-telecom-towers","comms-submarine-cables","comms-cable-landing-stations","comms-internet-exchanges"]
        actual = re.findall(r"'((?:ports|energy|comms)-[a-z-]+)'", block)
        self.assertEqual(actual, expected)
        self.assertIn("const MVP_INFRASTRUCTURE_ENABLED=false", self.js)
        self.assertLess(self.js.index("const INFRA_KEYS="), self.js.index("for(const key of INFRA_KEYS)"))
        self.assertNotIn("...Object.fromEntries([...INFRA_KEYS]", self.js[:self.js.index("const INFRA_KEYS=")])
        self.assertIn("state.layerEnabled[key]=savedLayerEnabled[key]??false", self.js)

    def test_local_file_import_is_not_runtime_third_party_api(self):
        loader = self.js[self.js.index("async function loadImportedInfrastructure"):self.js.index("async function restoreInfrastructureCache")]
        self.assertIn("/api/infrastructure-import?layer=", loader)
        self.assertNotIn("/api/infrastructure?layer=", loader)
        self.assertIn("function parseInfrastructureCsv", self.js)
        self.assertIn("function importInfrastructureDataset", self.js)
        self.assertIn("source,licence,dataset_date", self.js)
        self.assertIn('path == "/api/infrastructure-import"', self.server)
        self.assertIn('path == "/api/infrastructure-imports"', self.server)
        self.assertIn("max_bytes=75_000_000", self.server)
        self.assertIn("100_000_000", self.server)
        self.assertIn("file.size>16_000_000", self.js)
        self.assertNotIn("event.preventDefault();document.exitFullscreen()", self.js)
        self.assertIn("function syncMapFullscreenButton()", self.js)
        self.assertIn("document.exitFullscreen().then(syncMapFullscreenButton)", self.js)
        self.assertIn("def feature_key(feature)", self.server)
        self.assertIn("Existing local dataset could not be read safely", self.server)
        self.assertIn("resource_tagged_count", self.server)
        self.assertIn("not 0.8.7 Comms layers", self.server)
        self.assertIn("requires line geometry", self.js)
        self.assertIn('ROOT / "data" / "infrastructure-imports"', self.server)
        self.assertIn("'data' not in p.relative_to(app).parts", self.workflow)
        self.assertIn("Extract and launch package smoke test", self.workflow)
        self.assertIn("Local infrastructure merge did not preserve", self.workflow)
        self.assertIn("expected rejection", self.workflow)

    def test_layer_disclosure_summaries_are_not_interactive(self):
        self.assertIn("const summary=document.createElement('summary');summary.textContent=title;details.append(summary);", self.js)
        self.assertNotIn("makeLabel(summary", self.js)
        self.assertIn("summary.textContent=title", self.js)

    def test_tracking_state_is_visible_and_reset_clears_it(self):
        self.assertIn('id="stop-active-tracking"', self.html)
        self.assertIn("function updateTrackingControl()", self.js)
        self.assertIn("function clearTracking(announce=true)", self.js)
        self.assertIn("clearTracking(false);state.map.instance?.easeTo({center:[18,5]", self.js)

    def test_english_is_the_default_and_applied_after_style_load(self):
        self.assertIn("language:'en'", self.js)
        self.assertIn("LOCAL.getItem('context.mapLanguage')||'en'", self.js)
        self.assertNotIn("LOCAL.getItem('context.mapLanguage')||'local'", self.js)
        self.assertIn("map.once('idle',()=>{if(map===state.map.instance)applyMapLanguage();});", self.js)
        self.assertIn('<option value="en" selected>English</option>', self.html)

    def test_cache_preservation_and_responsive_headers(self):
        self.assertIn("preserveDeferredInfrastructureCache", self.js)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)
        self.assertNotIn("localStorage.clear(", self.js)
        self.assertIn(".map-panel-head{display:flex", self.css)
        self.assertIn(".events-report-panels", self.css)

if __name__ == "__main__":
    unittest.main()
