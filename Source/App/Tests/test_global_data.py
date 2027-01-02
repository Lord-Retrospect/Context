import tempfile
import unittest
from pathlib import Path

import global_data
import server

from global_data import (
    TAG_REGISTER,
    build_preflight,
    read_preflight,
    initialize_global_cache,
    upsert_global_features,
    query_global_features,
    global_cache_status,
)


class GlobalDataPreflightTests(unittest.TestCase):
    def test_preflight_reports_counts_as_bounds_not_byte_estimates(self):
        with tempfile.TemporaryDirectory() as folder:
            def fake_counts():
                return {
                    "counts": {"industrial=data_centre": 120, "aeroway=spaceport": 4},
                    "data_until": "2026-12-28",
                    "response_bytes": 512,
                }
            result = build_preflight(Path(folder), count_fetcher=fake_counts)
            self.assertEqual(result["status"], "partial")
            self.assertIsNone(result["matched_object_count_lower_bound"])
            self.assertIsNone(result["matched_object_count_upper_bound"])
            self.assertEqual(result["matched_object_count_known_tag_sum"], 124)
            self.assertEqual(result["tag_count_high_overlap_scenario"], 120)
            self.assertIsNone(result["tag_count_no_overlap_scenario"])
            self.assertFalse(result["tag_counts_complete"])
            self.assertIsNone(result["download_size_bytes"])
            self.assertIsNone(result["final_database_bytes"])
            self.assertGreater(result["available_disk_bytes"], 0)
            self.assertFalse(result["download_started"])
            self.assertTrue(result["user_approval_required"])
            self.assertEqual(read_preflight(Path(folder))["tag_counts"], fake_counts()["counts"])

    def test_unavailable_taginfo_is_reported_without_fabricated_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            def fail():
                raise TimeoutError("source timed out")
            result = build_preflight(Path(folder), count_fetcher=fail)
            self.assertEqual(result["status"], "unavailable")
            self.assertIsNone(result["matched_object_count_lower_bound"])
            self.assertIsNone(result["download_size_bytes"])
            self.assertFalse(result["bulk_download_started"])
            self.assertIn("TimeoutError", result["source_error"])

    def test_persistent_global_cache_schema_and_local_bbox_query(self):
        with tempfile.TemporaryDirectory() as folder:
            initialized = initialize_global_cache(Path(folder))
            self.assertFalse(initialized["download_started"])
            feature = {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [10.0, 20.0]},
                "properties": {"osm_type": "node", "osm_id": 77, "name": "Test Data Centre"},
            }
            written = upsert_global_features("comms-data-centres", {"type": "FeatureCollection", "features": [feature]}, data_dir=Path(folder))
            self.assertEqual(written["written"], 1)
            result = query_global_features("comms-data-centres", (9.0, 19.0, 11.0, 21.0), data_dir=Path(folder))
            self.assertEqual(result["records"], 1)
            self.assertEqual(result["features"][0]["properties"]["name"], "Test Data Centre")
            outside = query_global_features("comms-data-centres", (-20.0, -20.0, -10.0, -10.0), data_dir=Path(folder))
            self.assertEqual(outside["records"], 0)
            status = global_cache_status(Path(folder))
            self.assertEqual(status["record_count"], 1)
            self.assertEqual(status["records_by_layer"]["comms-data-centres"], 1)
            self.assertIn(status["spatial_index"], {"rtree", "bbox-btree"})
            updated = dict(feature)
            updated["properties"] = {"osm_type": "node", "osm_id": 77, "name": "Renamed Data Centre"}
            upsert_global_features("comms-data-centres", {"type": "FeatureCollection", "features": [updated]}, data_dir=Path(folder))
            status = global_cache_status(Path(folder))
            self.assertEqual(status["record_count"], 1)
            reread = query_global_features("comms-data-centres", (9.0, 19.0, 11.0, 21.0), data_dir=Path(folder))
            self.assertEqual(reread["features"][0]["properties"]["name"], "Renamed Data Centre")

    def test_osm_polygon_and_wikidata_nuclear_point_deduplicate_by_qid(self):
        with tempfile.TemporaryDirectory() as folder:
            initialize_global_cache(Path(folder))
            osm = {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [[[ -80.7, 25.4 ], [ -80.5, 25.4 ], [ -80.5, 25.6 ], [ -80.7, 25.6 ], [ -80.7, 25.4 ]]]},
                "properties": {"osm_type": "way", "osm_id": 116686106, "name": "Turkey Point Nuclear Generating Station", "tags": {"wikidata": "Q1739486", "name": "Turkey Point Nuclear Generating Station"}},
            }
            supplement = {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-80.55, 25.5]},
                "properties": {"osm_type": "wikidata", "osm_id": "Q1739486", "wikidata": "Q1739486", "name": "Turkey Point Nuclear Generating Station", "name:en": "Turkey Point Nuclear Generating Station", "operator:en": "Florida Power & Light", "source": "Wikidata Query Service"},
            }
            upsert_global_features("energy-nuclear", {"type": "FeatureCollection", "features": [supplement]}, source="Wikidata Query Service", data_dir=Path(folder))
            upsert_global_features("energy-nuclear", {"type": "FeatureCollection", "features": [osm]}, source="OpenStreetMap", data_dir=Path(folder))
            result = query_global_features("energy-nuclear", (-81.0, 25.0, -80.0, 26.0), data_dir=Path(folder))
            self.assertEqual(result["records"], 1)
            feature = result["features"][0]
            self.assertEqual(feature["geometry"]["type"], "Polygon")
            self.assertEqual(feature["properties"]["wikidata"], "Q1739486")
            self.assertEqual(feature["properties"]["name:en"], "Turkey Point Nuclear Generating Station")
            self.assertEqual(feature["properties"]["operator:en"], "Florida Power & Light")

    def test_failed_incremental_upsert_rolls_back_without_corrupting_cache(self):
        with tempfile.TemporaryDirectory() as folder:
            initialize_global_cache(Path(folder))
            valid = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [1.0, 2.0]}, "properties": {"osm_type": "node", "osm_id": 1}}
            invalid = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [3.0, 4.0]}, "properties": {"osm_type": "node", "osm_id": 2, "not_json": object()}}
            with self.assertRaises(TypeError):
                upsert_global_features("comms-data-centres", {"type": "FeatureCollection", "features": [valid, invalid]}, data_dir=Path(folder))
            status = global_cache_status(Path(folder))
            self.assertEqual(status["record_count"], 0)
            empty = query_global_features("comms-data-centres", (-180, -90, 180, 90), data_dir=Path(folder))
            self.assertEqual(empty["records"], 0)

    def test_global_cache_rejects_unapproved_layer(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                query_global_features("power-lines", (-180, -90, 180, 90), data_dir=Path(folder))

    def test_global_sample_classifier_covers_every_approved_layer(self):
        fixtures = {
            "comms-data-centres": {"industrial": "data_centre"},
            "energy-solar": {"plant:source": "solar"},
            "energy-wind": {"generator:source": "wind"},
            "energy-hydro": {"plant:source": "hydro"},
            "energy-bioenergy": {"plant:source": "biomass"},
            "energy-geothermal": {"plant:source": "geothermal"},
            "energy-oil": {"plant:source": "oil"},
            "energy-gas": {"plant:source": "gas"},
            "energy-coal": {"plant:source": "coal"},
            "energy-nuclear": {"plant:source": "nuclear"},
            "energy-pipelines": {"man_made": "pipeline", "substance": "oil"},
            "energy-refineries": {"industrial": "refinery"},
            "energy-substations": {"power": "substation"},
            "energy-lng-terminals": {"industrial": "lng_terminal"},
            "energy-storage-facilities": {"industrial": "tank_farm"},
            "ports-airports": {"aeroway": "aerodrome"},
            "ports-seaports": {"industrial": "port"},
            "ports-border-crossings": {"barrier": "border_control"},
            "ports-spaceports": {"aeroway": "spaceport"},
        }
        self.assertEqual(set(fixtures), set(global_data.GLOBAL_LAYER_KEYS))
        for expected_layer, tags in fixtures.items():
            with self.subTest(layer=expected_layer):
                self.assertEqual(server._sample_layer_for_tags(tags), expected_layer)

    def test_pipeline_tag_register_covers_alternative_commodity_and_lifecycle_fields(self):
        tags = {(key, value) for _, key, value in TAG_REGISTER}
        for pair in (("product", "oil"), ("commodity", "natural_gas"), ("resource", "diesel"),
                     ("pipeline:type", "gas"), ("construction:man_made", "pipeline"),
                     ("disused:man_made", "pipeline"), ("abandoned:man_made", "pipeline")):
            self.assertIn(pair, tags)

    def test_pipeline_sample_classification_accepts_alternative_oil_and_gas_tags(self):
        fixtures = [
            {"man_made": "pipeline", "product": "oil"},
            {"man_made": "pipeline", "product": "oil;gas"},
            {"man_made": "pipeline", "resource": "oil"},
            {"man_made": "pipeline", "commodity": "natural_gas"},
            {"man_made": "pipeline", "pipeline:type": "gas"},
            {"construction:man_made": "pipeline", "substance": "oil"},
            {"disused:man_made": "pipeline", "content": "crude oil"},
            {"man_made": "petroleum_pipeline"},
        ]
        for tags in fixtures:
            with self.subTest(tags=tags):
                self.assertEqual(server._sample_layer_for_tags(tags), "energy-pipelines")

    def test_tag_register_has_spaceport_and_approved_core_categories(self):
        tags = {(key, value) for _, key, value in TAG_REGISTER}
        self.assertIn(("aeroway", "spaceport"), tags)
        self.assertIn(("disused:aeroway", "spaceport"), tags)
        self.assertIn(("construction:aeroway", "spaceport"), tags)
        self.assertIn(("industrial", "data_centre"), tags)
        self.assertIn(("barrier", "border_control"), tags)


if __name__ == "__main__":
    unittest.main()
