import tempfile
import unittest
from pathlib import Path

from spaceport_data import load_spaceport_entity_logo, load_spaceport_entity_logos


class SpaceportLogoTests(unittest.TestCase):
    def test_commons_logo_is_accepted_only_with_reusable_license(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            def fake(qid):
                calls.append(qid)
                return {
                    "status": "verified", "qid": qid, "entity_name": "Example Space Agency",
                    "logo_url": "https://upload.wikimedia.org/example/logo.png",
                    "commons_url": "https://commons.wikimedia.org/wiki/File:Example.svg",
                    "wikidata_url": "https://www.wikidata.org/wiki/Q123",
                    "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                }
            result = load_spaceport_entity_logo("Q123", data_dir=Path(folder), fetcher=fake)
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["license"], "CC BY-SA 4.0")
            second = load_spaceport_entity_logo("Q123", data_dir=Path(folder), fetcher=fake)
            self.assertEqual(second["logo_url"], result["logo_url"])
            self.assertEqual(calls, ["Q123"])

    def test_noncommercial_logo_is_excluded(self):
        from spaceport_data import _allowed_license
        self.assertFalse(_allowed_license("CC BY-NC-SA 4.0"))
        self.assertFalse(_allowed_license("CC BY-ND 4.0"))
        self.assertTrue(_allowed_license("CC BY-SA 4.0"))
        self.assertTrue(_allowed_license("Public domain"))
        self.assertTrue(_allowed_license("CC0"))

    def test_owner_and_operator_logos_are_resolved_and_deduplicated(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            def fake(qid):
                calls.append(qid)
                return {"status": "verified", "qid": qid, "entity_name": "Entity "+qid, "logo_url": "https://example.org/"+qid+".png"}
            from spaceport_data import load_spaceport_entity_logos as load
            result = load("Q123;Q124", "Q123", data_dir=Path(folder))
            self.assertEqual(result["status"], "partial")
            self.assertIsNone(result["owner"])
            self.assertIsNone(result["operator"])
            result = load_spaceport_entity_logos("Q123", "Q123", data_dir=Path(folder))
            self.assertEqual(result["owner"]["qid"], "Q123")
            self.assertEqual(result["operator"]["qid"], "Q123")

    def test_invalid_qid_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                load_spaceport_entity_logo("not-a-qid", data_dir=Path(folder), fetcher=lambda _qid: self.fail("Invalid QID should not call source"))


if __name__ == "__main__":
    unittest.main()
