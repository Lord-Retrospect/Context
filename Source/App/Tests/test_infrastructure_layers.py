import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import global_data
import server


META = {"provider": "Fixture Overpass", "provider_host": "fixture.invalid", "http_status": 200,
        "content_type": "application/json", "elapsed_ms": 1, "attempts": 1,
        "source_bytes_received": 1, "source_bytes_declared": 1, "source_bytes_exact": True}


def pipeline_result(tags):
    element = {"type": "way", "id": 987, "tags": tags,
               "geometry": [{"lon": 1.0, "lat": 2.0}, {"lon": 1.5, "lat": 2.5}]}
    raw = json.dumps({"elements": [element]}).encode("utf-8")
    with patch.object(server, "fetch_overpass", return_value=(raw, META, [])):
        return server._load_infrastructure_uncached("energy-pipelines", (0.0, 0.0, 1.0, 1.0))


class InfrastructureLayerTests(unittest.TestCase):
    def test_every_approved_global_cache_layer_has_a_live_loader_path(self):
        for layer in sorted(global_data.GLOBAL_LAYER_KEYS):
            with self.subTest(layer=layer), patch.object(
                server, "fetch_overpass", return_value=(b'{"elements":[]}', META, [])
            ):
                result = server._load_infrastructure_uncached(layer, (0.0, 0.0, 1.0, 1.0))
                self.assertEqual(result["status"], "live")
                self.assertEqual(result["layer"], layer)
                self.assertEqual(result["feature_count"], 0)

    def test_pipeline_query_covers_alternative_commodity_fields_and_lifecycle_tags(self):
        with patch.object(server, "fetch_overpass", return_value=(b'{"elements":[]}', META, [])) as fetch:
            server._load_infrastructure_uncached("energy-pipelines", (0.0, 0.0, 1.0, 1.0))
        encoded = fetch.call_args.args[0].decode("ascii")
        query = parse_qs(encoded)["data"][0]
        for tag in ("substance", "content", "product", "commodity", "resource", "pipeline", "pipeline:type"):
            self.assertIn(f'"{tag}"', query)
        for lifecycle in ("disused:man_made", "abandoned:man_made", "construction:man_made",
                          "proposed:man_made", "planned:man_made"):
            self.assertIn(f'"{lifecycle}"', query)
        self.assertIn("petroleum_pipeline", query)
        self.assertIn("out body geom", query)

    def test_operational_oil_pipeline_is_green_status(self):
        result = pipeline_result({"man_made": "pipeline", "substance": "oil", "operational": "yes"})
        feature = result["geojson"]["features"][0]
        self.assertEqual(feature["properties"]["asset_status"], "operational")
        self.assertEqual(feature["geometry"]["type"], "LineString")

    def test_non_operational_pipeline_is_classified_out_of_service(self):
        result = pipeline_result({"man_made": "pipeline", "substance": "crude_oil", "operational": "no"})
        self.assertEqual(result["geojson"]["features"][0]["properties"]["asset_status"], "out_of_service")

    def test_under_construction_pipeline_is_classified_orange_status(self):
        result = pipeline_result({"man_made": "pipeline", "substance": "natural_gas", "construction": "minor"})
        self.assertEqual(result["geojson"]["features"][0]["properties"]["asset_status"], "under_construction")

    def test_disused_pipeline_is_not_mislabelled_operational(self):
        result = pipeline_result({"man_made": "pipeline", "substance": "oil", "disused": "yes"})
        self.assertEqual(result["geojson"]["features"][0]["properties"]["asset_status"], "disused")

    def test_unverified_pipeline_status_remains_unknown(self):
        result = pipeline_result({"man_made": "pipeline", "substance": "petroleum"})
        self.assertEqual(result["geojson"]["features"][0]["properties"]["asset_status"], "unknown")

    def test_explicit_pipeline_status_takes_precedence(self):
        result = pipeline_result({"man_made": "pipeline", "substance": "gas",
                                  "operational": "yes", "pipeline:status": "under construction"})
        self.assertEqual(result["geojson"]["features"][0]["properties"]["asset_status"], "under_construction")


if __name__ == "__main__":
    unittest.main()
