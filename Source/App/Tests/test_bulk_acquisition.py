import hashlib
import json
import tempfile
import time
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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

    def test_catalogue_exposes_hierarchy_and_measures_only_selected_extracts(self):
        index = {"features": [
            {"properties": {"id": "europe", "name": "Europe", "urls": {"pbf": "https://download.geofabrik.de/europe-latest.osm.pbf"}}},
            {"properties": {"id": "europe/germany", "parent": "europe", "name": "Germany", "urls": {"pbf": "https://download.geofabrik.de/europe/germany-latest.osm.pbf"}}},
            {"properties": {"id": "europe/germany/bavaria", "parent": "europe/germany", "name": "Bavaria", "urls": {"pbf": "https://download.geofabrik.de/europe/germany/bavaria-latest.osm.pbf"}}},
            {"properties": {"id": "asia", "name": "Asia", "urls": {"pbf": "https://download.geofabrik.de/asia-latest.osm.pbf"}}},
        ]}
        probes = []
        fetch = lambda _url: index
        size = lambda url: probes.append(url) or (100 if "/germany-" in url else 200)
        unmeasured = bulk_acquisition.list_extracts(index_fetcher=fetch, size_fetcher=size, md5_fetcher=lambda _url: "a" * 32)
        self.assertEqual([item["id"] for item in unmeasured["extracts"]], ["asia", "europe", "europe/germany", "europe/germany/bavaria"])
        self.assertEqual(probes, [], "Initial catalogue listing must not issue per-extract HEAD probes.")
        germany = next(item for item in unmeasured["extracts"] if item["id"] == "europe/germany")
        self.assertEqual(germany["parent_id"], "europe")
        self.assertEqual(germany["depth"], 1)
        self.assertEqual(germany["path_name"], "Europe / Germany")
        measured = bulk_acquisition.list_extracts(index_fetcher=fetch, size_fetcher=size,
                                                  md5_fetcher=lambda _url: "b" * 32,
                                                  measure_ids={"europe/germany", "asia"})
        by_id = {item["id"]: item for item in measured["extracts"]}
        self.assertEqual(by_id["europe/germany"]["size_bytes"], 100)
        self.assertEqual(by_id["asia"]["size_bytes"], 200)
        self.assertIsNone(by_id["europe"]["size_bytes"])
        self.assertIsNone(by_id["europe/germany/bavaria"]["size_bytes"])
        self.assertEqual(measured["measured_download_bytes"], 300)
        self.assertIsNone(measured["total_download_bytes"])
        self.assertEqual(len(probes), 2)

    def test_catalogue_metadata_probes_are_bounded_and_concurrent(self):
        index = {"features": [
            {"properties": {"id": f"region-{i}", "name": f"Region {i}", "urls": {"pbf": f"https://download.geofabrik.de/region-{i}-latest.osm.pbf"}}}
            for i in range(10)
        ]}
        active = 0
        maximum = 0
        lock = threading.Lock()
        def size_fetcher(_url):
            nonlocal active, maximum
            with lock:
                active += 1
                maximum = max(maximum, active)
            time.sleep(0.03)
            with lock:
                active -= 1
            return 100
        result = bulk_acquisition.list_extracts(
            index_fetcher=lambda _url: index,
            size_fetcher=size_fetcher,
            md5_fetcher=lambda _url: "a" * 32,
            measure_ids={f"region-{i}" for i in range(10)},
        )
        self.assertEqual(len(result["extracts"]), 10)
        self.assertGreater(maximum, 1, "Catalogue probes should overlap instead of running serially.")
        self.assertLessEqual(maximum, bulk_acquisition.CATALOGUE_MAX_WORKERS)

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

    def test_parent_and_child_selection_is_rejected_before_catalogue_fetch(self):
        with tempfile.TemporaryDirectory() as folder:
            result = bulk_acquisition.start_acquisition(
                ["europe", "europe/germany"], True, Path(folder),
                catalog_fetcher=lambda: self.fail("overlapping selection must be rejected before catalogue access"),
            )
        self.assertEqual(result["code"], "overlapping_extract_selection")
        self.assertFalse(result["download_started"])

    def test_start_requires_reconfirmation_when_selected_size_changes(self):
        catalog = {"extracts": [{"id": "europe/germany", "size_bytes": 120, "source_version": "d" * 32}]}
        with tempfile.TemporaryDirectory() as folder:
            result = bulk_acquisition.start_acquisition(
                ["europe/germany"], True, Path(folder), catalog_fetcher=lambda: catalog,
                expected_sizes={"europe/germany": 100},
            )
        self.assertEqual(result["code"], "measurement_changed")
        self.assertFalse(result["download_started"])
        self.assertEqual(result["measured_extracts"][0]["size_bytes"], 120)

    def test_cumulative_payload_over_nine_gigabytes_is_allowed_when_disk_space_is_sufficient(self):
        catalog = {"extracts": [
            {"id": "north-america/us/florida", "size_bytes": 5_000_000_000, "source_version": "c" * 32},
            {"id": "europe/germany", "size_bytes": 5_000_000_000, "source_version": "d" * 32},
        ]}
        class DeferredThread:
            def __init__(self, *args, **kwargs): pass
            def start(self): pass
        with tempfile.TemporaryDirectory() as folder, \
             patch.object(bulk_acquisition.shutil, "disk_usage", return_value=SimpleNamespace(free=21_000_000_000)), \
             patch.object(bulk_acquisition.threading, "Thread", DeferredThread), \
             patch.object(bulk_acquisition, "_worker", None):
            result = bulk_acquisition.start_acquisition(
                ["north-america/us/florida", "europe/germany"], True, Path(folder), catalog_fetcher=lambda: catalog
            )
        self.assertEqual(result["status"], "started")
        self.assertTrue(result["download_started"])
        self.assertEqual(result["download_bytes"], 10_000_000_000)
        self.assertEqual(result["largest_packet_bytes"], 5_000_000_000)

    def test_single_extract_above_processing_packet_ceiling_is_rejected(self):
        catalog = {"extracts": [{"id": "north-america/us/florida", "size_bytes": 9_000_000_001, "source_version": "c" * 32}]}
        with tempfile.TemporaryDirectory() as folder:
            result = bulk_acquisition.start_acquisition(
                ["north-america/us/florida"], True, Path(folder), catalog_fetcher=lambda: catalog
            )
        self.assertEqual(result["code"], "extract_exceeds_packet_limit")
        self.assertFalse(result["download_started"])

    def test_download_is_blocked_when_payload_plus_headroom_exceeds_free_disk(self):
        catalog = {"extracts": [{"id": "europe", "size_bytes": 100, "source_version": "a" * 32}]}
        with tempfile.TemporaryDirectory() as folder, patch.object(bulk_acquisition.shutil, "disk_usage", return_value=SimpleNamespace(free=1024)):
            result = bulk_acquisition.start_acquisition(["europe"], True, Path(folder), catalog_fetcher=lambda: catalog)
        self.assertEqual(result["code"], "insufficient_disk_space")
        self.assertFalse(result["download_started"])
        self.assertEqual(result["database_and_processing_space"], "not_measured")

    def test_streaming_import_writes_points_lines_and_areas(self):
        osm_xml = """<?xml version="1.0" encoding="UTF-8"?>
<osm version="0.6" generator="Context test">
  <node id="1" lat="10.0" lon="10.0"/>
  <node id="2" lat="10.0" lon="10.1"/>
  <node id="3" lat="10.1" lon="10.1"/>
  <node id="4" lat="10.1" lon="10.0"/>
  <node id="5" lat="11.0" lon="11.0"/>
  <node id="6" lat="11.1" lon="11.1"/>
  <node id="7" lat="12.0" lon="12.0"><tag k="industrial" v="data_centre"/></node>
  <way id="20">
    <nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/><nd ref="1"/>
    <tag k="industrial" v="data_centre"/>
  </way>
  <way id="21">
    <nd ref="5"/><nd ref="6"/>
    <tag k="man_made" v="pipeline"/>
  </way>
</osm>"""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "sample.osm"
            source.write_text(osm_xml, encoding="utf-8")
            result = bulk_acquisition.import_pbf(source, root / "data", "sample-region")
            self.assertGreaterEqual(result["features_written"], 3)
            points = global_data.query_global_features("comms-data-centres", (-180, -90, 180, 90), data_dir=root / "data")
            pipelines = global_data.query_global_features("energy-pipelines", (-180, -90, 180, 90), data_dir=root / "data")
            self.assertEqual(points["records"], 2)
            self.assertEqual(pipelines["records"], 1)
            self.assertFalse((root / "data" / bulk_acquisition.STAGING_DIR / "sample-region.node-locations.idx").exists())

    def test_resumable_download_appends_only_a_matching_http_range(self):
        payload = b"0123456789"
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                start = int(self.headers.get("Range", "bytes=0-").split("=")[1].split("-")[0])
                body = payload[start:]
                self.send_response(206 if start else 200)
                if start:
                    self.send_header("Content-Range", f"bytes {start}-{len(payload)-1}/{len(payload)}")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self, *_args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as folder:
                destination = Path(folder) / "extract.osm.pbf"
                destination.with_suffix(destination.suffix + ".part").write_bytes(payload[:4])
                progress = []
                received, digest = bulk_acquisition._download_resumable(
                    f"http://127.0.0.1:{server.server_port}/extract", destination, len(payload), progress.append
                )
                self.assertEqual(received, len(payload))
                self.assertEqual(destination.read_bytes(), payload)
                self.assertEqual(digest, hashlib.sha256(payload).hexdigest())
                self.assertEqual(progress[-1], len(payload))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_mismatched_http_range_discards_partial_extract(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(206)
                self.send_header("Content-Range", "bytes 0-3/8")
                self.send_header("Content-Length", "4")
                self.end_headers()
                self.wfile.write(b"abcd")
            def log_message(self, *_args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as folder:
                destination = Path(folder) / "extract.osm.pbf"
                partial = destination.with_suffix(destination.suffix + ".part")
                partial.write_bytes(b"1234")
                with self.assertRaisesRegex(IOError, "mismatched Content-Range"):
                    bulk_acquisition._download_resumable(f"http://127.0.0.1:{server.server_port}/extract", destination, 8, lambda _value: None)
                self.assertFalse(partial.exists())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_energy_pipeline_import_exposes_flattened_status_and_source_tags(self):
        class Tag:
            def __init__(self, key, value): self.k, self.v = key, value
        class Node:
            def __init__(self, lon, lat): self.lon, self.lat = lon, lat
            def valid(self): return True
        class Way:
            id = 99
            tags = [Tag("man_made", "pipeline"), Tag("substance", "oil"),
                    Tag("operational_status", "operational"), Tag("name", "Test oil pipeline")]
            nodes = [Node(1, 2), Node(3, 4)]
            def is_node(self): return False
            def is_way(self): return True
            def is_closed(self): return False
        class Factory:
            def create_linestring(self, _obj):
                return json.dumps({"type": "LineString", "coordinates": [[1, 2], [3, 4]]})
        parsed = bulk_acquisition._feature_from_object(Way(), Factory())
        self.assertIsNotNone(parsed)
        geometry, properties, _ = parsed
        self.assertEqual(geometry["type"], "LineString")
        self.assertEqual(properties["asset_status"], "operational")
        self.assertEqual(properties["operational_status"], "operational")
        self.assertEqual(properties["substance"], "oil")
        self.assertEqual(properties["tags"]["substance"], "oil")

    def test_pipeline_lifecycle_status_is_normalized_for_map_colour(self):
        fixtures = [
            ({"man_made": "pipeline", "substance": "oil", "construction": "minor"}, "under construction"),
            ({"man_made": "pipeline", "substance": "gas", "disused": "yes"}, "disused"),
            ({"man_made": "pipeline", "substance": "oil", "abandoned": "yes"}, "abandoned"),
            ({"construction:man_made": "pipeline", "substance": "oil"}, "under construction"),
            ({"man_made": "pipeline", "substance": "gas", "status": "active"}, "operational"),
        ]
        class Tag:
            def __init__(self, key, value): self.k, self.v = key, value
        class Node:
            def valid(self): return True
        class Way:
            id = 100
            def __init__(self, tags): self.tags = [Tag(k, v) for k, v in tags.items()]
            def is_node(self): return False
            def is_way(self): return True
            def is_closed(self): return False
            nodes = [Node(), Node()]
        class Factory:
            def create_linestring(self, _obj):
                return json.dumps({"type": "LineString", "coordinates": [[1, 2], [3, 4]]})
        for tags, expected in fixtures:
            with self.subTest(tags=tags):
                parsed = bulk_acquisition._feature_from_object(Way(tags), Factory())
                self.assertIsNotNone(parsed)
                self.assertEqual(parsed[1]["asset_status"], expected)

    def test_spaceport_launch_site_tag_variants_are_classified(self):
        for tags in (
            {"aeroway": "launchpad"},
            {"man_made": "launch_site"},
            {"man_made": "launchpad"},
            {"man_made": "launch_pad"},
            {"site": "spaceport"},
            {"site": "launch_site"},
            {"industrial": "spaceport"},
            {"amenity": "spaceport"},
            {"spaceport": "yes"},
            {"disused:aeroway": "launchpad"},
        ):
            self.assertIn("ports-spaceports", bulk_acquisition._layer_for_tags(tags), tags)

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

    def test_failed_streaming_import_marks_regional_sync_state_failed(self):
        extract = {
            "id": "test-region", "name": "Test Region",
            "url": "https://download.geofabrik.de/test-region-latest.osm.pbf",
            "size_bytes": 4, "source_version": "b" * 32,
        }
        def fake_download(_url, destination, _expected_size, progress):
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(b"test")
            progress(4)
            return 4, hashlib.sha256(b"test").hexdigest()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.object(bulk_acquisition, "_download_resumable", side_effect=fake_download), \
                 patch.object(bulk_acquisition, "_verify_md5", return_value={"status": "unavailable", "verified": False}), \
                 patch.object(bulk_acquisition, "import_pbf", side_effect=RuntimeError("fixture parser failure")):
                bulk_acquisition._run_worker(root, [extract], 4)
            state = bulk_acquisition.read_state(root)
            cache = global_data.global_cache_status(root)
            self.assertEqual(state["status"], "failed")
            self.assertEqual(state["extracts"][0]["status"], "failed")
            self.assertTrue(any(item["dataset_id"] == "test-region" and item["status"] == "failed"
                                and "fixture parser failure" in item["error"] for item in cache["sync_state"]))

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
