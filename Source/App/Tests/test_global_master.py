import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import global_master


class GlobalMasterAcquisitionTests(unittest.TestCase):
    def test_plan_accepts_cumulative_payload_above_nine_gigabytes(self):
        catalogue = {"extracts": [
            {"id": "europe", "name": "Europe", "url": "https://example.test/europe.pbf"},
            {"id": "asia", "name": "Asia", "url": "https://example.test/asia.pbf"},
        ]}
        with tempfile.TemporaryDirectory() as folder, patch.object(
            global_master.shutil, "disk_usage", return_value=SimpleNamespace(free=30_000_000_000)
        ):
            plan = global_master.build_plan(
                Path(folder), catalog_fetcher=lambda: catalogue, size_of=lambda _url: 5_000_000_000
            )
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(plan["download_bytes"], 10_000_000_000)
        self.assertEqual(plan["packet_count"], 2)
        self.assertEqual(plan["largest_packet_bytes"], 5_000_000_000)
        self.assertEqual(plan["minimum_required_disk_bytes"], 15_000_000_000 + 5 * 1024 ** 3)
        self.assertEqual(plan["disk_space_assessment"], "sufficient")

    def test_plan_descends_into_child_extracts_when_parent_exceeds_packet_ceiling(self):
        catalogue = {"extracts": [
            {"id": "europe", "name": "Europe", "url": "https://example.test/europe.pbf"},
            {"id": "europe/germany", "parent_id": "europe", "name": "Germany", "url": "https://example.test/germany.pbf"},
            {"id": "europe/france", "parent_id": "europe", "name": "France", "url": "https://example.test/france.pbf"},
        ]}
        sizes = {"https://example.test/europe.pbf": 10_000_000_000,
                 "https://example.test/germany.pbf": 5_000_000_000,
                 "https://example.test/france.pbf": 4_000_000_000}
        chosen, unavailable = global_master.select_extracts(catalogue["extracts"], sizes.__getitem__)
        self.assertEqual({item["id"] for item in chosen}, {"europe/germany", "europe/france"})
        self.assertFalse(unavailable)

    def test_start_blocks_when_largest_packet_disk_preflight_is_insufficient(self):
        catalogue = {"extracts": [
            {"id": "europe", "name": "Europe", "url": "https://example.test/europe.pbf"},
        ]}
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            with patch.object(global_master.shutil, "disk_usage", return_value=SimpleNamespace(free=30_000_000_000)):
                plan = global_master.build_plan(directory, catalog_fetcher=lambda: catalogue,
                                                size_of=lambda _url: 5_000_000_000)
            self.assertEqual(plan["disk_space_assessment"], "sufficient")
            with patch.object(global_master.shutil, "disk_usage", return_value=SimpleNamespace(free=19_000_000_000)):
                result = global_master.start(directory, True, [], ["osm-infrastructure"], include_osm=True)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["code"], "insufficient_disk_space")
        self.assertFalse(global_master._worker and global_master._worker.is_alive())


if __name__ == "__main__":
    unittest.main()
