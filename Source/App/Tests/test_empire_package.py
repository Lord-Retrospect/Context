import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import empire_package

FEATURE = {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": []},
           "properties": {"Name": "Fixture", "Wikidata": "Q1", "Wikipedia": "Fixture"}}


class EmpirePackageTests(unittest.TestCase):
    def test_resumes_and_never_claims_complete(self):
        with tempfile.TemporaryDirectory() as folder:
            data, years, calls = Path(folder), [1, 2, 3], []

            def requester(url):
                calls.append(url)
                if "Year+%3D+2+" in url and len(calls) < 3:
                    raise TimeoutError()
                return {"features": [FEATURE]}

            with self.assertRaises(TimeoutError):
                empire_package.acquire(data, years, requester)
            self.assertEqual(empire_package.status(data, years)["snapshots_done"], 1)
            empire_package.acquire(data, years, requester)
            result = empire_package.status(data, years)
            self.assertEqual(len(calls), 4)
            self.assertEqual(result["snapshots_done"], 3)
            self.assertFalse(result["complete"])
            self.assertEqual(result["state"], "incomplete")

    def test_empty_or_truncated_snapshot_is_rejected(self):
        with self.assertRaises(RuntimeError):
            empire_package.fetch_year(1, lambda url: {"features": []})
        with self.assertRaises(RuntimeError):
            empire_package.fetch_year(1, lambda url: {"features": [FEATURE], "exceededTransferLimit": True})

    def test_downloaded_snapshot_serves_the_map_without_network(self):
        def refuse(url):
            raise AssertionError("network used")
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            year = empire_package.empire_data.cliopatria_available_years()[-1]
            feature = {**FEATURE, "geometry": {"type": "Polygon", "coordinates": [[[30, 0], [31, 1], [30, 0]]]}}
            empire_package.acquire(data, [year], lambda url: {"features": [feature]})
            inside = empire_package.empire_data.load_cliopatria_polities(year, (29, -1, 32, 2), data, refuse)
            outside = empire_package.empire_data.load_cliopatria_polities(year, (100, 10, 110, 20), data, refuse)
            self.assertEqual((inside["count"], outside["count"]), (1, 0))


if __name__ == "__main__":
    unittest.main()
