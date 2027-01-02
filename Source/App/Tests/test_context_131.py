import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import global_data
import global_master
import server


class Context131StorageTests(unittest.TestCase):
    def test_delete_package_preserves_shared_features_and_removes_orphans(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            global_data.initialize_global_cache(directory)
            with sqlite3.connect(global_data._db_path(directory)) as db:
                for feature_id in ("shared", "only-a"):
                    db.execute(
                        """INSERT INTO global_features
                        (feature_id,layer,source,source_id,geometry_json,properties_json,
                         min_lon,min_lat,max_lon,max_lat,updated_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                        (feature_id, "energy-oil", "Geofabrik / OpenStreetMap", feature_id,
                         '{"type":"Point","coordinates":[0,0]}', '{}', 0, 0, 0, 0, "2027-01-02"))
                db.executemany("INSERT INTO global_feature_datasets(dataset_id,feature_id) VALUES(?,?)",
                               [("packet-a", "shared"), ("packet-b", "shared"), ("packet-a", "only-a")])
                db.executemany(
                    """INSERT INTO global_sync_state(dataset_id,source,record_count,status)
                    VALUES(?,?,?,?)""",
                    [("packet-a", "Geofabrik", 2, "complete"), ("packet-b", "Geofabrik", 1, "complete")])
                db.commit()
            result = global_data.delete_global_dataset("packet-a", directory)
            self.assertEqual(result["status"], "deleted")
            self.assertEqual(result["removed_features"], 1)
            with sqlite3.connect(global_data._db_path(directory)) as db:
                self.assertIsNotNone(db.execute("SELECT 1 FROM global_features WHERE feature_id='shared'").fetchone())
                self.assertIsNone(db.execute("SELECT 1 FROM global_features WHERE feature_id='only-a'").fetchone())
                self.assertIsNone(db.execute("SELECT 1 FROM global_sync_state WHERE dataset_id='packet-a'").fetchone())
                self.assertIsNotNone(db.execute("SELECT 1 FROM global_sync_state WHERE dataset_id='packet-b'").fetchone())

    def test_global_start_blocks_when_fresh_disk_check_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            global_data._atomic_json(directory / global_master.PLAN_NAME, {
                "status": "ready", "packet_count": 1, "selected_packet_count": 1,
                "extracts": [{"id": "europe/test", "name": "Test", "size_bytes": 1000, "url": "https://example.test/test.pbf"}],
                "unavailable": [], "largest_packet_bytes": 1000,
                "minimum_required_disk_bytes": 10000, "disk_space_assessment": "sufficient",
                "download_bytes": 1000, "live_only": []
            })
            with patch.object(global_master.shutil, "disk_usage", return_value=SimpleNamespace(free=100)), \
                 patch.object(global_master, "_completed", return_value={}):
                result = global_master.start(directory, True, [], selected_datasets=["osm-energy"], include_osm=True)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["code"], "insufficient_disk_space")
            self.assertFalse(result.get("download_started", False))

    def test_global_start_blocks_when_any_required_packet_size_is_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            global_data._atomic_json(directory / global_master.PLAN_NAME, {
                "status": "ready", "packet_count": 1, "selected_packet_count": 1,
                "extracts": [{"id": "europe/test", "name": "Measured", "size_bytes": 1000, "url": "https://example.test/measured.pbf"}],
                "unavailable": [{"id": "europe/unknown", "name": "Unknown size", "size_bytes": None, "reason": "Size could not be measured."}],
                "largest_packet_bytes": 1000, "minimum_required_disk_bytes": 10000,
                "disk_space_assessment": "sufficient", "download_bytes": 1000
            })
            with patch.object(global_master.shutil, "disk_usage", return_value=SimpleNamespace(free=10 ** 12)), \
                 patch.object(global_master, "_completed", return_value={}):
                result = global_master.start(directory, True, [], selected_datasets=["osm-energy"], include_osm=True)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["code"], "download_size_unknown")

    def test_offline_inventory_classifies_three_acquisition_levels(self):
        datasets = [
            {"key": "conflicts"}, {"key": "osm-energy-pipelines"},
            {"key": "browser-infrastructure"}, {"key": "empire-tiles"}
        ]
        server.describe_datasets(datasets, None)
        levels = {item["key"]: item["acquisition_level"] for item in datasets}
        self.assertEqual(levels, {
            "conflicts": "global",
            "osm-energy-pipelines": "regional",
            "browser-infrastructure": "local",
            "empire-tiles": "local",
        })

    def test_stop_requests_active_worker_and_retains_state(self):
        class ActiveWorker:
            def is_alive(self):
                return True
        previous = global_master._worker
        try:
            with tempfile.TemporaryDirectory() as folder:
                global_master._worker = ActiveWorker()
                global_master.bulk._cancel.clear()
                global_master._stop_requested.clear()
                result = global_master.stop(Path(folder))
                self.assertEqual(result["status"], "stopping")
                self.assertTrue(global_master.bulk._cancel.is_set())
                self.assertTrue(global_master._stop_requested.is_set())
        finally:
            global_master._worker = previous
            global_master.bulk._cancel.clear()
            global_master._stop_requested.clear()
            global_master._cancel_pending.clear()


    def test_energy_counter_parser_converts_published_global_series_to_kwh(self):
        generation = ("Entity,Code,Year,Coal - TWh,Gas - TWh,Oil - TWh,Nuclear - TWh,Hydro - TWh,Wind - TWh,"
                      "Solar - TWh,Bioenergy - TWh,Other renewables - TWh\n"
                      "World,,2025,200,150,10,40,100,20,10,5,1\n")
        demand = "Entity,Code,Year,Electricity demand - TWh\nWorld,,2025,500\n"
        oil = "Entity,Code,Year,Oil reserves - billion barrels\nWorld,,2024,1.5\n"
        def fake_fetch(url, **kwargs):
            if "metric=by_source" in url:
                return generation.encode()
            if "metric=demand" in url:
                return demand.encode()
            if "fossil-fuels.csv" in url:
                return oil.encode()
            raise AssertionError("Unexpected source URL: " + url)
        with patch.object(server, "fetch_bytes", side_effect=fake_fetch):
            result = server.load_operational_energy_counters()
        self.assertEqual(result["status"], "live")
        self.assertEqual(result["items"]["renewable_generation_kwh"]["value"], 136_000_000_000)
        self.assertEqual(result["items"]["nonrenewable_generation_kwh"]["value"], 400_000_000_000)
        self.assertEqual(result["items"]["electricity_consumption_kwh"]["value"], 500_000_000_000)
        self.assertEqual(result["items"]["oil_reserves_barrels"]["value"], 1_500_000_000)
        self.assertEqual(result["items"]["oil_reserves_barrels"]["year"], 2024)


if __name__ == "__main__":
    unittest.main()
