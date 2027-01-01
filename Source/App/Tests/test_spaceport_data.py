import json
import tempfile
import unittest
import urllib.parse
from pathlib import Path

from spaceport_data import (
    _entity_logo, load_spaceport_entity_logo, load_spaceport_entity_logos,
    load_wikidata_spaceport_features, load_wikidata_spaceports,
)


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

    def test_wikidata_official_logo_and_commons_attribution_are_verified(self):
        calls = []
        def requester(url):
            calls.append(url)
            if "Special:EntityData/Q123.json" in url:
                return {"entities": {"Q123": {
                    "labels": {"en": {"value": "Example Space Agency"}},
                    "claims": {"P154": [{"mainsnak": {"datavalue": {"value": "Example agency logo.svg"}}}]},
                }}}
            return {"query": {"pages": {"42": {"imageinfo": [{
                "thumburl": "https://upload.wikimedia.org/example/thumb.png",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Example_agency_logo.svg",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY-SA 4.0"},
                    "LicenseUrl": {"value": "<a href='https://creativecommons.org/licenses/by-sa/4.0/'>CC BY-SA</a>"},
                    "Artist": {"value": "<a href='/wiki/User:Artist'>Example Artist</a>"},
                },
            }]}}}}
        result = _entity_logo("Q123", requester=requester)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["entity_name"], "Example Space Agency")
        self.assertEqual(result["attribution"], "Example Artist")
        self.assertEqual(result["license"], "CC BY-SA 4.0")
        self.assertEqual(result["license_url"], "https://creativecommons.org/licenses/by-sa/4.0/")
        self.assertTrue(any(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get("iiprop") == ["url|extmetadata"] for url in calls))

    def test_noncommercial_commons_file_is_excluded(self):
        def requester(url):
            if "Special:EntityData/Q123.json" in url:
                return {"entities": {"Q123": {
                    "labels": {"en": {"value": "Example Agency"}},
                    "claims": {"P154": [{"mainsnak": {"datavalue": {"value": "Restricted logo.svg"}}}]},
                }}}
            return {"query": {"pages": {"42": {"imageinfo": [{
                "thumburl": "https://upload.wikimedia.org/example/restricted.png",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY-NC-SA 4.0"},
                    "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-nc-sa/4.0/"},
                    "Artist": {"value": "Example Artist"},
                },
            }]}}}}
        result = _entity_logo("Q123", requester=requester)
        self.assertEqual(result["status"], "excluded")
        self.assertNotIn("logo_url", result)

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
            def fake(qid, data_dir=None):
                calls.append(qid)
                return {"status": "verified", "qid": qid, "entity_name": "Entity "+qid, "logo_url": "https://example.org/"+qid+".png"}
            result = load_spaceport_entity_logos("Q123;Q124", "Q123", data_dir=Path(folder), logo_loader=fake)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["owner"]["qid"], "Q123")
            self.assertEqual(result["operator"]["qid"], "Q123")
            self.assertEqual(calls, ["Q123"])

    def test_controller_logo_is_resolved_and_deduplicated(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            def fake(qid, data_dir=None):
                calls.append(qid)
                return {"status": "verified", "qid": qid, "entity_name": "Entity " + qid}
            result = load_spaceport_entity_logos(
                "Q123", "Q124", data_dir=Path(folder), logo_loader=fake, controller_qid="Q124"
            )
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["controller"]["qid"], "Q124")
            self.assertEqual(calls, ["Q123", "Q124"])

    def test_wikidata_spaceports_are_cached_and_bbox_filtered(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            payload = {"results": {"bindings": [
                {
                    "item": {"value": "http://www.wikidata.org/entity/Q123"},
                    "itemLabel": {"value": "Cape Canaveral Space Force Station"},
                    "coord": {"value": "Point(-80.58 28.56)"},
                    "countryLabel": {"value": "United States"},
                    "operator": {"value": "http://www.wikidata.org/entity/Q456"},
                    "operatorLabel": {"value": "United States Space Force"},
                    "owner": {"value": "http://www.wikidata.org/entity/Q789"},
                    "ownerLabel": {"value": "United States Government"},
                },
                {
                    "item": {"value": "http://www.wikidata.org/entity/Q999"},
                    "itemLabel": {"value": "Outside sample"},
                    "coord": {"value": "Point(10 50)"},
                },
            ]}}
            def requester():
                calls.append("query")
                return payload
            result = load_wikidata_spaceport_features(
                (-81, 27, -79, 30), data_dir=Path(folder), requester=requester
            )
            self.assertEqual(result["feature_count"], 1)
            feature = result["geojson"]["features"][0]
            self.assertEqual(feature["properties"]["wikidata"], "Q123")
            self.assertEqual(feature["properties"]["operator:wikidata"], "Q456")
            self.assertEqual(feature["properties"]["owner:wikidata"], "Q789")
            self.assertEqual(feature["geometry"]["coordinates"], [-80.58, 28.56])
            cached = load_wikidata_spaceports(
                data_dir=Path(folder), requester=lambda: self.fail("Fresh cache should be reused")
            )
            self.assertEqual(cached["status"], "cached")
            self.assertEqual(calls, ["query"])

    def test_empty_wikidata_result_does_not_overwrite_cached_spaceports(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "spaceports-wikidata.json"
            original = {"_cached_at": 0, "retrieved_at": "2026-12-01T00:00:00Z",
                        "items": [{"qid": "Q123", "name": "Cached launch site", "lon": 1.0, "lat": 2.0}]}
            path.write_text(json.dumps(original), encoding="utf-8")
            result = load_wikidata_spaceports(data_dir=Path(folder),
                requester=lambda: {"results": {"bindings": []}})
            self.assertEqual(result["status"], "stale")
            self.assertEqual(result["items"], original["items"])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), original)

    def test_wikidata_stale_cache_is_used_when_endpoint_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "spaceports-wikidata.json"
            path.write_text(json.dumps({
                "_cached_at": 0,
                "retrieved_at": "2026-12-01T00:00:00Z",
                "items": [{"qid": "Q123", "name": "Cached launch site", "lon": 1.0, "lat": 2.0}],
            }), encoding="utf-8")
            result = load_wikidata_spaceports(
                data_dir=Path(folder),
                requester=lambda: (_ for _ in ()).throw(RuntimeError("endpoint unavailable")),
            )
            self.assertEqual(result["status"], "stale")
            self.assertTrue(result["stale"])
            self.assertEqual(result["items"][0]["qid"], "Q123")

    def test_invalid_qid_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                load_spaceport_entity_logo("not-a-qid", data_dir=Path(folder), fetcher=lambda _qid: self.fail("Invalid QID should not call source"))


if __name__ == "__main__":
    unittest.main()
