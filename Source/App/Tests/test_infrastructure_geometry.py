import unittest

from server import osm_element_geometry


def member(role, points):
    return {
        "type": "way",
        "role": role,
        "geometry": [{"lon": x, "lat": y} for x, y in points],
    }


class OSMGeometryTests(unittest.TestCase):
    def test_closed_way_is_preserved_as_polygon(self):
        result = osm_element_geometry({
            "type": "way",
            "geometry": [
                {"lon": 0, "lat": 0}, {"lon": 1, "lat": 0},
                {"lon": 1, "lat": 1}, {"lon": 0, "lat": 1},
                {"lon": 0, "lat": 0},
            ],
        })
        self.assertEqual(result["type"], "Polygon")
        self.assertEqual(len(result["coordinates"][0]), 5)

    def test_multipolygon_relation_retains_outer_and_inner_rings(self):
        result = osm_element_geometry({
            "type": "relation",
            "tags": {"type": "multipolygon"},
            "members": [
                member("outer", [(0, 0), (4, 0)]),
                member("outer", [(4, 0), (4, 4)]),
                member("outer", [(4, 4), (0, 4)]),
                member("outer", [(0, 4), (0, 0)]),
                member("inner", [(1, 1), (2, 1)]),
                member("inner", [(2, 1), (2, 2)]),
                member("inner", [(2, 2), (1, 2)]),
                member("inner", [(1, 2), (1, 1)]),
            ],
        })
        self.assertEqual(result["type"], "Polygon")
        self.assertEqual(len(result["coordinates"]), 2)
        self.assertEqual(result["coordinates"][0][0], [0.0, 0.0])
        self.assertEqual(result["coordinates"][1][0], [1.0, 1.0])

    def test_relation_with_multiple_outer_rings_is_multipolygon(self):
        result = osm_element_geometry({
            "type": "relation",
            "tags": {"type": "boundary"},
            "members": [
                member("outer", [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]),
                member("outer", [(3, 3), (4, 3), (4, 4), (3, 4), (3, 3)]),
            ],
        })
        self.assertEqual(result["type"], "MultiPolygon")
        self.assertEqual(len(result["coordinates"]), 2)

    def test_route_relation_keeps_member_lines(self):
        result = osm_element_geometry({
            "type": "relation",
            "tags": {"type": "route"},
            "members": [member("", [(0, 0), (1, 1)]), member("", [(1, 1), (2, 2)])],
        })
        self.assertEqual(result["type"], "MultiLineString")
        self.assertEqual(len(result["coordinates"]), 2)

    def test_node_and_center_fallback_remain_points(self):
        self.assertEqual(osm_element_geometry({"type": "node", "lat": 2, "lon": 3})["type"], "Point")
        self.assertEqual(osm_element_geometry({"type": "way", "center": {"lat": 2, "lon": 3}})["type"], "Point")


if __name__ == "__main__":
    unittest.main()
