import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError


SERVER_PATH = Path(__file__).resolve().parents[1] / "server.py"


def load_server_module(data_dir, suffix):
    os.environ["CONTEXT_DATA_DIR"] = str(data_dir)
    name = f"context_server_budget_test_{suffix}"
    spec = importlib.util.spec_from_file_location(name, SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return name, module


class AircraftProviderBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temp.name)
        self.previous_data_dir = os.environ.get("CONTEXT_DATA_DIR")

    def tearDown(self):
        if self.previous_data_dir is None:
            os.environ.pop("CONTEXT_DATA_DIR", None)
        else:
            os.environ["CONTEXT_DATA_DIR"] = self.previous_data_dir
        for name in list(sys.modules):
            if name.startswith("context_server_budget_test_"):
                del sys.modules[name]
        self.temp.cleanup()

    def test_rolling_provider_budget_survives_server_restart(self):
        name, first = load_server_module(self.data_dir, "first")
        first.AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT = 2
        one = first.reserve_adsb_provider_request("https://example.invalid/one")
        two = first.reserve_adsb_provider_request("https://example.invalid/two")
        self.assertEqual(one["used"], 1)
        self.assertEqual(two["used"], 2)
        with self.assertRaisesRegex(RuntimeError, "rolling 24-hour"):
            first.reserve_adsb_provider_request("https://example.invalid/three")

        del sys.modules[name]
        second_name, second = load_server_module(self.data_dir, "restarted")
        second.AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT = 2
        with self.assertRaisesRegex(RuntimeError, "rolling 24-hour"):
            second.reserve_adsb_provider_request("https://example.invalid/after-restart")
        del sys.modules[second_name]

    def test_provider_cooldown_survives_server_restart(self):
        name, first = load_server_module(self.data_dir, "cooldown-first")
        first.set_adsb_provider_cooldown(120)
        del sys.modules[name]
        second_name, second = load_server_module(self.data_dir, "cooldown-restarted")
        with self.assertRaisesRegex(RuntimeError, "provider cooldown"):
            second.reserve_adsb_provider_request("https://example.invalid/cooldown")
        del sys.modules[second_name]

    def test_registration_lookup_uses_exact_adsb_registration_endpoint(self):
        _, server = load_server_module(self.data_dir, "registration")
        requested = []
        server.fetch_adsb_lol_json = lambda url, timeout=35: (
            requested.append((url, timeout)) or {
                "ac": [{"hex": "abc123", "r": "N123AB", "flight": "TEST123",
                        "lat": 4.5, "lon": -1.2, "t": "B738", "category": "A1"}]
            }
        )
        result = server.load_aircraft_registration("n123ab")
        self.assertEqual(requested[0][0], "https://api.adsb.lol/v2/reg/N123AB")
        self.assertEqual(result["registration"], "N123AB")
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["items"][0]["registration"], "N123AB")
        self.assertIn("not a global aircraft registry", result["coverage"])

    def test_registration_404_is_reported_as_no_live_match(self):
        _, server = load_server_module(self.data_dir, "registration-404")
        server.fetch_adsb_lol_json = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("HTTP 404 from api.adsb.lol"))
        result = server.load_aircraft_registration("N123AB")
        self.assertEqual(result["status"], "empty")
        self.assertEqual(result["items"], [])
        self.assertIn("not a registry validation", result["coverage"])

    def test_invalid_registration_is_rejected_before_provider_request(self):
        _, server = load_server_module(self.data_dir, "invalid-registration")
        called = []
        server.fetch_adsb_lol_json = lambda *args, **kwargs: called.append(args)
        with self.assertRaisesRegex(ValueError, "valid aircraft registration"):
            server.load_aircraft_registration("N123 AB")
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
