import json, sys, tempfile, time, unittest, urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import empire_data, global_master, bulk_acquisition, server, global_data


class Context1234Tests(unittest.TestCase):
    def test_cliopatria_timeline_preserves_stale_snapshot_after_upstream_404(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "empire"
            directory.mkdir(parents=True)
            cached = {"status": "live", "source": "Aligned Cliopatria v1.2",
                      "segments": [{"start": 1900, "end": 1900, "name": "Last documented polity",
                                    "area_sqkm": 100, "colour": "#112233"}]}
            target = directory / "cliopatria-timeline.json"
            target.write_text(json.dumps(cached), encoding="utf-8")
            old = time.time() - 40 * 86400
            import os
            os.utime(target, (old, old))
            def unavailable(_url):
                raise RuntimeError("Historical metadata provider returned HTTP 404")
            result = empire_data.load_cliopatria_timeline(Path(folder), unavailable)
            self.assertEqual(result["status"], "stale")
            self.assertEqual(result["segments"], cached["segments"])
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["segments"], cached["segments"])

    def test_latest_snapshot_is_not_extrapolated_to_2026(self):
        rows = [{"Year": 1900, "Name": "Documented polity", "AreaSqKM": 10, "Color": "#112233"}]
        segments = empire_data.dominant_segments(rows)
        self.assertEqual(len(segments), 1)
        self.assertEqual((segments[0]["start"], segments[0]["end"]), (1900, 1900))
        self.assertEqual(segments[0]["name"], "Documented polity")

    def test_intervals_end_before_next_snapshot_and_final_year_is_evidence_bounded(self):
        rows = [
            {"Year": 1000, "Name": "Earlier polity", "AreaSqKM": 10, "Color": "#112233"},
            {"Year": 1100, "Name": "Later polity", "AreaSqKM": 20, "Color": "#223344"},
        ]
        segments = empire_data.dominant_segments(rows)
        self.assertEqual((segments[0]["start"], segments[0]["end"]), (1000, 1099))
        self.assertEqual((segments[1]["start"], segments[1]["end"]), (1100, 1100))

    def test_current_year_map_view_uses_nearest_published_snapshot_without_claiming_current_year_data(self):
        manifest = ROOT / "assets" / "cliopatria-manifest.json"
        available = empire_data.cliopatria_available_years(manifest)
        self.assertEqual(max(available), 2024)
        self.assertEqual(empire_data.nearest_cliopatria_year(2027, manifest), 2024)
        self.assertEqual(empire_data.nearest_cliopatria_year(2026, manifest), 2024)
        self.assertEqual(empire_data.nearest_cliopatria_year(2025, manifest), 2024)

    def test_timeline_supports_a_documented_2027_snapshot(self):
        rows = [{"Year": 2027, "Name": "Current documented polity", "AreaSqKM": 30, "Color": "#334455"}]
        segments = empire_data.dominant_segments(rows)
        self.assertEqual((segments[0]["start"], segments[0]["end"]), (2027, 2027))

    def test_wikidata_429_is_retried_with_bounded_backoff(self):
        class Response:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self, _limit): return b'{"ok": true}'
        url = "https://www.wikidata.org/w/api.php?action=test"
        rate_limited = urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
        with mock.patch.object(empire_data.netutil, "urlopen", side_effect=[rate_limited, Response()]) as opened, \
             mock.patch.object(empire_data.time, "sleep"):
            self.assertEqual(empire_data._request_json(url), {"ok": True})
        self.assertEqual(opened.call_count, 2)

    def test_polity_styles_preserve_expired_entity_cache_on_provider_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "empire" / "styles"
            directory.mkdir(parents=True)
            cache = directory / "entity-Q1.json"
            cached = {"labels": {"en": {"value": "Cached Realm"}}, "claims": {}}
            cache.write_text(json.dumps(cached), encoding="utf-8")
            old = time.time() - 40 * 86400
            import os
            os.utime(cache, (old, old))
            def unavailable(_ids): raise RuntimeError("HTTP 429")
            result = empire_data.load_polity_styles(["Q1"], 1066, Path(folder), unavailable,
                                                    lambda _filename: {"license_eligible": False})
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["polities"]["Q1"]["name"], "Cached Realm")
            self.assertEqual(json.loads(cache.read_text(encoding="utf-8")), cached)
            self.assertTrue(result["warnings"])

    def test_wikidata_details_return_stale_cache_after_upstream_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "empire"
            directory.mkdir(parents=True)
            cached = {"cache_schema_version": 1, "_cached_at": 1, "qid": "Q1", "year": 1066,
                      "name": "Cached Realm", "name_language": "en", "status": "ok"}
            (directory / "wikidata-Q1-1066.json").write_text(json.dumps(cached), encoding="utf-8")
            def unavailable(_qid): raise RuntimeError("HTTP 502")
            result = empire_data.load_wikidata_polity_details("Q1", 1066, Path(folder), unavailable)
            self.assertEqual(result["status"], "stale")
            self.assertEqual(result["name"], "Cached Realm")
            self.assertIn("temporarily unavailable", result["provider_warning"])

    def test_empire_details_return_stale_cache_when_ohm_is_unavailable(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "empire"
            directory.mkdir(parents=True)
            cached = {"cache_schema_version": empire_data.CACHE_SCHEMA_VERSION, "_cached_at": 1,
                      "osm_id": 123, "year": 1066, "name": "Cached Polity", "status": "ok"}
            (directory / "123-1066.json").write_text(json.dumps(cached), encoding="utf-8")
            def unavailable(_osm_id): raise RuntimeError("HTTP 502")
            result = empire_data.load_empire_details(123, 1066, data_dir=Path(folder), relation_fetcher=unavailable)
            self.assertEqual(result["status"], "stale")
            self.assertEqual(result["name"], "Cached Polity")

    def test_global_sample_preflight_covers_all_six_continents_without_full_world_scope(self):
        samples = server.SAMPLE_PREFLIGHT_REGIONS
        self.assertEqual(len(samples), 6)
        names = " ".join(name.lower() for name, _bbox in samples)
        for continent in ("africa", "asia", "europe", "north america", "south america", "oceania"):
            self.assertIn(continent, names)
        for _name, bbox in samples:
            west, south, east, north = bbox
            self.assertLess(east - west, 0.2)
            self.assertLess(north - south, 0.2)

    def test_global_extract_planner_covers_six_regions_without_parent_child_overlap(self):
        regions = ["africa", "asia", "europe", "north-america", "south-america", "oceania"]
        catalogue, sizes = [], {}
        for region in regions:
            parent_url = "https://example.org/" + region + ".pbf"
            catalogue.append({"id": region, "name": region, "url": parent_url, "parent_id": None})
            sizes[parent_url] = 12_000_000_000
            for part in ("west", "east"):
                extract_id = region + "/" + part
                url = "https://example.org/" + extract_id + ".pbf"
                catalogue.append({"id": extract_id, "name": part, "url": url, "parent_id": region})
                sizes[url] = 4_000_000_000
        chosen, unavailable = global_master.select_extracts(
            catalogue, lambda url: sizes[url], ceiling=9_000_000_000)
        chosen_ids = {row["id"] for row in chosen}
        self.assertEqual(len(chosen), 12)
        self.assertFalse(unavailable)
        for region in regions:
            self.assertTrue(any(value.startswith(region + "/") for value in chosen_ids))
            self.assertNotIn(region, chosen_ids)
        self.assertTrue(all(row["size_bytes"] <= 9_000_000_000 for row in chosen))
        self.assertFalse(any(parent != child and child.startswith(parent + "/")
                             for parent in chosen_ids for child in chosen_ids))

    def test_global_sqlite_import_persists_features_and_returns_them_by_viewport(self):
        with tempfile.TemporaryDirectory() as folder:
            global_data.initialize_global_cache(Path(folder))
            collection = {"type": "FeatureCollection", "features": [{
                "type": "Feature", "geometry": {"type": "Point", "coordinates": [32.60, 0.36]},
                "properties": {"osm_type": "node", "osm_id": 123, "layer": "ports-airports", "name": "Sample Airfield"}
            }]}
            result = global_data.upsert_global_features("ports-airports", collection, data_dir=Path(folder))
            self.assertEqual(result["written"], 1)
            inside = global_data.query_global_features("ports-airports", (32.5, 0.2, 32.7, 0.5), data_dir=Path(folder))
            outside = global_data.query_global_features("ports-airports", (4.0, 51.0, 5.0, 52.0), data_dir=Path(folder))
            self.assertEqual(inside["records"], 1)
            self.assertEqual(inside["features"][0]["properties"]["name"], "Sample Airfield")
            self.assertEqual(outside["records"], 0)

    def test_osm_tag_register_maps_required_global_infrastructure_layers(self):
        cases = [
            ({"plant:source": "solar"}, "energy-solar"),
            ({"generator:source": "wind"}, "energy-wind"),
            ({"plant:source": "hydro"}, "energy-hydro"),
            ({"plant:source": "gas"}, "energy-gas"),
            ({"plant:source": "nuclear"}, "energy-nuclear"),
            ({"man_made": "pipeline", "substance": "natural_gas"}, "energy-pipelines"),
            ({"industrial": "refinery"}, "energy-refineries"),
            ({"power": "substation"}, "energy-substations"),
            ({"industrial": "lng_terminal"}, "energy-lng-terminals"),
            ({"man_made": "storage_tank", "content": "oil"}, "energy-storage-facilities"),
            ({"aeroway": "airfield"}, "ports-airports"),
            ({"industrial": "harbour"}, "ports-seaports"),
            ({"border_control": "yes"}, "ports-border-crossings"),
            ({"man_made": "launch_site"}, "ports-spaceports"),
        ]
        for tags, expected in cases:
            with self.subTest(tags=tags):
                self.assertIn(expected, bulk_acquisition._layer_for_tags(tags))
        self.assertNotIn("energy-pipelines",
                         bulk_acquisition._layer_for_tags({"man_made": "pipeline", "substance": "water"}))

    def test_global_plan_counts_reused_packets_once_and_excludes_them_from_download(self):
        chosen = [
            {"id": "europe", "name": "Europe", "url": "https://example.org/europe.pbf", "size_bytes": 50},
            {"id": "asia", "name": "Asia", "url": "https://example.org/asia.pbf", "size_bytes": 100},
        ]
        with tempfile.TemporaryDirectory() as folder, \
             mock.patch.object(global_master, "select_extracts", return_value=(chosen, [])), \
             mock.patch.object(global_master, "_completed", return_value={"europe": ("checksum", 10)}):
            plan = global_master.build_plan(Path(folder), catalog_fetcher=lambda: {"extracts": []})
        self.assertEqual(plan["selected_packet_count"], 2)
        self.assertEqual(plan["packet_count"], 1)
        self.assertEqual(plan["reused_packet_count"], 1)
        self.assertEqual(plan["download_bytes"], 100)
        self.assertEqual(plan["reused_bytes"], 50)

    def test_global_master_blocks_empty_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            result = global_master.start(Path(folder), True, [],
                                         selected_datasets=[], include_osm=True)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["code"], "no_selection")

    def test_supplement_only_selection_does_not_require_or_download_osm_plan(self):
        class FakeThread:
            def __init__(self, **kwargs): self.kwargs = kwargs; self.started = False
            def start(self): self.started = True
            def is_alive(self): return self.started
        saved = {}
        with tempfile.TemporaryDirectory() as folder, \
             mock.patch.object(global_master, "_completed", return_value={"spaceports-wikidata": ("cached", 5)}), \
             mock.patch.object(bulk_acquisition, "_write_state_file", side_effect=lambda _path, state: saved.update(state)), \
             mock.patch.object(global_master.threading, "Thread", FakeThread), \
             mock.patch.object(bulk_acquisition, "_worker", None):
            previous = global_master._worker
            global_master._worker = None
            try:
                result = global_master.start(Path(folder), True,
                    [("spaceports-wikidata", "Spaceports", "ports-spaceports", "Wikidata", lambda: [])],
                    selected_datasets=["spaceports-wikidata"], include_osm=True)
            finally:
                global_master._worker = previous
                bulk_acquisition._worker = None
        self.assertEqual(result["status"], "started")
        self.assertFalse(saved["include_osm"])
        self.assertEqual([row["id"] for row in saved["datasets"]], ["spaceports-wikidata"])
        self.assertEqual(saved["datasets"][0]["status"], "complete")
        self.assertEqual(saved["datasets"][0]["records"], 5)
        self.assertEqual(saved["total_bytes"], 0)

    def test_cancel_pending_preserves_active_dataset_and_marks_unstarted_rows(self):
        class ActiveWorker:
            def is_alive(self): return True
        with tempfile.TemporaryDirectory() as folder:
            state_path = Path(folder) / global_master.STATE_NAME
            state_path.write_text(json.dumps({"status": "running", "current": "Europe",
                "datasets": [{"id": "europe", "status": "downloading"},
                             {"id": "asia", "status": "pending"}]}), encoding="utf-8")
            previous = global_master._worker
            global_master._cancel_pending.clear()
            global_master._worker = ActiveWorker()
            try:
                result = global_master.cancel_pending(Path(folder))
                self.assertEqual(result["status"], "cancelling_pending")
                self.assertEqual(json.loads(state_path.read_text(encoding="utf-8"))["datasets"][1]["status"], "pending")
                global_master._worker = None
                result = global_master.cancel_pending(Path(folder))
                state = json.loads(state_path.read_text(encoding="utf-8"))
            finally:
                global_master._worker = previous
                global_master._cancel_pending.clear()
            self.assertEqual(result["status"], "cancelled")
            self.assertEqual(state["datasets"][0]["status"], "downloading")
            self.assertEqual(state["datasets"][1]["status"], "cancelled")

    def test_osm_selection_uses_shared_plan_and_marks_completed_packets_reused(self):
        class FakeThread:
            def __init__(self, **kwargs): self.kwargs = kwargs; self.started = False
            def start(self): self.started = True
            def is_alive(self): return self.started
        plan = {"extracts": [
            {"id": "europe", "name": "Europe", "url": "https://example.org/europe.pbf", "size_bytes": 50},
            {"id": "asia", "name": "Asia", "url": "https://example.org/asia.pbf", "size_bytes": 100},
        ], "unavailable": [], "download_bytes": 100}
        saved = {}
        with tempfile.TemporaryDirectory() as folder, \
             mock.patch.object(global_master, "_load", return_value=plan), \
             mock.patch.object(global_master, "_completed", return_value={"europe": ("checksum", 10)}), \
             mock.patch.object(bulk_acquisition, "_write_state_file", side_effect=lambda _path, state: saved.update(state)), \
             mock.patch.object(global_master.threading, "Thread", FakeThread), \
             mock.patch.object(bulk_acquisition, "_worker", None):
            previous = global_master._worker
            global_master._worker = None
            try:
                result = global_master.start(Path(folder), True, [],
                    selected_datasets=["osm-energy-solar"], include_osm=True)
            finally:
                global_master._worker = previous
                bulk_acquisition._worker = None
        self.assertEqual(result["status"], "started")
        self.assertTrue(saved["include_osm"])
        self.assertEqual(saved["total_bytes"], 100)
        self.assertEqual(saved["reused_bytes"], 50)
        europe = next(row for row in saved["datasets"] if row["id"] == "europe")
        self.assertEqual(europe["status"], "complete")
        self.assertEqual(europe["downloaded_bytes"], 0)
        self.assertEqual(europe["reused_bytes"], 50)


if __name__ == "__main__":
    unittest.main()
