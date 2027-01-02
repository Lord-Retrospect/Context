import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server


class TerrestrialEventPositionTests(unittest.TestCase):
    def test_point_geometry_keeps_source_coordinates(self):
        self.assertEqual(server.representative_event_position("Point", [32.58, 0.35]), (32.58, 0.35, "point"))

    def test_point_at_antimeridian_retains_exact_source_longitude(self):
        self.assertEqual(server.representative_event_position("Point", [180.0, 0.0]), (180.0, 0.0, "point"))

    def test_dateline_polygon_hole_is_excluded_from_representative_point(self):
        polygon = [
            [[179, -10], [-179, -10], [-179, 10], [179, 10], [179, -10]],
            [[179.5, -2], [-179.5, -2], [-179.5, 2], [179.5, 2], [179.5, -2]],
        ]
        position = server.representative_event_position("Polygon", polygon)
        self.assertIsNotNone(position)
        lon, lat, _ = position
        rings = [server._event_ring_points(ring) for ring in polygon]
        self.assertTrue(server._event_polygon_contains((lon + (360 if lon < 0 else 0), lat), rings))

    def test_concave_polygon_marker_is_inside_geometry(self):
        polygon = [[
            [0, 0], [4, 0], [4, 1], [1, 1], [1, 4], [0, 4], [0, 0]
        ]]
        position = server.representative_event_position("Polygon", polygon)
        self.assertIsNotNone(position)
        lon, lat, method = position
        self.assertEqual(method, "polygon-interior-point")
        rings = [server._event_ring_points(ring) for ring in polygon]
        self.assertTrue(server._event_polygon_contains((lon, lat), rings))

    def test_polygon_with_hole_does_not_place_marker_inside_hole(self):
        polygon = [
            [[0, 0], [6, 0], [6, 6], [0, 6], [0, 0]],
            [[2, 2], [4, 2], [4, 4], [2, 4], [2, 2]],
        ]
        position = server.representative_event_position("Polygon", polygon)
        self.assertIsNotNone(position)
        lon, lat, _ = position
        self.assertFalse(2 < lon < 4 and 2 < lat < 4)

    def test_multipolygon_uses_largest_component_instead_of_averaging_islands(self):
        multipolygon = [
            [[[ -122, 37], [-121.9, 37], [-121.9, 37.1], [-122, 37.1], [-122, 37]]],
            [[[ 20, -2], [24, -2], [24, 2], [20, 2], [20, -2]]],
        ]
        position = server.representative_event_position("MultiPolygon", multipolygon)
        self.assertIsNotNone(position)
        lon, lat, method = position
        self.assertEqual(method, "multipolygon-largest-component")
        largest = [server._event_ring_points(ring) for ring in multipolygon[1]]
        self.assertTrue(server._event_polygon_contains((lon, lat), largest))

    def test_dateline_polygon_keeps_representative_near_dateline(self):
        polygon = [[
            [179, -10], [-179, -10], [-179, 10], [179, 10], [179, -10]
        ]]
        position = server.representative_event_position("Polygon", polygon)
        self.assertIsNotNone(position)
        lon, lat, _ = position
        self.assertGreater(abs(lon), 179)
        self.assertAlmostEqual(lat, 0, places=5)
        rings = [server._event_ring_points(ring) for ring in polygon]
        centre = sum(x for x, _ in rings[0]) / len(rings[0])
        adjusted = min((lon + 360 * shift for shift in (-1, 0, 1)), key=lambda value: abs(value - centre))
        self.assertTrue(server._event_polygon_contains((adjusted, lat), rings))

    def test_line_string_uses_path_midpoint_not_vertex_average(self):
        line = [[0, 0], [1, 0], [100, 0]]
        position = server.representative_event_position("LineString", line)
        self.assertIsNotNone(position)
        self.assertAlmostEqual(position[0], 50, places=5)
        self.assertEqual(position[2], "linestring-midpoint")

    def test_eonet_loader_preserves_geometry_and_records_position_method(self):
        payload = {"events": [
            {"id": "polygon-1", "title": "Test polygon", "categories": [{"title": "Wildfires"}],
             "geometry": [{"type": "Polygon", "date": "2027-01-01",
                           "coordinates": [[[0, 0], [4, 0], [4, 1], [1, 1], [1, 4], [0, 4], [0, 0]]]}]},
            {"id": "point-1", "title": "Test point", "categories": [{"title": "Volcanoes"}],
             "geometry": [{"type": "Point", "date": "2027-01-01", "coordinates": [32.58, 0.35]}]},
        ]}
        with patch.object(server, "fetch_json", return_value=payload):
            result = server.load_natural_events()
        self.assertEqual(result["count"], 2)
        polygon, point = result["items"]
        self.assertEqual(polygon["position_method"], "polygon-interior-point")
        self.assertIn("geometry", polygon)
        self.assertEqual((point["lon"], point["lat"]), (32.58, 0.35))
        self.assertEqual(point["position_method"], "point")


if __name__ == "__main__":
    unittest.main()
