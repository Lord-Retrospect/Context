import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import empire_data, global_data, server, spaceport_data


def claim(value, start=None, end=None, rank="normal"):
    q = {}
    for prop, year in (("P580", start), ("P582", end)):
        if year is not None:
            q[prop] = [{"datavalue": {"value": {"time": f"{year:+05d}-01-01T00:00:00Z"}}}]
    return {"rank": rank, "qualifiers": q, "mainsnak": {"datavalue": {"value": value}}}


class Context1233Tests(unittest.TestCase):
    def test_colour_normalisation_and_fallback(self):
        f = empire_data.normalise_colour
        self.assertEqual(f("0x575757"), "#575757")
        self.assertEqual(f("#ABC"), "#abc")
        self.assertEqual(f("#11223344"), "#11223344")
        self.assertEqual(f("rgb(1, 2, 3)"), "rgb(1, 2, 3)")
        for bad in (None, "", "  ", "0x12", "blue-ish", 5, {}):
            self.assertEqual(f(bad), empire_data.FALLBACK_POLITY_COLOUR)

    def test_dominant_polity_is_largest_area_per_snapshot(self):
        rows = [{"Year": -100, "Name": "Small", "AreaSqKM": 1, "Color": "0x111111"},
                {"Year": -100, "Name": "Large", "AreaSqKM": 9, "Color": "0x222222"},
                {"Year": 1900, "Name": "Later", "AreaSqKM": 2, "Color": None}]
        first, second = empire_data.dominant_segments(rows)
        self.assertEqual((first["name"], first["start"], first["end"], first["colour"]), ("Large", -100, 1899, "#222222"))
        self.assertTrue(first["approximate"])
        self.assertEqual((second["end"], second["colour"]), (1900, empire_data.FALLBACK_POLITY_COLOUR))

    def test_flag_and_capital_need_a_dated_start_covering_the_year(self):
        claims = {"P41": [claim("undated.svg"), claim("end-only.svg", end=1918), claim("old.svg", 1700, 1800), claim("new.svg", 1801)]}
        f = empire_data.claim_at_year
        self.assertIsNone(f(claims, "P41", -666))
        self.assertEqual(f(claims, "P41", 1750), "old.svg")
        self.assertEqual(f(claims, "P41", 1914), "new.svg")

    def test_polity_styles_resolve_capital_flag_and_licence_exclusion(self):
        entities = {
            "Q1": {"labels": {"en": {"value": "Realm"}}, "claims": {"P41": [claim("flag.svg", 1000)], "P94": [claim("bad.svg", 1000)], "P36": [claim({"id": "Q2"}, 1000)]}},
            "Q2": {"labels": {"en": {"value": "Seat"}}, "claims": {"P625": [claim({"longitude": 10, "latitude": 20})]}},
        }
        verifier = lambda name: {"license_eligible": name == "flag.svg", "emblem_url": "https://example.org/" + name}
        with tempfile.TemporaryDirectory() as d:
            result = empire_data.load_polity_styles(["Q1", "junk"], 1066, Path(d), lambda ids: {i: entities[i] for i in ids}, verifier)
        polity = result["polities"]["Q1"]
        self.assertEqual(polity["capital"]["name"], "Seat")
        self.assertEqual(polity["flag"]["emblem_url"], "https://example.org/flag.svg")
        self.assertIsNone(polity["emblem"])

    def test_cached_1232_viewport_colours_are_fixed_on_read(self):
        result = {"geojson": {"features": [{"properties": {"Color": "0x575757"}}]}}
        self.assertEqual(empire_data._normalise_cached_colours(result)["geojson"]["features"][0]["properties"]["Color"], "#575757")

    def test_page_acquisition_writes_the_shared_cache(self):
        point = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [1, 2]}, "properties": {"source_id": "a"}}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(server, "DATA_DIR", Path(d)), \
                mock.patch.object(server, "global_supplements", lambda: [("airports-ourairports", "Airports", "ports-airports", "OurAirports", lambda: [point])]):
            self.assertEqual(server.acquire_supplement("airports-ourairports")["records"], 1)
            status = global_data.global_cache_status(Path(d))
            self.assertEqual(status["records_by_layer"], {"ports-airports": 1})
            self.assertEqual(status["sync_state"][0]["status"], "complete")
            server.acquire_supplement("airports-ourairports")
            self.assertEqual(global_data.global_cache_status(Path(d))["record_count"], 1)
            server._SUPPLEMENT_LOCK.acquire()
            try:
                self.assertEqual(server.acquire_supplement("airports-ourairports")["status"], "busy")
            finally:
                server._SUPPLEMENT_LOCK.release()

    def test_every_catalogue_entry_declares_pages_and_mode(self):
        for key, (pages, description, mode) in server.DATASET_INFO.items():
            self.assertTrue(description)
            if key != "osm-infrastructure":
                self.assertTrue(pages)
            self.assertIn(mode, {"snapshot", "bundle", "viewport", "live"})
        items = [{"key": "commodities", "status": "cached", "bytes": 10}, {"key": "conflicts", "status": "not_cached", "bytes": 0}]
        server.describe_datasets(items, None)
        self.assertEqual(items[0]["estimate_bytes"], 10)
        self.assertIsNone(items[1]["estimate_bytes"])

    def test_failed_logo_lookup_is_cached_briefly(self):
        calls = []
        def fail(qid):
            calls.append(qid); raise OSError("offline")
        with tempfile.TemporaryDirectory() as d:
            for _ in range(2):
                self.assertEqual(spaceport_data.load_spaceport_entity_logo("Q5", Path(d), fail)["status"], "unavailable")
        self.assertEqual(len(calls), 1)

    def test_water_pipelines_and_tanks_are_not_energy(self):
        import bulk_acquisition
        f = bulk_acquisition._layer_for_tags
        self.assertNotIn("energy-pipelines", f({"man_made": "pipeline", "substance": "water"}))
        self.assertIn("energy-pipelines", f({"man_made": "pipeline", "substance": "gas"}))
        self.assertIn("energy-pipelines", f({"man_made": "pipeline"}))
        self.assertNotIn("energy-storage-facilities", f({"man_made": "storage_tank", "content": "water"}))



    def test_page_catalogue_exposes_layer_categories_and_streamed_feeds(self):
        self.assertIn("osm-data-centres", server.DATASET_INFO)
        self.assertIn("osm-energy-substations", server.DATASET_INFO)
        self.assertIn("osm-ports-border-crossings", server.DATASET_INFO)
        self.assertEqual(server.DATASET_INFO["weather"][2], "live")
        self.assertEqual(server.DATASET_INFO["aircraft"][2], "live")

    def test_osm_layer_cache_state_uses_shared_master_packets(self):
        rows = [{"key": "osm-energy-solar", "status": "not_cached", "bytes": 0}]
        plan = {"extracts": [{"id": "europe", "size_bytes": 100}, {"id": "asia", "size_bytes": 200}]}
        cache = {"records_by_layer": {"energy-solar": 12}}
        master = {"datasets": [{"id": "europe", "status": "complete"}]}
        server.describe_datasets(rows, plan, cache, master)
        self.assertEqual(rows[0]["status"], "partial_cached")
        self.assertEqual(rows[0]["local_record_count"], 12)
        self.assertEqual(rows[0]["estimate_bytes"], 200)
        self.assertEqual(rows[0]["estimate_scope"], "shared")

    def test_complete_master_marks_osm_layers_cached_without_recounting_packet_cost(self):
        rows = [{"key": "osm-ports-seaports", "status": "not_cached", "bytes": 0}]
        plan = {"extracts": [{"id": "europe", "size_bytes": 100}]}
        master = {"datasets": [{"id": "europe", "status": "complete"}]}
        server.describe_datasets(rows, plan, {"records_by_layer": {}}, master)
        self.assertEqual(rows[0]["status"], "cached")
        self.assertEqual(rows[0]["estimate_bytes"], 0)

    def test_capital_coordinates_disclose_when_not_date_qualified(self):
        entities = {
            "Q1": {"labels": {"en": {"value": "Realm"}}, "claims": {"P36": [claim({"id": "Q2"}, 1000)]}},
            "Q2": {"labels": {"en": {"value": "Seat"}}, "claims": {"P625": [claim({"longitude": 10, "latitude": 20})]}},
        }
        with tempfile.TemporaryDirectory() as d:
            result = empire_data.load_polity_styles(["Q1"], 1500, Path(d),
                claims_fetcher=lambda qids: {qid: entities[qid] for qid in qids},
                commons_verifier=lambda name: {"license_eligible": False})
        capital = result["polities"]["Q1"]["capital"]
        self.assertFalse(capital["coordinate_date_qualified"])
        self.assertIn("not independently dated", capital["coordinate_basis"])

    def test_timeline_uses_per_year_maxima_not_every_row(self):
        seen = []
        def requester(url):
            seen.append(url)
            if "outStatistics" in url:
                return {"features": [{"attributes": {"Year": 100, "MaxArea": 7.0}}]}
            return {"features": [{"attributes": {"Year": 100, "Name": "A", "AreaSqKM": 7.0, "Color": "0x010203"}}]}
        with tempfile.TemporaryDirectory() as d:
            result = empire_data.load_cliopatria_timeline(Path(d), requester)
        self.assertEqual(result["segments"][0]["colour"], "#010203")
        self.assertEqual(len(seen), 2)


if __name__ == "__main__":
    unittest.main()
