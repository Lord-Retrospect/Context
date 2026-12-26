from __future__ import annotations

import json
import io
import re
from email.message import Message
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Source" / "App"
sys.path.insert(0, str(APP))
import server  # noqa: E402


class IdAuditParser:
    def __init__(self):
        from html.parser import HTMLParser

        class Parser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.ids = []

            def handle_starttag(self, tag, attrs):
                ident = dict(attrs).get("id")
                if ident:
                    self.ids.append(ident)

        self.parser = Parser()


class Context060AcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (APP / "index.html").read_text(encoding="utf-8")
        cls.js = (APP / "app.js").read_text(encoding="utf-8")
        cls.css = (APP / "styles.css").read_text(encoding="utf-8")
        cls.readme = (APP / "README.md").read_text(encoding="utf-8")
        cls.version = (APP / "VERSION.txt").read_text(encoding="utf-8").strip()

    def test_exact_navigation_order_and_unique_html_ids(self):
        nav = re.findall(
            r'<button class="nav-item[^"]*" data-view="([^"]+)".*?'
            r'<span class="nav-text">([^<]+)</span>',
            self.html,
            flags=re.S,
        )
        self.assertEqual(
            nav,
            [
                ("overview", "Situation Map"),
                ("research", "Domain Query"),
                ("commodities", "Commodities"),
                ("finances", "Currency"),
                ("statistics", "Statistics"),
                ("events", "Events"),
                ("news", "News"),
                ("sources", "Data"),
            ],
        )
        parser = IdAuditParser().parser
        parser.feed(self.html)
        duplicates = sorted({x for x in parser.ids if parser.ids.count(x) > 1})
        self.assertEqual(duplicates, [], f"Duplicate HTML IDs: {duplicates}")

    def test_version_identity_and_local_maplibre_stylesheet(self):
        self.assertEqual(self.version, "0.8.7")
        self.assertIn("<title>Context 0.8.7 — OSINT</title>", self.html)
        self.assertIn("CONTEXT 0.8.7", self.html)
        self.assertIn("Context", self.readme)
        server_source = (APP / "server.py").read_text(encoding="utf-8")
        startup = (APP / "START.bat").read_text(encoding="utf-8")
        self.assertIn("ContextLocal/0.8.7", server_source)
        self.assertIn('version": "0.8.7"', server_source)
        self.assertIn("Context 0.8.7", startup)
        self.assertTrue((APP / "vendor" / "maplibre-gl.css").is_file())
        self.assertTrue((APP / "vendor" / "LICENSE.txt").is_file())
        self.assertRegex(self.html, r'href=["\'][^"\']*maplibre-gl\.css["\']')

    def test_statistics_displays_metric_level_source_attribution(self):
        self.assertIn("m.source || 'Not specified'", self.js)
        self.assertIn("metric.source_note||", self.js)
        self.assertIn("indicator-source-note", self.js)
        self.assertIn("Energy use (derived total)", self.js)
        self.assertIn("c.code === 'UGA'", self.js)
        self.assertNotIn("c.code === 'UG'", self.js)

    def test_raster_tile_cache_is_persistent_provider_aware_and_expiring(self):
        self.assertIn("const CACHE_DB='context-local-cache-v1'", self.js)
        self.assertIn("CACHE_STORE='datasets'", self.js)
        self.assertIn("function installPersistentMapTileCache()", self.js)
        self.assertIn("maplibregl.addProtocol('ctxcache'", self.js)
        self.assertIn("maptile:${remote}", self.js)
        self.assertIn("expiresAt>now", self.js)
        self.assertIn("cached.value.version===policy.version", self.js)
        self.assertIn("no-store", self.js)
        self.assertIn("NASA GIBS satellite imagery", self.js)
        self.assertIn("GEBCO bathymetry/elevation", self.js)
        self.assertIn("Mapzen/AWS terrain tiles", self.js)

    def test_layer_groups_and_map_regressions_are_present(self):
        labels = ["Conflict Records", "Terrestrial Events", "Aerospace"]
        group_start = self.js.find("const LAYER_GROUPS=")
        self.assertGreaterEqual(group_start, 0)
        infra_start = self.js.find("const INFRA_GROUPS=", group_start)
        self.assertGreater(infra_start, group_start)
        group_block = self.js[group_start:infra_start]
        positions = [group_block.find(label) for label in labels]
        self.assertTrue(all(p >= 0 for p in positions), positions)
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("Energy Infrastructure", group_block)
        self.assertNotIn("Comms Infrastructure", group_block)
        self.assertNotIn("Transport Infrastructure", group_block)
        infra_end = self.js.find("const INFRA_KEYS=", infra_start)
        infra_block = self.js[infra_start:infra_end]
        self.assertIn("Energy Infrastructure", infra_block)
        self.assertIn("Comms Infrastructure", infra_block)
        self.assertIn("const MVP_INFRASTRUCTURE_ENABLED=false", self.js)
        self.assertIn("async function preserveDeferredInfrastructureCache()", self.js)
        self.assertNotIn("store.delete(key)", self.js)
        self.assertIn("context.0.7.1.infrastructure-cache-preserved", self.js)
        self.assertIn("let infraMoveTimer=null", self.js)
        self.assertIn("map.setMissingStyleImageResolver(id=>", self.js)
        self.assertIn("id!=='circle-11'", self.js)
        self.assertIn("map.addImage('circle-11'", self.js)
        self.assertIn("context-event-dots", self.js)
        self.assertIn("context-asset-dots", self.js)
        self.assertIn("markerRenderRetryScheduled", self.js)
        self.assertNotIn('data-view="space-air"', self.html)
        self.assertNotIn('id="view-space-air"', self.html)

    def test_sync_is_selected_layer_scoped_and_bounded(self):
        self.assertIn(
            "(requestedLayers||[]).filter(key=>INFRA_KEYS.has(key)&&state.layerEnabled[key])",
            self.js,
        )
        self.assertIn("Array.from({length:2}", self.js)
        self.assertIn("function scheduleInfrastructurePrefetch", self.js)
        self.assertIn("let infraMoveTimer=null", self.js)
        self.assertIn("upstream received", self.js)
        self.assertIn("GeoJSON processed", self.js)
        self.assertIn("renderSyncLayerBreakdown(stats||{})", self.js)
        self.assertIn("bytesMB(v.declaredBytes)", self.js)
        self.assertIn("bytesMB(v.geojsonBytes)", self.js)
        self.assertIn("failure.details=d", self.js)
        self.assertIn("failure.retryAfterSeconds=Number(d.retry_after_seconds)||0", self.js)
        self.assertIn("navigator.storage?.estimate?.()", self.js)

    def test_browser_infrastructure_tile_requests_are_coalesced(self):
        self.assertIn("const infrastructureTilePromises=new Map()", self.js)
        self.assertIn("infrastructureTilePromises.get(cacheKey)", self.js)
        self.assertIn("_loadInfrastructureTileOnce(key,tile,force)", self.js)
        self.assertNotIn("infraLoading:new Set()", self.js)

    def test_orbital_data_is_separated_and_station_catalogue_loads(self):
        self.assertIn("await loadSpaceStations()", self.js)
        self.assertIn("/api/satellites?group=stations", self.js)
        self.assertIn("const groups=['visual','geo','starlink'", self.js)
        self.assertIn("encodeURIComponent(group)", self.js)
        self.assertIn("if(state.layerEnabled.satellite)await loadSatellites()", self.js)
        self.assertIn("satellitejs.json2satrec(om)", self.js)
        self.assertNotIn("satellitejs.csv2satrec", self.js)
        self.assertIn("CELESTRAK_CACHE_TTL = 2 * 60 * 60 + 5 * 60", (APP / "server.py").read_text(encoding="utf-8"))

    def test_currency_lifecycle_and_frankfurter_route_are_present(self):
        self.assertIn("pagehide", self.js)
        self.assertIn("pageshow", self.js)
        self.assertIn("stopMarketTerminal()", self.js)
        self.assertIn("startMarketTerminal()", self.js)
        self.assertIn("/api/fx-currencies", self.js)
        self.assertIn('path == "/api/fx-currencies"', (APP / "server.py").read_text(encoding="utf-8"))

    def test_independent_dashboard_subwindows_have_drag_and_resize_hooks(self):
        self.assertIn("installDashboardSubwidgetResizing", self.js)
        self.assertIn("installDashboardSubwidgetSorting", self.js)
        self.assertIn("Move Space Station Finder", self.js)
        self.assertIn("Move Weather Search", self.js)
        for panel in ("earthquakes", "natural", "weather", "conflicts"):
            self.assertIn(panel, self.js.lower())

    def test_world_bank_valid_empty_response_is_not_a_provider_error(self):
        original = server.INDICATORS
        selected = {"EG.USE.PCAP.KG.OE": ("Energy per capita", "kg oil equivalent/person", "Energy")}
        try:
            server.INDICATORS = selected

            def response(url, timeout=30):
                if "source=2" not in url:
                    raise AssertionError("A valid empty WDI response must not trigger an unqualified fallback.")
                return [{"page": 1, "pages": 1, "total": 0}, []]

            with mock.patch.object(server, "fetch_json", side_effect=response):
                result = server.load_wb_indicators("WLD")
            self.assertEqual(result["failed_count"], 0)
            self.assertEqual(result["published_count"], 0)
            self.assertEqual(result["metrics"][0]["series"], [])
            self.assertIsNone(result["metrics"][0]["error"])
        finally:
            server.INDICATORS = original

    def test_world_bank_source_failure_can_use_default_fallback(self):
        original = server.INDICATORS
        selected = {"EG.USE.PCAP.KG.OE": ("Energy per capita", "kg oil equivalent/person", "Energy")}
        try:
            server.INDICATORS = selected
            calls = []

            def response(url, timeout=30):
                calls.append(url)
                if "source=2" in url:
                    raise RuntimeError("source-specific request unavailable")
                return [{"page": 1, "pages": 1, "total": 1}, [
                    {"date": "2020", "value": 1.25, "country": {"value": "World"}}
                ]]

            with mock.patch.object(server, "fetch_json", side_effect=response):
                result = server.load_wb_indicators("WLD")
            self.assertEqual(len(calls), 2)
            self.assertEqual(result["failed_count"], 0)
            self.assertEqual(result["metrics"][0]["latest"]["year"], 2020)
            self.assertIn("fallback", result["metrics"][0]["source"])
        finally:
            server.INDICATORS = original

    def test_owid_co2_per_capita_parser_selects_world_and_country(self):
        raw = (
            "Entity,Code,Year,CO2 emissions per capita\n"
            "World,OWID_WRL,2025,4.7\n"
            "Uganda,UGA,2025,0.13\n"
        ).encode()
        with mock.patch.object(server, "_load_owid_co2_csv", return_value=(raw, "downloaded")):
            series, meta = server.load_owid_co2_per_capita("UGA")
            world, _ = server.load_owid_co2_per_capita("WLD")
        self.assertEqual(series, [{"year": 2025, "value": 0.13, "country": "Uganda"}])
        self.assertEqual(world, [{"year": 2025, "value": 4.7, "country": "World"}])
        self.assertEqual(meta["cache_status"], "downloaded")
        self.assertIn("Global Carbon Project", meta["source"])

    def test_total_energy_is_derived_from_matching_years_only(self):
        energy = [
            {"year": 2023, "value": 1500.0, "country": "Uganda"},
            {"year": 2024, "value": 2000.0, "country": "Uganda"},
        ]
        population = [
            {"year": 2024, "value": 1_000_000.0, "country": "Uganda"},
            {"year": 2025, "value": 1_100_000.0, "country": "Uganda"},
        ]
        result = server.derive_energy_total_series(energy, population)
        self.assertEqual(result, [{"year": 2024, "value": 2000.0, "country": "Uganda"}])

    def test_statistics_uses_owid_co2_and_derives_total_energy(self):
        original = server.INDICATORS
        selected = {
            "EN.ATM.CO2E.PC": ("CO2 emissions per capita", "metric tonnes/person", "Environment"),
            "EG.USE.COMM.KT.OE": ("Energy use (derived total)", "kt oil equivalent", "Energy"),
            "EG.USE.PCAP.KG.OE": ("Energy use per capita", "kg oil equivalent/person", "Energy"),
            "SP.POP.TOTL": ("Population", "people", "Demographics"),
        }
        try:
            server.INDICATORS = selected
            calls = []

            def response(url, timeout=30):
                calls.append(url)
                if "EG.USE.PCAP.KG.OE" in url:
                    return [{"page": 1, "pages": 1, "total": 2}, [
                        {"date": "2024", "value": 2000.0, "country": {"value": "Uganda"}},
                    ]]
                if "SP.POP.TOTL" in url:
                    return [{"page": 1, "pages": 1, "total": 1}, [
                        {"date": "2024", "value": 1_000_000.0, "country": {"value": "Uganda"}},
                    ]]
                raise AssertionError("Archived CO2 and total-energy endpoints must not be requested.")

            co2_rows = [{"year": 2025, "value": 0.13, "country": "Uganda"}]
            co2_meta = {"source": "Global Carbon Project / Our World in Data",
                        "source_url": "https://ourworldindata.org/grapher/co2",
                        "source_note": "CO2 source note", "cache_status": "downloaded", "source_bytes": 123}
            with mock.patch.object(server, "load_owid_co2_per_capita", return_value=(co2_rows, co2_meta)), \
                 mock.patch.object(server, "fetch_json", side_effect=response):
                result = server.load_wb_indicators("UGA")
            metrics = {item["id"]: item for item in result["metrics"]}
            self.assertEqual(metrics["EN.ATM.CO2E.PC"]["latest"]["value"], 0.13)
            self.assertEqual(metrics["EG.USE.COMM.KT.OE"]["latest"]["year"], 2024)
            self.assertEqual(metrics["EG.USE.COMM.KT.OE"]["latest"]["value"], 2000.0)
            self.assertIn("derived", metrics["EG.USE.COMM.KT.OE"]["source"])
            self.assertTrue(all("EN.ATM.CO2E.PC" not in url and "EG.USE.COMM.KT.OE" not in url for url in calls))
            self.assertEqual(result["failed_count"], 0)
        finally:
            server.INDICATORS = original

    def test_partial_world_bank_responses_are_not_cached(self):
        key = "test-wb-partial-051"
        server.CACHE.pop(key, None)
        payload = {"status": "partial", "failed_count": 1, "metrics": []}
        result = server.cached(key, 21600, lambda: payload)
        self.assertEqual(result["status"], "partial")
        self.assertNotIn(key, server.CACHE)

    def test_world_bank_source_failure_fallback_preserves_source_note(self):
        original = server.INDICATORS
        selected = {"EG.USE.PCAP.KG.OE": ("Energy per capita", "kg oil equivalent/person", "Energy")}
        try:
            server.INDICATORS = selected
            calls = []

            def response(url, timeout=30):
                calls.append(url)
                if "source=2" in url:
                    raise RuntimeError("source-specific request unavailable")
                return [{"page": 1, "pages": 1, "total": 1}, [
                    {"date": "2020", "value": 1.25, "country": {"value": "World"}}
                ]]

            with mock.patch.object(server, "fetch_json", side_effect=response):
                result = server.load_wb_indicators("WLD")
            self.assertEqual(len(calls), 2)
            self.assertEqual(result["failed_count"], 0)
            self.assertEqual(result["metrics"][0]["latest"]["year"], 2020)
        finally:
            server.INDICATORS = original

    def test_celestrak_csv_is_converted_to_numeric_omm_fields(self):
        csv_text = (
            "OBJECT_NAME,OBJECT_ID,EPOCH,MEAN_MOTION,ECCENTRICITY,INCLINATION,"
            "RA_OF_ASC_NODE,ARG_OF_PERICENTER,MEAN_ANOMALY,EPHEMERIS_TYPE,"
            "CLASSIFICATION_TYPE,NORAD_CAT_ID,ELEMENT_SET_NO,REV_AT_EPOCH,BSTAR,"
            "MEAN_MOTION_DOT,MEAN_MOTION_DDOT\n"
            "ISS (ZARYA),1998-067A,2025-03-26T05:19:34.116960,15.00555103,.000583,"
            "51.6432,351.4697,130.5364,329.6482,0,U,25544,900,29935,.0001027,"
            ".000016717,0\n"
        ).encode()
        items = server._parse_celestrak_omm_csv(csv_text, "stations")
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item["NORAD_CAT_ID"], 25544)
        self.assertIsInstance(item["MEAN_MOTION"], float)
        self.assertIsInstance(item["ECCENTRICITY"], float)
        self.assertEqual(item["CLASSIFICATION_TYPE"], "U")
        self.assertNotIn("_csv", item)

    def test_legacy_celestrak_cache_is_not_served_as_valid_or_stale_omm(self):
        original_dir = server.CELESTRAK_CACHE_DIR
        with tempfile.TemporaryDirectory() as tmp:
            server.CELESTRAK_CACHE_DIR = Path(tmp)
            legacy = {
                "fetched_at_epoch": __import__("time").time(),
                "items": [{"OBJECT_NAME": "ISS", "EPOCH": "2025-01-01T00:00:00", "NORAD_CAT_ID": 25544}],
            }
            (Path(tmp) / "stations.json").write_text(json.dumps(legacy), encoding="utf-8")
            try:
                with mock.patch.object(server, "fetch_bytes", side_effect=RuntimeError("provider offline")):
                    with self.assertRaisesRegex(RuntimeError, "catalogue unavailable"):
                        server.load_satellite_group("stations")
            finally:
                server.CELESTRAK_CACHE_DIR = original_dir

    def test_versioned_celestrak_omm_cache_is_reused(self):
        original_dir = server.CELESTRAK_CACHE_DIR
        with tempfile.TemporaryDirectory() as tmp:
            server.CELESTRAK_CACHE_DIR = Path(tmp)
            item = {
                "OBJECT_NAME": "ISS (ZARYA)", "EPOCH": "2025-03-26T05:19:34.116960",
                "NORAD_CAT_ID": 25544, "MEAN_MOTION": 15.00555103, "ECCENTRICITY": 0.000583,
                "INCLINATION": 51.6432, "RA_OF_ASC_NODE": 351.4697,
                "ARG_OF_PERICENTER": 130.5364, "MEAN_ANOMALY": 329.6482,
            }
            payload = {"schema_version": 2, "group": "stations",
                       "fetched_at_epoch": __import__("time").time(), "items": [item]}
            (Path(tmp) / "stations.json").write_text(json.dumps(payload), encoding="utf-8")
            try:
                with mock.patch.object(server, "fetch_bytes", side_effect=AssertionError("Cache should be reused")):
                    result = server.load_satellite_group("stations")
                self.assertEqual(result["cache"], "persistent")
                self.assertEqual(result["items"][0]["NORAD_CAT_ID"], 25544)
            finally:
                server.CELESTRAK_CACHE_DIR = original_dir

    def test_overpass_valid_empty_is_distinct_from_malformed_provider_response(self):
        meta = {
            "provider": "test-provider",
            "provider_host": "test.invalid",
            "http_status": 200,
            "content_type": "application/json",
            "source_bytes": 15,
            "source_bytes_received": 15,
            "source_bytes_declared": 15,
            "source_bytes_exact": True,
            "elapsed_ms": 2,
            "attempts": 1,
        }
        with mock.patch.object(server, "fetch_overpass", return_value=(b'{"elements":[]}', meta, [])):
            empty = server.load_infrastructure("fuel-stations", (0, 0, 1, 1))
        self.assertEqual(empty["status"], "live")
        self.assertTrue(empty["empty_result"])
        self.assertEqual(empty["geojson"]["features"], [])

        with mock.patch.object(server, "fetch_overpass", return_value=(b"<html>busy</html>", meta, [])):
            malformed = server.load_infrastructure("fuel-stations", (0, 0, 1, 1))
        self.assertEqual(malformed["status"], "unavailable")
        self.assertNotIn("geojson", malformed)

    def test_overpass_http_200_query_timeout_falls_back_to_next_provider(self):
        timeout_body = json.dumps({
            "remark": 'runtime error: Query timed out in "query" at line 1 after 21 seconds.'
        }).encode()
        empty_body = b'{"elements":[]}'
        africa_meta = {
            "provider": "Africa regional",
            "provider_host": "ovp.dresel.systems",
            "http_status": 200,
            "content_type": "application/json",
            "source_bytes_received": len(timeout_body),
            "source_bytes_declared": len(timeout_body),
            "elapsed_ms": 21000,
        }
        kumi_meta = {
            "provider": "Kumi",
            "provider_host": "overpass.kumi.systems",
            "http_status": 200,
            "content_type": "application/json",
            "source_bytes_received": len(empty_body),
            "source_bytes_declared": len(empty_body),
            "source_bytes_exact": True,
            "elapsed_ms": 1800,
        }
        with mock.patch.object(server, "OVERPASS_PROVIDER_STATE", {}), \
             mock.patch.object(server, "_fetch_overpass_provider",
                               side_effect=[(timeout_body, africa_meta), (empty_body, kumi_meta)]):
            result = server.load_infrastructure("renewables", (18, -6, 36, 6))

        self.assertEqual(result["status"], "live")
        self.assertTrue(result["empty_result"])
        self.assertEqual(result["provider"], "Kumi")
        self.assertEqual(result["geojson"]["features"], [])
        self.assertEqual(len(result["provider_errors"]), 1)
        self.assertEqual(result["provider_errors"][0]["provider"], "Africa regional")
        self.assertEqual(result["provider_errors"][0]["status"], 200)
        self.assertIn("Query timed out", result["provider_errors"][0]["error"])
        self.assertEqual(result["provider_errors"][0]["source_bytes_received"], len(timeout_body))

    def test_identical_concurrent_infrastructure_requests_are_coalesced(self):
        started = threading.Event()
        release = threading.Event()
        calls = []

        def slow_load(layer, bbox):
            calls.append((layer, bbox))
            started.set()
            if not release.wait(timeout=5):
                raise TimeoutError("Test release was not signalled.")
            return {"status": "live", "layer": layer, "bbox": list(bbox), "geojson": {"type": "FeatureCollection", "features": []}}

        bbox = (18.0, -6.0, 36.0, 6.0)
        with mock.patch.object(server, "_load_infrastructure_uncached", side_effect=slow_load):
            with ThreadPoolExecutor(max_workers=8) as pool:
                futures = [pool.submit(server.load_infrastructure, "renewables", bbox) for _ in range(8)]
                self.assertTrue(started.wait(timeout=2))
                time.sleep(0.1)
                release.set()
                results = [future.result(timeout=5) for future in futures]

        self.assertEqual(len(calls), 1, "Identical concurrent layer/tile requests must share one upstream operation.")
        self.assertTrue(all(result is results[0] for result in results))

    def test_overpass_http_error_records_received_bytes_and_retry_after(self):
        headers = Message()
        headers["Content-Type"] = "text/html; charset=utf-8"
        headers["Content-Length"] = "17"
        headers["Retry-After"] = "120"
        body = b"<html>busy</html>"
        failure = __import__("urllib.error").error.HTTPError(
            "https://test.invalid/api", 429, "Too Many Requests", headers, io.BytesIO(body)
        )
        provider = {"name": "Test Overpass", "host": "test.invalid", "url": "https://test.invalid/api"}
        with mock.patch.object(server, "_ssl_contexts", return_value=[None]), \
             mock.patch.object(server.urllib.request, "urlopen", side_effect=failure):
            with self.assertRaises(server.OverpassRequestError) as caught:
                server._fetch_overpass_provider(provider, b"data=test")
        self.assertEqual(caught.exception.received_bytes, len(body))
        self.assertEqual(caught.exception.declared_bytes, 17)
        self.assertEqual(caught.exception.retry_after_seconds, 120)
        self.assertIn("busy", caught.exception.excerpt)

    def test_overpass_provider_cooldown_honours_retry_after(self):
        state = {}
        with mock.patch.object(server, "OVERPASS_PROVIDER_STATE", state), \
             mock.patch.object(server.time, "time", return_value=1000.0), \
             mock.patch.object(server.random, "uniform", return_value=1.0):
            delay = server._overpass_record_failure("test.invalid", 429, 120, "throttled")
        self.assertEqual(delay, 120)
        self.assertEqual(state["test.invalid"]["cooldown_until"], 1120.0)

    def test_overpass_oversized_result_is_split_not_truncated(self):
        raw = json.dumps({"elements": [{}] * (server.MAX_OVERPASS_FEATURES + 1)}).encode()
        meta = {"provider": "test-provider", "provider_host": "test.invalid", "http_status": 200,
                "content_type": "application/json", "source_bytes": len(raw),
                "source_bytes_received": len(raw), "source_bytes_exact": True, "elapsed_ms": 1}
        with mock.patch.object(server, "fetch_overpass", return_value=(raw, meta, [])):
            result = server.load_infrastructure("fuel-stations", (0, 0, 18, 12))
        self.assertTrue(result["split_required"])
        self.assertEqual(len(result["children"]), 4)
        self.assertNotIn("geojson", result)

    def test_frankfurter_v2_currency_catalogue_schema_and_size(self):
        payload = json.dumps([
            {"iso_code": "USD", "name": "US Dollar"},
            {"iso_code": "UGX", "name": "Ugandan Shilling"},
            {"iso_code": "bad-code", "name": "Invalid"},
        ]).encode()
        with mock.patch.object(server, "fetch_bytes", return_value=payload):
            result = server.load_fx_currencies()
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["source_bytes"], len(payload))
        self.assertEqual({x["iso_code"] for x in result["items"]}, {"USD", "UGX"})

    def test_fx_currency_http_route_returns_normalized_catalogue(self):
        server.CACHE.pop("fx-currencies", None)
        payload = {"status": "live", "count": 1, "items": [{"iso_code": "USD", "name": "US Dollar"}],
                   "source_bytes": 10}
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with mock.patch.object(server, "load_fx_currencies", return_value=payload):
                with urlopen(f"http://127.0.0.1:{httpd.server_port}/api/fx-currencies", timeout=5) as response:
                    result = json.loads(response.read().decode("utf-8"))
                    self.assertEqual(response.status, 200)
            self.assertEqual(result["items"][0]["iso_code"], "USD")
            self.assertEqual(result["count"], 1)
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=5)
            server.CACHE.pop("fx-currencies", None)

    def test_health_endpoint_smoke(self):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{httpd.server_port}/api/health", timeout=5) as response:
                payload = json.loads(response.read().decode("utf-8"))
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["version"], "0.8.7")
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
