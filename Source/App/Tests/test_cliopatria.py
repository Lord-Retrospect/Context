import os
import tempfile
import time
import urllib.parse
import unittest
from pathlib import Path

import empire_data


class CliopatriaFallbackTests(unittest.TestCase):
    def test_666_bce_uses_nearest_published_snapshot_without_interpolation(self):
        self.assertEqual(empire_data.nearest_cliopatria_year(-666), -675)

    def test_nearest_snapshot_uses_exact_year_when_available(self):
        self.assertEqual(empire_data.nearest_cliopatria_year(-630), -630)

    def test_year_zero_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "year zero"):
            empire_data.nearest_cliopatria_year(0)

    def test_viewport_query_filters_to_polity_features_and_caches_result(self):
        payload = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": []},
             "properties": {"OBJECTID": 7, "Year": -675, "Name": "Achaemenid Empire", "Type": "POLITY"}},
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": []},
             "properties": {"OBJECTID": 8, "Year": -650, "Name": "A historical leader", "Type": "LEADER"}},
        ]}
        calls = []
        def requester(url):
            calls.append(url)
            return payload
        with tempfile.TemporaryDirectory() as folder:
            result = empire_data.load_cliopatria_polities(-666, (-10, 10, 120, 50), data_dir=Path(folder), requester=requester)
            self.assertEqual(result["snapshot_year"], -675)
            self.assertEqual(result["snapshot_offset_years"], -9)
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["geojson"]["features"][0]["properties"]["Name"], "Achaemenid Empire")
            self.assertEqual(urllib.parse.parse_qs(urllib.parse.urlparse(calls[0]).query)["where"][0], "Year = -675 AND Type = 'POLITY'")
            cached = empire_data.load_cliopatria_polities(-666, (-10, 10, 120, 50), data_dir=Path(folder), requester=lambda _url: self.fail("cache should be used"))
            self.assertEqual(cached["status"], "cached")
            self.assertEqual(len(calls), 1)

    def test_stale_cache_is_retained_when_live_source_fails(self):
        payload = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": []},
             "properties": {"OBJECTID": 9, "Year": -650, "Name": "Babylonia", "Type": "POLITY"}},
        ]}
        with tempfile.TemporaryDirectory() as folder:
            empire_data.load_cliopatria_polities(-666, (-10, 10, 120, 50), data_dir=Path(folder), requester=lambda _url: payload)
            cache_file = next((Path(folder) / "empire" / "cliopatria").glob("*.json"))
            old_time = time.time() - 31 * 86400
            os.utime(cache_file, (old_time, old_time))
            stale = empire_data.load_cliopatria_polities(-666, (-10, 10, 120, 50), data_dir=Path(folder), requester=lambda _url: (_ for _ in ()).throw(RuntimeError("offline")))
            self.assertEqual(stale["status"], "stale")
            self.assertEqual(stale["count"], 1)


if __name__ == "__main__":
    unittest.main()
