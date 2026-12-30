from pathlib import Path
import json
import re
import unittest

APP = Path(__file__).resolve().parents[1]


class Context1231IdentityTests(unittest.TestCase):
    def test_version_file_is_exact(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "1.2.3.1")

    def test_server_identity_is_exact(self):
        source = (APP / "server.py").read_text(encoding="utf-8")
        self.assertIn("ContextLocal/1.2.3.1", source)
        self.assertIn('server_version = "ContextLocal/1.2.3.1"', source)
        self.assertIn('"version": "1.2.3.1"', source)
        self.assertIn("CONTEXT 1.2.3.1 — LOCAL OSINT DASHBOARD", source)

    def test_windows_launcher_checks_full_version(self):
        source = (APP / "START.bat").read_text(encoding="utf-8")
        self.assertIn("$h.version -eq '1.2.3.1'", source)
        self.assertNotRegex(source, r"\$h\.version -eq '1\.2\.3'(?!\.1)")

    def test_tauri_and_cargo_versions_match(self):
        config = json.loads((APP / "desktop/src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
        cargo = (APP / "desktop/src-tauri/Cargo.toml").read_text(encoding="utf-8")
        self.assertEqual(config["version"], "1.2.3.1")
        self.assertRegex(cargo, r'(?m)^version = "1\.2\.3\.1"$')

    def test_desktop_health_check_uses_full_version(self):
        source = (APP / "desktop/src-tauri/src/main.rs").read_text(encoding="utf-8")
        self.assertIn('version.trim() != "1.2.3.1"', source)
        self.assertIn('1.2.3.1', source)


if __name__ == "__main__":
    unittest.main()
