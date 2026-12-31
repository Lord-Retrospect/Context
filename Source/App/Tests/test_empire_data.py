import tempfile
import unittest
from pathlib import Path

from empire_data import load_empire_details, load_wikidata_polity_details, verify_commons_emblem


def claim(qid, start=None, end=None):
    qualifiers = {}
    if start is not None:
        qualifiers["P580"] = [{"datavalue": {"value": {"time": f"+{start}-01-01T00:00:00Z"}}}]
    if end is not None:
        qualifiers["P582"] = [{"datavalue": {"value": {"time": f"+{end}-01-01T00:00:00Z"}}}]
    return {"rank": "normal", "mainsnak": {"datavalue": {"value": {"id": qid}}}, "qualifiers": qualifiers}


class EmpireDataTests(unittest.TestCase):
    def test_linked_wikidata_metadata_is_resolved_and_cached(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = {"relation": 0, "entity": 0, "labels": 0, "commons": 0, "wikipedia": 0}
            def relation(osm_id):
                calls["relation"] += 1
                return {"tags": {"name": "Example Empire", "wikidata": "Q123", "admin_level": "2", "start_date": "1800", "source:url": "https://example.org/source"}}
            def entity(qid):
                calls["entity"] += 1
                return {"entities": {"Q123": {
                    "labels": {"en": {"value": "Example Empire"}},
                    "descriptions": {"en": {"value": "A historical polity"}},
                    "aliases": {"en": [{"value": "The Example Realm"}]},
                    "claims": {
                        "P36": [claim("Q10", 1800, 1900), claim("Q11", 1901, 2000)],
                        "P35": [claim("Q20", 1900, 1995), claim("Q21", 1996, 2000)],
                        "P122": [claim("Q30", 1800, 2000)],
                        "P150": [claim("Q40", 1800, 2000)],
                        "P94": [{"mainsnak": {"datavalue": {"value": "Example coat.svg"}}, "qualifiers": {"P580": [{"datavalue": {"value": {"time": "+1800-01-01T00:00:00Z"}}}], "P582": [{"datavalue": {"value": {"time": "+2000-01-01T00:00:00Z"}}}]}}],
                    },
                    "sitelinks": {"enwiki": {"title": "Example Empire"}},
                }}}
            def labels(ids):
                calls["labels"] += 1
                return {qid: {"labels": {"en": {"value": "Label "+qid}}} for qid in ids}
            def commons(filename):
                calls["commons"] += 1
                return {"status": "verified", "license_eligible": True, "emblem_url": "https://upload.wikimedia.org/example/Example_coat.svg", "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/", "attribution": "Example artist", "commons_url": "https://commons.wikimedia.org/wiki/File:Example_coat.svg"}
            def wikipedia(title):
                calls["wikipedia"] += 1
                return {"status": "available", "extract": "A short historical overview from Wikipedia.", "url": "https://en.wikipedia.org/wiki/Example_Empire", "license": "CC BY-SA 4.0"}
            result = load_empire_details(999, 1991, data_dir=Path(folder), relation_fetcher=relation, entity_fetcher=entity, labels_fetcher=labels, commons_verifier=commons, wikipedia_fetcher=wikipedia)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["name"], "Example Empire")
            self.assertEqual(result["administrative_seat"], "Label Q11")
            self.assertEqual(result["head_of_state"], "Label Q20")
            self.assertEqual(result["government"], "Label Q30")
            self.assertEqual(result["subordinate_territories"], ["Label Q40"])
            self.assertIn("The Example Realm", result["aliases"])
            self.assertEqual(result["emblem_url"], "https://upload.wikimedia.org/example/Example_coat.svg")
            self.assertTrue(result["emblem_license_eligible"])
            self.assertEqual(result["emblem_license"], "CC BY-SA 4.0")
            self.assertEqual(result["emblem_attribution"], "Example artist")
            self.assertEqual(result["summary"], "A short historical overview from Wikipedia.")
            self.assertEqual(result["summary_source_license"], "CC BY-SA 4.0")
            self.assertEqual(result["summary_attribution"], "Wikipedia contributors")
            self.assertTrue(result["wikipedia_url"].endswith("/Example_Empire"))
            second = load_empire_details(999, 1991, data_dir=Path(folder), relation_fetcher=relation, entity_fetcher=entity, labels_fetcher=labels, commons_verifier=commons, wikipedia_fetcher=wikipedia)
            self.assertEqual(second["name"], result["name"])
            self.assertEqual(calls, {"relation": 1, "entity": 1, "labels": 1, "commons": 1, "wikipedia": 1})

    def test_english_wikidata_label_overrides_non_english_boundary_name(self):
        with tempfile.TemporaryDirectory() as folder:
            result = load_empire_details(
                1999, 1800, data_dir=Path(folder),
                relation_fetcher=lambda _id: {"tags": {
                    "name": "Империя Цин", "official_name": "Великая Цин",
                    "alt_name": "大清", "wikidata": "Q12345",
                }},
                entity_fetcher=lambda _qid: {"entities": {"Q12345": {
                    "labels": {"en": {"value": "Qing Empire"}},
                    "descriptions": {"en": {"value": "A Chinese imperial dynasty"}},
                    "aliases": {"en": [{"value": "Great Qing"}]},
                    "claims": {},
                }}},
                labels_fetcher=lambda _ids: {},
            )
            self.assertEqual(result["name"], "Qing Empire")
            self.assertEqual(result["historical_name"], "Qing Empire")
            self.assertEqual(result["name_language"], "en")
            self.assertEqual(result["source_name"], "Империя Цин")
            self.assertEqual(result["aliases"], ["Great Qing"])

    def test_cliopatria_wikidata_details_are_english_date_qualified_and_licensed(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = {"entity": 0, "labels": 0, "commons": 0, "wikipedia": 0}
            def entity(qid):
                calls["entity"] += 1
                return {"entities": {"Q500": {
                    "labels": {"en": {"value": "Example Kingdom"}},
                    "descriptions": {"en": {"value": "A historical kingdom"}},
                    "aliases": {"en": [{"value": "The Example Realm"}]},
                    "claims": {
                        "P36": [claim("Q10", 1800, 1900)],
                        "P35": [claim("Q20", 1800, 1850), claim("Q21", 1851, 1900)],
                        "P122": [claim("Q30", 1800, 1900)],
                        "P150": [claim("Q40", 1800, 1900)],
                        "P94": [{
                            "rank": "normal",
                            "mainsnak": {"datavalue": {"value": "Example arms.svg"}},
                            "qualifiers": {
                                "P580": [{"datavalue": {"value": {"time": "+1800-01-01T00:00:00Z"}}}],
                                "P582": [{"datavalue": {"value": {"time": "+1900-01-01T00:00:00Z"}}}],
                            },
                        }],
                    },
                    "sitelinks": {"enwiki": {"title": "Example Kingdom"}},
                }}}
            def labels(ids):
                calls["labels"] += 1
                return {qid: {"labels": {"en": {"value": "English " + qid}}} for qid in ids}
            def commons(filename):
                calls["commons"] += 1
                return {
                    "status": "verified", "license_eligible": True,
                    "emblem_url": "https://upload.wikimedia.org/example/Example_arms.svg",
                    "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                    "attribution": "Example artist", "commons_url": "https://commons.wikimedia.org/wiki/File:Example_arms.svg",
                }
            def wikipedia(title):
                calls["wikipedia"] += 1
                return {"status": "available", "extract": "An English historical overview.", "url": "https://en.wikipedia.org/wiki/Example_Kingdom", "license": "CC BY-SA 4.0"}
            result = load_wikidata_polity_details(
                "Q500", 1840, data_dir=Path(folder), entity_fetcher=entity,
                labels_fetcher=labels, commons_verifier=commons, wikipedia_fetcher=wikipedia,
            )
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["name"], "Example Kingdom")
            self.assertEqual(result["name_language"], "en")
            self.assertEqual(result["administrative_seat"], "English Q10")
            self.assertEqual(result["head_of_state"], "English Q20")
            self.assertEqual(result["government"], "English Q30")
            self.assertEqual(result["subordinate_territories"], ["English Q40"])
            self.assertEqual(result["summary"], "An English historical overview.")
            self.assertEqual(result["emblem_type"], "coat of arms")
            self.assertTrue(result["emblem_date_qualified"])
            self.assertTrue(result["emblem_license_eligible"])
            self.assertEqual(result["emblem_attribution"], "Example artist")
            cached = load_wikidata_polity_details(
                "Q500", 1840, data_dir=Path(folder),
                entity_fetcher=lambda _qid: (_ for _ in ()).throw(AssertionError("cache should be reused")),
            )
            self.assertEqual(cached["name"], result["name"])
            self.assertEqual(calls, {"entity": 1, "labels": 1, "commons": 1, "wikipedia": 1})

    def test_cliopatria_wikidata_details_reject_invalid_qid(self):
        with self.assertRaises(ValueError):
            load_wikidata_polity_details("not-a-qid", 1066)

    def test_relation_without_wikidata_returns_source_tags_without_inventing_ruler(self):
        with tempfile.TemporaryDirectory() as folder:
            result = load_empire_details(
                1000, 1991, name="Unlinked polity", data_dir=Path(folder),
                relation_fetcher=lambda _id: {"tags": {"name": "Unlinked polity", "capital": "Example City"}},
                entity_fetcher=lambda _qid: self.fail("No Wikidata request should be made"),
                labels_fetcher=lambda _ids: self.fail("No label request should be made"),
            )
            self.assertEqual(result["name"], "Unlinked polity")
            self.assertIsNone(result["administrative_seat"])
            self.assertIsNone(result["head_of_state"])
            self.assertIsNone(result["wikidata_id"])

    def test_undated_capital_ruler_government_and_heraldry_are_not_claimed_for_selected_year(self):
        with tempfile.TemporaryDirectory() as folder:
            payload = {"entities": {"Q124": {
                "labels": {"en": {"value": "Undated Empire"}},
                "claims": {
                    "P36": [claim("Q10")], "P35": [claim("Q20")], "P122": [claim("Q30")],
                    "P94": [{"mainsnak": {"datavalue": {"value": "Undated coat.svg"}}}],
                },
            }}}
            result = load_empire_details(
                1002, 1991, data_dir=Path(folder),
                relation_fetcher=lambda _id: {"tags": {"name": "Undated Empire", "wikidata": "Q124"}},
                entity_fetcher=lambda _qid: payload,
                labels_fetcher=lambda ids: {qid: {"labels": {"en": {"value": qid}}} for qid in ids},
            )
            self.assertIsNone(result["administrative_seat"])
            self.assertIsNone(result["head_of_state"])
            self.assertIsNone(result["government"])
            self.assertIsNone(result["emblem_url"])
            self.assertFalse(result.get("heraldry_date_qualified", False))

    def test_legacy_cache_without_verified_heraldry_schema_is_reloaded(self):
        import json
        import time
        with tempfile.TemporaryDirectory() as folder:
            cache_dir = Path(folder) / "empire"
            cache_dir.mkdir(parents=True)
            (cache_dir / "1004-1991.json").write_text(json.dumps({
                "_cached_at": time.time(),
                "status": "ok",
                "license_eligible": True,
                "emblem_url": "https://commons.wikimedia.org/wiki/Special:FilePath/Unverified.svg",
            }), encoding="utf-8")
            result = load_empire_details(
                1004, 1991, data_dir=Path(folder),
                relation_fetcher=lambda _id: {"tags": {"name": "Legacy cache boundary"}},
            )
            self.assertIsNone(result["historical_name"])
            self.assertEqual(result["source_name"], "Legacy cache boundary")
            self.assertEqual(result["name_language"], "source")
            self.assertIsNone(result["emblem_url"])
            self.assertEqual(result["cache_schema_version"], 4)

    def test_unlicensed_commons_emblem_is_withheld_without_excluding_open_boundary(self):
        with tempfile.TemporaryDirectory() as folder:
            payload = {"entities": {"Q125": {
                "labels": {"en": {"value": "Open Boundary"}},
                "claims": {"P94": [{"mainsnak": {"datavalue": {"value": "Restricted coat.svg"}}, "qualifiers": {"P580": [{"datavalue": {"value": {"time": "+1800-01-01T00:00:00Z"}}}]}}]},
            }}}
            result = load_empire_details(
                1003, 1991, data_dir=Path(folder),
                relation_fetcher=lambda _id: {"tags": {"name": "Open Boundary", "wikidata": "Q125"}},
                entity_fetcher=lambda _qid: payload,
                labels_fetcher=lambda ids: {qid: {"labels": {"en": {"value": qid}}} for qid in ids},
                commons_verifier=lambda _filename: {"status": "excluded", "license_eligible": False, "license": "CC BY-NC-SA 4.0", "reason": "Non-commercial licence"},
            )
            self.assertTrue(result["license_eligible"])
            self.assertFalse(result["emblem_license_eligible"])
            self.assertIsNone(result["emblem_url"])
            self.assertEqual(result["emblem_status"], "excluded")

    def test_commons_emblem_verifier_requires_reusable_license_and_attribution(self):
        from empire_data import verify_commons_emblem
        def requester(_url):
            return {"query": {"pages": {"1": {"imageinfo": [{
                "thumburl": "https://upload.wikimedia.org/example/coat.png",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Coat.svg",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY-SA 4.0"},
                    "LicenseUrl": {"value": '<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>'},
                    "Artist": {"value": "Example artist"},
                },
            }]}}}}
        result = verify_commons_emblem("Coat.svg", requester=requester)
        self.assertEqual(result["status"], "verified")
        self.assertTrue(result["license_eligible"])
        self.assertEqual(result["attribution"], "Example artist")
        def no_attribution(_url):
            payload = requester(_url)
            payload["query"]["pages"]["1"]["imageinfo"][0]["extmetadata"]["Artist"]["value"] = ""
            return payload
        excluded = verify_commons_emblem("Coat.svg", requester=no_attribution)
        self.assertEqual(excluded["status"], "excluded")
        self.assertFalse(excluded["license_eligible"])

    def test_noncommercial_feature_is_excluded_before_wikidata_lookup(self):
        with tempfile.TemporaryDirectory() as folder:
            result = load_empire_details(
                1001, 1991, data_dir=Path(folder),
                relation_fetcher=lambda _id: {"tags": {"name": "Restricted boundary", "license": "CC BY-NC-SA"}},
                entity_fetcher=lambda _qid: self.fail("Restricted feature must not trigger Wikidata reuse"),
                labels_fetcher=lambda _ids: self.fail("Restricted feature must not trigger label reuse"),
            )
            self.assertEqual(result["status"], "excluded")
            self.assertFalse(result["license_eligible"])
            self.assertIn("licence", result["excluded_reason"])

    def test_bce_historical_details_are_accepted_and_cached(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = {"relation": 0}
            def relation(_osm_id):
                calls["relation"] += 1
                return {"tags": {"name": "Persia", "license": "CC0"}}
            first = load_empire_details(2692870, -91, name="Persia", data_dir=Path(folder), relation_fetcher=relation)
            second = load_empire_details(2692870, -91, name="Persia", data_dir=Path(folder), relation_fetcher=relation)
            self.assertEqual(first["year"], -91)
            self.assertEqual(first["name"], "Persia")
            self.assertEqual(first["status"], "partial")
            self.assertEqual(second["year"], -91)
            self.assertEqual(calls["relation"], 1)
            self.assertTrue((Path(folder) / "empire" / "2692870--91.json").is_file())

    def test_bce_wikidata_time_qualifiers_are_supported(self):
        from empire_data import _year_from_time
        self.assertEqual(_year_from_time("-00000000753-01-01T00:00:00Z"), -753)
        self.assertEqual(_year_from_time("+00000001991-01-01T00:00:00Z"), 1991)

    def test_no_derivatives_and_copyright_only_records_are_excluded(self):
        with tempfile.TemporaryDirectory() as folder:
            for index, tags in enumerate((
                {"license": "CC BY-ND 4.0", "wikidata": "Q123"},
                {"copyright": "Copyright holder; no licence stated", "wikidata": "Q123"},
            )):
                called = []
                result = load_empire_details(
                    2002 + index, 1991, data_dir=Path(folder),
                    relation_fetcher=lambda _id, tags=tags: {"tags": tags},
                    entity_fetcher=lambda _qid: called.append(_qid) or {"entities": {}},
                )
                self.assertFalse(result["license_eligible"])
                self.assertEqual(called, [])

    def test_malformed_provider_json_is_an_upstream_failure_not_invalid_user_input(self):
        from empire_data import _request_json
        from unittest.mock import patch
        class Response:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, _limit):
                return b"<html>upstream maintenance</html>"
        with patch("empire_data.urllib.request.urlopen", return_value=Response()):
            with self.assertRaisesRegex(RuntimeError, "provider returned malformed JSON"):
                _request_json("https://example.invalid/overpass")

    def test_invalid_relation_and_year_are_rejected(self):
        with self.assertRaises(ValueError):
            load_empire_details(0, 1991)
        with self.assertRaises(ValueError):
            load_empire_details(1, 3000)


if __name__ == "__main__":
    unittest.main()
