import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import geocoding


class _Response:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


class NominatimProxyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.cache_path_patch = patch.object(geocoding, "CACHE_PATH", Path(self.temporary.name) / "nominatim-cache.json")
        self.cache_path_patch.start()
        geocoding.clear_cache()

    def tearDown(self):
        geocoding.clear_cache()
        self.cache_path_patch.stop()
        self.temporary.cleanup()

    def test_reverse_lookup_uses_identifying_user_agent_and_caches_result(self):
        payload = {"name": "Kampala", "address": {"city": "Kampala"}}
        opener = Mock(return_value=_Response(payload))
        first = geocoding.reverse_lookup(0.3476, 32.5825, opener=opener)
        second = geocoding.reverse_lookup(0.3476, 32.5825, opener=opener)
        self.assertEqual(first["name"], "Kampala")
        self.assertEqual(second["name"], "Kampala")
        self.assertEqual(opener.call_count, 1)
        request = opener.call_args.args[0]
        self.assertIn("Context/1.2.3.3", request.get_header("User-agent"))
        self.assertIn("github.com/Lord-Retrospect/Context", request.get_header("User-agent"))
        self.assertEqual(first["attribution"], "© OpenStreetMap contributors")
        self.assertTrue(geocoding.CACHE_PATH.is_file())
        geocoding.clear_cache()
        persisted = geocoding.reverse_lookup(0.3476, 32.5825, opener=Mock())
        self.assertEqual(persisted["name"], "Kampala")

    def test_address_search_is_single_result_and_uses_normalized_query(self):
        opener = Mock(return_value=_Response([{"lat": "27.95", "lon": "-82.46"}]))
        results = geocoding.search_address("  Tampa   Florida ", opener=opener)
        self.assertEqual(len(results), 1)
        url = opener.call_args.args[0].full_url
        self.assertIn("limit=1", url)
        self.assertIn("q=Tampa+Florida", url)

    def test_distinct_requests_are_separated_by_at_least_one_second(self):
        current = [0.0]
        pauses = []
        def clock():
            return current[0]
        def sleep(seconds):
            pauses.append(seconds)
            current[0] += seconds
        opener = Mock(side_effect=[_Response({"name": "A"}), _Response({"name": "B"})])
        geocoding.reverse_lookup(1, 2, opener=opener, clock=clock, sleeper=sleep, wall_clock=lambda: 1000.0)
        current[0] += 0.25
        geocoding.reverse_lookup(3, 4, opener=opener, clock=clock, sleeper=sleep, wall_clock=lambda: 1000.0)
        self.assertEqual(opener.call_count, 2)
        self.assertEqual(len(pauses), 1)
        self.assertAlmostEqual(pauses[0], 0.75, places=6)

    def test_invalid_coordinates_and_empty_queries_are_rejected(self):
        with self.assertRaises(ValueError):
            geocoding.reverse_lookup(91, 0, opener=Mock())
        with self.assertRaises(ValueError):
            geocoding.search_address("   ", opener=Mock())


if __name__ == "__main__":
    unittest.main()
