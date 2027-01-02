import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import empire_package

FEATURE = {"type": "Feature", "id": 17,
           "geometry": {"type": "Polygon", "coordinates": []},
           "properties": {"Name": "Fixture", "Wikidata": "Q1", "Wikipedia": "https://en.wikipedia.org/wiki/Fixture"}}
ENTITIES = {
    "Q1": {"labels": {"en": {"value": "Fixture polity"}}, "sitelinks": {"enwiki": {"title": "Fixture"}},
           "claims": {
               "P36": [{"mainsnak": {"datavalue": {"value": {"id": "Q2"}}},
                        "qualifiers": {"P580": [{"datavalue": {"value": {"time": "+1000-01-01T00:00:00Z"}}}],
                                       "P582": [{"datavalue": {"value": {"time": "+1500-01-01T00:00:00Z"}}}]}}],
               "P94": [{"mainsnak": {"datavalue": {"value": "Fixture coat of arms.png"}},
                        "qualifiers": {"P580": [{"datavalue": {"value": {"time": "+1000-01-01T00:00:00Z"}}}],
                                       "P582": [{"datavalue": {"value": {"time": "+1500-01-01T00:00:00Z"}}}]}}]}},
    "Q2": {"labels": {"en": {"value": "Fixture capital"}},
           "claims": {"P625": [{"mainsnak": {"datavalue": {"value": {"latitude": 1.0, "longitude": 2.0}}}}]}}
}


def claims_fetcher(qids):
    return {qid: ENTITIES[qid] for qid in qids if qid in ENTITIES}


def summary_fetcher(title):
    return {"status": "available", "extract": "A documented polity summary.",
            "url": "https://en.wikipedia.org/wiki/Fixture", "license": "CC BY-SA 4.0",
            "attribution": "Wikipedia contributors"}


def commons_verifier(filename):
    return {"status": "verified", "license_eligible": True,
            "emblem_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/fixture.png",
            "commons_url": "https://commons.wikimedia.org/wiki/File:Fixture_coat_of_arms.png",
            "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
            "attribution": "Fixture artist"}


