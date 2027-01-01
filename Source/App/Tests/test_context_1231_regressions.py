from pathlib import Path
import json
import re
import unittest

APP = Path(__file__).resolve().parents[1]


class Context1231IdentityTests(unittest.TestCase):
    def test_version_file_is_exact(self):
        self.assertEqual((APP / "VERSION.txt").read_text(encoding="utf-8").strip(), "1.2.3.4")

    def test_server_identity_is_exact(self):
        source = (APP / "server.py").read_text(encoding="utf-8")
        self.assertIn("ContextLocal/1.2.3.4", source)
        self.assertIn('server_version = "ContextLocal/1.2.3.4"', source)
        self.assertIn('"version": "1.2.3.4"', source)
        self.assertIn("CONTEXT 1.2.3.4 — LOCAL OSINT DASHBOARD", source)

    def test_windows_launcher_checks_full_version(self):
        source = (APP / "START.bat").read_text(encoding="utf-8")
        self.assertIn("$h.version -eq '1.2.3.4'", source)
        self.assertNotRegex(source, r"\$h\.version -eq '1\.2\.3'(?!\.1)")

    def test_tauri_and_cargo_versions_match(self):
        config = json.loads((APP / "desktop/src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
        cargo = (APP / "desktop/src-tauri/Cargo.toml").read_text(encoding="utf-8")
        # Tauri and Cargo require SemVer's three numeric components;
        # +4 carries the Context corrective build identity without invalid SemVer.
        self.assertEqual(config["version"], "1.2.3+4")
        self.assertRegex(cargo, r'(?m)^version = "1\.2\.3\+4"$')
    def test_desktop_health_check_uses_full_version(self):
        source = (APP / "desktop/src-tauri/src/main.rs").read_text(encoding="utf-8")
        self.assertIn('version.trim() != "1.2.3.4"', source)
        self.assertIn('1.2.3.4', source)




class Context1231GlobalCoverageTests(unittest.TestCase):
    def test_global_overpass_failover_tries_three_eligible_providers(self):
        source = (APP / "server.py").read_text(encoding="utf-8")
        self.assertIn("MAX_OVERPASS_PROVIDER_ATTEMPTS = 3", source)
        self.assertNotIn("if attempts >= 2:", source)
        self.assertIn("candidates = [p for p in OVERPASS_PROVIDERS if not p.get(\"africa_only\")", source)

    def test_desktop_shutdown_exits_after_owned_server_cleanup_without_blocking_event_loop(self):
        source = (APP / "desktop" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
        close_start = source.index("Desktop shutdown cleanup complete; exiting Context.")
        close_end = source.index("});", close_start)
        close_block = source[close_start:close_end]
        self.assertIn("std::process::exit(0)", close_block)
        self.assertNotIn("app_handle.exit(0)", close_block)
        self.assertNotIn("run_on_main_thread", close_block)
        self.assertNotIn("window_to_destroy.destroy()", close_block)


if __name__ == "__main__":
    unittest.main()
)

    def test_desktop_health_check_uses_full_version(self):
        source = (APP / "desktop/src-tauri/src/main.rs").read_text(encoding="utf-8")
        self.assertIn('version.trim() != "1.2.3.4"', source)
        self.assertIn('1.2.3.4', source)




class Context1231GlobalCoverageTests(unittest.TestCase):
    def test_global_overpass_failover_tries_three_eligible_providers(self):
        source = (APP / "server.py").read_text(encoding="utf-8")
        self.assertIn("MAX_OVERPASS_PROVIDER_ATTEMPTS = 3", source)
        self.assertNotIn("if attempts >= 2:", source)
        self.assertIn("candidates = [p for p in OVERPASS_PROVIDERS if not p.get(\"africa_only\")", source)

    def test_desktop_shutdown_exits_after_owned_server_cleanup_without_blocking_event_loop(self):
        source = (APP / "desktop" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
        close_start = source.index("Desktop shutdown cleanup complete; exiting Context.")
        close_end = source.index("});", close_start)
        close_block = source[close_start:close_end]
        self.assertIn("std::process::exit(0)", close_block)
        self.assertNotIn("app_handle.exit(0)", close_block)
        self.assertNotIn("run_on_main_thread", close_block)
        self.assertNotIn("window_to_destroy.destroy()", close_block)


if __name__ == "__main__":
    unittest.main()
