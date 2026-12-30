import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import bulk_acquisition
import global_data


class BulkAcquisitionTests(unittest.TestCase):
    def test_pyosmium_parser_api_is_available(self):
        import osmium
        self.assertTrue(callable(osmium.FileProcessor))
        self.assertTrue(callable(osmium.geom.GeoJSONFactory))

    def test_catalogue_selects_only_non_overlapping_top_level_extracts(self):
        index = {
            "features": [
                {"properties": {"id": "europe", "name": "Europe", "urls": {"pbf": "https://download.geofabrik.de/europe-latest.osm.pbf"}}},
                {"properties": {"id": "europe/germany", "parent": "europe", "name": "Germany", "urls": {"pbf": "https://download.geofabrik.de/europe/germany-latest.osm.pbf"}}},
                {"properties": {"id": "asia", "name": "Asia", "urls": {"pbf": "https://download.geofabrik.de/asia-latest.osm.pbf"}}},
            ]
        }
        result = bulk_acquisition.list_extracts(
            index_fetcher=lambda _: index,
            size_fetcher=lambda url: 100 if "/europe-" in url else 200,
            md5_fetcher=lambda url: "a" * 32,
        )
        self.assertEqual([item["id"] for item in result["extracts"]], ["asia", "europe"])
        self.assertEqual(result["total_download_bytes"], 300)
        self.assertTrue(result["all_sizes_measured"])
        self.assertTrue(all(item["source_version"] == "a" * 32 for item in result["extracts"]))

    def test_download_requires_explicit_confirmation_before_catalogue_access(self):
        result = bulk_acquisition.start_acquisition([], False, catalog_fetcher=lambda: self.fail("catalogue must not be queried"))
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["code"], "confirmation_required")
        self.assertFalse(result["download_started"])

    def test_invalid_extract_selection_does_not_start(self):
        catalog = {"extracts": [{"id": "europe", "size_bytes": 100, "source_version": "a" * 32}]}
        with tempfile.TemporaryDirectory() as folder:
            result = bulk_acquisition.start_acquisition(["unknown"], True, Path(folder), catalog_fetcher=lambda: catalog)
        self.assertEqual(result["code"], "invalid_extract_selection")
        self.assertFalse(result["download_started"])

    def test_download_is_blocked_when_payload_plus_headroom_exceeds_free_disk(self):
        catalog = {"extracts": [{"id": "europe", "size_bytes": 100, "source_version": "a" * 32}]}
        with tempfile.TemporaryDirectory() as folder, patch.object(bulk_acquisition.shutil, "disk_usage", return_value=SimpleNamespace(free=1024)):
            result = bulk_acquisition.start_acquisition(["europe"], True, Path(folder), catalog_fetcher=lambda: catalog)
        self.assertEqual(result["code"], "insufficient_disk_space")
        self.assertFalse(result["download_started"])
        self.assertEqual(result["database_and_processing_space"], "not_measured")

    def test_tag_mapping_covers_approved_infrastructure_layers(self):
        cases = [
            ({"industrial": "data_centre"}, "comms-data-centres"),
            ({"plant:source": "solar"}, "energy-solar"),
            ({"generator:source": "nuclear"}, "energy-nuclear"),
            ({"man_made": "pipeline"}, "energy-pipelines"),
            ({"power": "substation"}, "energy-substations"),
            ({"aeroway": "aerodrome"}, "ports-airports"),
            ({"industrial": "harbour"}, "ports-seaports"),
            ({"barrier": "border_control"}, "ports-border-crossings"),
            ({"aeroway": "spaceport"}, "ports-spaceports"),
        ]
        for tags, expected in cases:
            with self.subTest(tags=tags):
                self.assertIn(expected, bulk_acquisition._layer_for_tags(tags))

    def test_snapshot_refresh_prunes_deleted_features_only_after_success(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder)
            global_data.initialize_global_cache(data_dir)
            first = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [10, 10]},
                     "properties": {"osm_type": "node", "osm_id": 1, "name": "Keep"}}
            second = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [20, 20]},
                      "properties": {"osm_type": "node", "osm_id": 2, "name": "Delete"}}
            global_data.begin_global_dataset_refresh("europe", data_dir)
            global_data.upsert_global_features("comms-data-centres", {"type": "FeatureCollection", "features": [first, second]},
                                               source="Geofabrik / OpenStreetMap", data_dir=data_dir, dataset_id="europe")
            global_data.finish_global_dataset_refresh("europe", data_dir)
            global_data.begin_global_dataset_refresh("europe", data_dir)
            global_data.upsert_global_features("comms-data-centres", {"type": "FeatureCollection", "features": [first]},
                                               source="Geofabrik / OpenStreetMap", data_dir=data_dir, dataset_id="europe")
            result = global_data.finish_global_dataset_refresh("europe", data_dir)
            self.assertEqual(result["dataset_feature_count"], 1)
            cached = global_data.query_global_features("comms-data-centres", (-180, -90, 180, 90), data_dir=data_dir)
            self.assertEqual(cached["records"], 1)
            self.assertEqual(cached["features"][0]["properties"]["name"], "Keep")

    def test_overlapping_extract_ownership_preserves_shared_feature(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder)
            feature = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [10, 10]},
                       "properties": {"osm_type": "node", "osm_id": 7, "name": "Shared"}}
            for dataset in ("europe", "asia"):
                global_data.begin_global_dataset_refresh(dataset, data_dir)
                global_data.upsert_global_features("comms-data-centres", {"type": "FeatureCollection", "features": [feature]},
                                                   source="Geofabrik / OpenStreetMap", data_dir=data_dir, dataset_id=dataset)
                global_data.finish_global_dataset_refresh(dataset, data_dir)
            global_data.begin_global_dataset_refresh("europe", data_dir)
            global_data.finish_global_dataset_refresh("europe", data_dir)
            cached = global_data.query_global_features("comms-data-centres", (-180, -90, 180, 90), data_dir=data_dir)
            self.assertEqual(cached["records"], 1)


if __name__ == "__main__":
    unittest.main()
