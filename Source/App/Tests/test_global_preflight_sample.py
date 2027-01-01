# Deterministic tests for the sample preflight; live provider sampling is run separately.
import json
import urllib.parse
import unittest
from unittest.mock import patch

import server


class GlobalSamplePreflightTests(unittest.TestCase):
    def test_sample_classifier_excludes_water_pipelines_and_storage(self):
        self.assertIsNone(server._sample_layer_for_tags({"man_made": "pipeline", "substance": "water"}))
        self.assertEqual(server._sample_layer_for_tags({"man_made": "pipeline", "substance": "gas"}), "energy-pipelines")
        self.assertEqual(server._sample_layer_for_tags({"man_made": "petroleum_well", "resource": "oil"}), "energy-oil")
        self.assertEqual(server._sample_layer_for_tags({"landuse": "quarry", "resource": "coal"}), "energy-coal")
        self.assertIsNone(server._sample_layer_for_tags({"man_made": "storage_tank", "content": "water"}))
        self.assertEqual(server._sample_layer_for_tags({"man_made": "storage_tank", "content": "crude_oil"}), "energy-storage-facilities")

    def test_sample_query_uses_bounded_regions_and_target_energy_combinations(self):
        encoded = server._build_global_sample_query((32.56, 0.30, 32.68, 0.42)).decode("utf-8")
        body = urllib.parse.parse_qs(encoded)["data"][0]
        self.assertIn("0.3,32.56,0.42,32.68", body)
        self.assertIn('nwr["man_made"="pipeline"]["substance"~"', body)
        self.assertIn('nwr["man_made"="storage_tank"]["content"~"', body)
        self.assertNotIn('nwr["man_made"="pipeline"](0.3,32.56', body)
        self.assertNotIn('nwr["man_made"="storage_tank"](0.3,32.56', body)

    def test_sample_preflight_measures_small_samples_without_persisting_them(self):
        payload = {
            "elements": [
                {
                    "type": "node", "id": 812345 + index, "lat": 0.35 + index * 0.0001, "lon": 32.61 + index * 0.0001,
                    "tags": {"industrial": "data_centre", "name": "Sample data centre " + str(index)},
                }
                for index in range(50)
            ]
        }
        def fake_fetch(body, bbox):
            self.assertIn("out body geom", urllib.parse.parse_qs(body.decode("utf-8"))["data"][0])
            west, south, east, north = bbox
            sample_payload = {"elements": [
                {**element, "lat": (south + north) / 2 + index * 0.0001,
                 "lon": (west + east) / 2 + index * 0.0001}
                for index, element in enumerate(payload["elements"])
            ]}
            return json.dumps(sample_payload).encode("utf-8"), {"provider": "Test Overpass"}, []
        with patch.object(server, "fetch_overpass", side_effect=fake_fetch):
            result = server.run_global_data_sample_preflight()
        self.assertEqual(result["status"], "measured")
        self.assertEqual(result["successful_regions"], 6)
        self.assertEqual(result["sample_feature_count"], 300)
        self.assertGreater(result["json_bytes_per_feature_min"], 0)
        self.assertGreater(result["sqlite_bytes_per_feature_min"], 0)
        self.assertTrue(result["database_measurement_includes_spatial_index"])

    def test_incomplete_tag_counts_do_not_invent_an_upper_estimate(self):
        sample = {
            "status": "partial", "confidence": "low",
            "json_bytes_per_feature_min": 1000, "json_bytes_per_feature_max": 1500,
            "sqlite_bytes_per_feature_min": 2000, "sqlite_bytes_per_feature_max": 3000,
        }
        preflight = {
            "tag_count_high_overlap_scenario": 100,
            "tag_count_no_overlap_scenario": None,
            "available_disk_bytes": 10**9,
        }
        result = server.attach_global_sample_estimate(preflight, sample)
        self.assertEqual(result["download_size_low_bytes"], 100000)
        self.assertIsNone(result["download_size_high_bytes"])
        self.assertIsNone(result["required_free_disk_high_bytes"])
        self.assertEqual(result["disk_space_assessment"], "upper_estimate_unknown")

    def test_sample_estimates_are_low_confidence_scenarios_not_guarantees(self):
        sample = {
            "status": "measured", "confidence": "low",
            "json_bytes_per_feature_min": 1000, "json_bytes_per_feature_max": 1500,
            "sqlite_bytes_per_feature_min": 2000, "sqlite_bytes_per_feature_max": 3000,
        }
        preflight = {
            "tag_count_high_overlap_scenario": 100,
            "tag_count_no_overlap_scenario": 200,
            "available_disk_bytes": 10**9,
        }
        result = server.attach_global_sample_estimate(preflight, sample)
        self.assertEqual(result["download_size_low_bytes"], 100000)
        self.assertEqual(result["download_size_high_bytes"], 300000)
        self.assertEqual(result["final_database_low_bytes"], 200000)
        self.assertEqual(result["final_database_high_bytes"], 600000)
        self.assertEqual(result["disk_space_assessment"], "sufficient_for_sample_high_estimate")
        self.assertEqual(result["estimate_confidence"], "low")
        self.assertIn("not guaranteed bounds", result["size_estimate_note"])
        self.assertNotIn("bulk download started", result["size_estimate_note"].lower())


if __name__ == "__main__":
    unittest.main()
