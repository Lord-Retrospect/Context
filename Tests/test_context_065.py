from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"

class MapStyleCacheCorrectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.server = (APP / "server.py").read_text(encoding="utf-8")
        cls.version = (APP / "VERSION.txt").read_text(encoding="utf-8").strip()
        cls.browser_test = (ROOT / "Tests" / "map_display_acceptance.mjs").read_text(encoding="utf-8")

    def test_font_normalizer_returns_string_names(self):
        self.assertIn("function normalizeMapStyleDefinition(definition)", self.js)
        self.assertIn("fontList.some(font=>/bold/i.test(String(font)))?'Noto Sans Bold':'Noto Sans Regular'", self.js)
        self.assertNotIn("fonts.some(font=>/bold/i.test(String(font))?'Noto Sans Bold':'Noto Sans Regular')", self.js)

    def test_fresh_and_cached_style_paths_are_normalized(self):
        self.assertIn("normalizeMapStyleDefinition(JSON.parse(new TextDecoder().decode(cachedBytes)))", self.js)
        self.assertIn("normalizeMapStyleDefinition(JSON.parse(new TextDecoder().decode(bytes)))", self.js)
        self.assertIn("normalizeMapStyleDefinition(await response.json())", self.js)
        self.assertIn("legacyKey='mapstyle:'+style+':'+url+':v3'", self.js)
        self.assertIn("key='mapstyle:'+style+':'+url+':v4'", self.js)

    def test_poisoned_cache_browser_regression_is_present(self):
        self.assertIn('label.layout["text-font"] = [true]', self.browser_test)
        self.assertIn("poisoned cached boolean text-font", self.browser_test)
        self.assertIn('"text-font": ["Open Sans Regular", "Open Sans Bold"]', self.browser_test)

    def test_application_identity_is_consistent(self):
        self.assertEqual(self.version, "0.7.0")
        self.assertIn("<title>Context 0.7.0 — OSINT</title>", self.html)
        self.assertIn("CONTEXT 0.7.0", self.html)
        self.assertIn("ContextLocal/0.7.0", self.server)

    def test_existing_cache_namespace_and_origin_are_preserved(self):
        self.assertIn("context-local-cache-v1", self.js)
        self.assertIn("CACHE_STORE='datasets'", self.js)
        self.assertIn('HOST = os.environ.get("CONTEXT_HOST", "127.0.0.1")', self.server)
        self.assertIn('PORT = int(os.environ.get("CONTEXT_PORT", "8787"))', self.server)
        self.assertNotIn("indexedDB.deleteDatabase", self.js)

if __name__ == "__main__":
    unittest.main()