def asset_downloader(_url, destination):
    target = destination.with_suffix(".png")
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = b"fixture-png-bytes"
    target.write_bytes(payload)
    return {"path": str(target.relative_to(destination.parents[1])).replace("\\", "/"),
            "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload), "mime_type": "image/png"}


def metadata_kwargs():
    return {"claims_fetcher": claims_fetcher, "summary_fetcher": summary_fetcher,
            "commons_verifier": commons_verifier, "asset_downloader": asset_downloader}


class EmpirePackageTests(unittest.TestCase):
    def test_resumes_and_validates_all_required_components(self):
        with tempfile.TemporaryDirectory() as folder:
            data, years, calls = Path(folder), [1, 2, 3], []

            def requester(url):
                calls.append(url)
                if "Year+%3D+2+" in url and len(calls) < 3:
                    raise TimeoutError()
                return {"features": [FEATURE]}

            with self.assertRaises(TimeoutError):
                empire_package.acquire(data, years, requester, **metadata_kwargs())
            self.assertEqual(empire_package.status(data, years)["snapshots_done"], 1)
            empire_package.acquire(data, years, requester, **metadata_kwargs())
            result = empire_package.status(data, years)
            self.assertEqual(len(calls), 4)
            self.assertEqual(result["snapshots_done"], 3)
            self.assertTrue(result["complete"])
            self.assertEqual(result["state"], "complete")
            self.assertEqual(result["polity_count"], 1)
            self.assertEqual(result["gaps"]["briefs_unavailable"], 0)
            self.assertEqual(result["gaps"]["heraldry_unavailable"], 0)
            self.assertIsNone(result["total_download_bytes"])
            self.assertIsNone(result["remaining_bytes"])
            self.assertEqual(result["progress_percent"], 100.0)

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
            year = 2024
            feature = {**FEATURE, "geometry": {"type": "Polygon", "coordinates": [[[30, 0], [31, 1], [30, 0]]]}}
            empire_package.acquire(
                data, [year], lambda url: {"features": [feature]},
                claims_fetcher=lambda qids: {"Q1": {"claims": {}, "labels": {}, "sitelinks": {}}},
                summary_fetcher=lambda title: {"status": "unavailable", "extract": None},
                commons_verifier=lambda filename: {"status": "excluded", "license_eligible": False,
                                                    "reason": "Fixture licence not eligible."},
                asset_downloader=asset_downloader,
            )
            inside = empire_package.empire_data.load_cliopatria_polities(year, (29, -1, 32, 2), data, refuse)
            outside = empire_package.empire_data.load_cliopatria_polities(year, (100, 10, 110, 20), data, refuse)
            self.assertEqual((inside["count"], outside["count"]), (1, 0))

    def test_periods_licences_and_attribution_are_retained_for_offline_heraldry(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            empire_package.acquire(data, [2024], lambda url: {"features": [FEATURE]}, **metadata_kwargs())
            manifest = empire_package._read_manifest(empire_package.root(data) / "heraldry" / "index.json.gz")
            asset = manifest["Q1"]["assets"][0]
            self.assertEqual(asset["status"], "verified")
            self.assertEqual(asset["valid_from"], 1000)
            self.assertEqual(asset["valid_to"], 1500)
            self.assertEqual(asset["license"], "CC BY-SA 4.0")
            self.assertEqual(asset["attribution"], "Fixture artist")

    def test_offline_polity_details_fall_back_to_the_complete_package(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            empire_package.acquire(data, [2024], lambda url: {"features": [FEATURE]}, **metadata_kwargs())
            def unavailable(qid):
                raise RuntimeError("Wikidata offline")
            result = empire_package.empire_data.load_wikidata_polity_details(
                "Q1", 1200, data_dir=data, entity_fetcher=unavailable)
            self.assertTrue(result["offline"])
            self.assertEqual(result["name"], "Fixture")
            self.assertEqual(result["administrative_seat"], "Fixture capital")
            self.assertEqual(result["summary"], "A documented polity summary.")
            self.assertTrue(result["emblem_url"].startswith("/api/empire/package/heraldry/"))
            self.assertEqual(result["emblem_license"], "CC BY-SA 4.0")
            self.assertIn("offline Empire package was used", result["provider_warning"])

    def test_polity_details_do_not_treat_undated_capital_as_current(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            undated_entities = {
                "Q1": {"labels": {"en": {"value": "Fixture polity"}}, "sitelinks": {},
                       "claims": {"P36": [{"mainsnak": {"datavalue": {"value": {"id": "Q2"}}}}]}},
                "Q2": {"labels": {"en": {"value": "Undated capital"}}, "claims": {}},
            }
            empire_package.acquire(
                data, [2024], lambda url: {"features": [FEATURE]},
                claims_fetcher=lambda qids: {qid: undated_entities[qid] for qid in qids if qid in undated_entities},
                summary_fetcher=summary_fetcher,
                commons_verifier=commons_verifier,
                asset_downloader=asset_downloader,
            )
            result = empire_package.polity_details(data, "Q1", 2024)
            self.assertIsNone(result["administrative_seat"])
            self.assertTrue(any("No capital record with date coverage" in warning
                                for warning in result["provider_warnings"]))

    def test_polity_details_distinguish_boundary_snapshot_year_from_general_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            empire_package.acquire(data, [2024], lambda url: {"features": [FEATURE]}, **metadata_kwargs())
            current = empire_package.polity_details(data, "Q1", 2024)
            historical = empire_package.polity_details(data, "Q1", 1200)
            self.assertTrue(current["boundary_snapshot_available"])
            self.assertFalse(historical["boundary_snapshot_available"])
            self.assertIn(2024, current["boundary_snapshot_years"])
            self.assertTrue(any("No boundary snapshot" in warning for warning in historical["provider_warnings"]))


    def test_missing_briefs_and_unlicensed_heraldry_are_explicit_gaps(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            empire_package.acquire(
                data, [2024], lambda url: {"features": [FEATURE]},
                claims_fetcher=lambda qids: {"Q1": {"claims": {}, "labels": {}, "sitelinks": {}}},
                summary_fetcher=lambda title: {"status": "unavailable", "extract": None},
                commons_verifier=lambda filename: {"status": "excluded", "license_eligible": False,
                                                    "reason": "Reuse licence could not be verified."},
                asset_downloader=asset_downloader,
            )
            result = empire_package.status(data, [2024])
            self.assertFalse(result["complete"])
            self.assertEqual(result["gaps"]["briefs_unavailable"], 1)
            self.assertEqual(result["gaps"]["heraldry_unavailable"], 1)
            self.assertFalse(next(item for item in result["components"] if item["id"] == "briefs")["complete"])
            self.assertFalse(next(item for item in result["components"] if item["id"] == "heraldry")["complete"])


if __name__ == "__main__":
    unittest.main()
