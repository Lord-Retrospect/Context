import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import naval_assets


class NavalAssetTests(unittest.TestCase):
    def test_supplied_icon_catalogue_matches_every_classification(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] / "assets" / "icons" / "naval" / "manifest.json").read_text(encoding="utf-8"))
        required = {item["icon"] for group in naval_assets.CLASSIFICATIONS for item in group["items"]}
        self.assertTrue(required.issubset(set(manifest)))
        self.assertEqual(len(naval_assets.CLASSIFICATIONS), 8)
        self.assertEqual(sum(len(group["items"]) for group in naval_assets.CLASSIFICATIONS), 37)

    def test_builtin_washington_and_documented_historical_formation(self):
        with tempfile.TemporaryDirectory() as folder:
            result = naval_assets.catalogue(Path(folder), "Washington")
            self.assertEqual(len(result["vessels"]), 1)
            vessel = result["vessels"][0]
            self.assertEqual(vessel["hull_number"], "CVN-73")
            self.assertIsNone(vessel["position"])
            formation = result["formations"][0]
            self.assertEqual(formation["formation_type"], "Carrier Strike Group")
            self.assertIn("usn-cvn-73", formation["members"])
            self.assertIsNone(formation["flagship_id"])
            self.assertIn("usn-cvn-73", formation["member_roles"])
            self.assertIn("flagship status not explicitly confirmed", formation["member_roles"]["usn-cvn-73"])
            self.assertFalse(result["status"]["global_coverage"])
            self.assertEqual(result["status"]["position_count"], 0)

    def test_recent_or_unattributed_positions_are_rejected(self):
        now = datetime.now(timezone.utc)
        record = {
            "id": "test-ship", "name": "Test Ship", "hull_number": "T-1",
            "country_code": "GB", "category_key": "surface-combatants",
            "icon_key": "destroyer", "sources": [{"name": "Test", "url": "https://www.noaa.gov/test"}],
            "position": {"latitude": 1.0, "longitude": 2.0,
                         "observed_at": (now - timedelta(hours=1)).isoformat(),
                         "position_kind": "delayed", "sources": [{"name": "Test", "url": "https://www.noaa.gov/test"}]},
        }
        with self.assertRaisesRegex(ValueError, "at least 24 hours old"):
            naval_assets._validate_vessel(record)
        record["position"]["observed_at"] = (now - timedelta(days=2)).isoformat()
        record["position"]["sources"] = []
        with self.assertRaisesRegex(ValueError, "own source provenance"):
            naval_assets._validate_vessel(record)

    def test_unknown_nationality_is_allowed_without_inventing_a_flag(self):
        record = {"id": "unknown-nationality", "name": "Unclassified Vessel", "hull_number": "U-1",
                  "country_code": None, "category_key": "special-purpose-naval-vessels",
                  "icon_key": "training-vessel",
                  "sources": [{"name": "Official record", "url": "https://www.navy.example/record"}]}
        naval_assets._validate_vessel(record)
        self.assertIsNone(record["country_code"])

    def test_import_preserves_existing_position_and_merges_provenance(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            def vessel(observed, source_name="Navy"):
                return {"id": "merge-ship", "name": "Merge Ship", "hull_number": "M-1",
                        "country_code": "GB", "category_key": "surface-combatants",
                        "icon_key": "destroyer",
                        "sources": [{"name": source_name, "url": "https://www.navy.example/" + source_name.lower().replace(" ", "-")}],
                        "position": {"latitude": 1.0, "longitude": 2.0,
                                     "observed_at": observed, "position_kind": "historical",
                                     "source_name": "NOAA AccessAIS",
                                     "sources": [{"name": "NOAA AccessAIS", "url": "https://coast.noaa.gov/accessais/"}]}}
            old_time = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            newer_time = (datetime.now(timezone.utc) - timedelta(days=20)).isoformat()
            older_time = (datetime.now(timezone.utc) - timedelta(days=25)).isoformat()
            naval_assets.import_bundle(data, {"vessels": [vessel(old_time)]})
            naval_assets.import_bundle(data, {"vessels": [vessel(newer_time, "NVR")]})
            current = next(item for item in naval_assets.catalogue(data)["vessels"] if item["id"] == "merge-ship")
            self.assertEqual(current["position"]["observed_at"], newer_time)
            self.assertEqual({item["name"] for item in current["sources"]}, {"Navy", "NVR"})
            naval_assets.import_bundle(data, {"vessels": [vessel(older_time, "Old register")]})
            current = next(item for item in naval_assets.catalogue(data)["vessels"] if item["id"] == "merge-ship")
            self.assertEqual(current["position"]["observed_at"], newer_time)
            self.assertIn("Old register", {item["name"] for item in current["sources"]})

    def test_importing_builtin_vessel_preserves_verified_identity_and_history(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            record = {"id": "usn-ddg-90", "name": "USS Chafee", "hull_number": "DDG-90",
                      "country_code": None, "category_key": "surface-combatants",
                      "icon_key": "destroyer", "vessel_class": None, "mmsi": "123456789",
                      "sources": [{"name": "Additional official record",
                                   "url": "https://www.navy.example/ddg-90"}]}
            naval_assets.import_bundle(data, {"vessels": [record]})
            vessel = next(item for item in naval_assets.catalogue(data)["vessels"] if item["id"] == "usn-ddg-90")
            self.assertEqual(vessel["country_code"], "US")
            self.assertEqual(vessel["vessel_class"], "Arleigh Burke-class")
            self.assertIn("usn-csg-9-2015", vessel["formation_memberships"])
            self.assertEqual(vessel["mmsi"], "123456789")
            self.assertIn("Additional official record", {item["name"] for item in vessel["sources"]})

    def test_distinct_historical_formation_dates_cannot_overwrite_each_other(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            vessel = {"id": "history-ship", "name": "History Ship", "hull_number": "H-1",
                      "country_code": "GB", "category_key": "surface-combatants",
                      "icon_key": "destroyer", "formation_memberships": ["history-formation"],
                      "sources": [{"name": "Navy", "url": "https://www.navy.example/history"}]}
            def formation(date):
                return {"id": "history-formation", "name": "Historical Formation",
                        "formation_type": "Carrier Strike Group", "country_code": "GB",
                        "flagship_id": None, "members": ["history-ship"], "observed_on": date,
                        "sources": [{"name": "Navy", "url": "https://www.navy.example/history"}]}
            naval_assets.import_bundle(data, {"vessels": [vessel], "formations": [formation("2015-11-14")]})
            with self.assertRaisesRegex(ValueError, "distinct IDs for distinct dates"):
                naval_assets.import_bundle(data, {"vessels": [vessel], "formations": [formation("2016-11-14")]})
            current = next(item for item in naval_assets.catalogue(data)["formations"] if item["id"] == "history-formation")
            self.assertEqual(current["observed_on"], "2015-11-14")

    def test_mmsi_is_validated_when_supplied(self):
        record = {"id": "test-ship", "name": "Test Ship", "hull_number": "T-1",
                  "country_code": "GB", "category_key": "surface-combatants",
                  "icon_key": "destroyer", "mmsi": "123",
                  "sources": [{"name": "Test", "url": "https://www.noaa.gov/test"}]}
        with self.assertRaisesRegex(ValueError, "MMSI must be a nine-digit"):
            naval_assets._validate_vessel(record)

    def test_only_explicitly_historical_positions_enter_geojson(self):
        with tempfile.TemporaryDirectory() as folder:
            observed = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            bundle = {
                "vessels": [{
                    "id": "test-ship", "name": "Test Ship", "hull_number": "T-1",
                    "country_code": "GB", "category_key": "surface-combatants",
                    "icon_key": "destroyer", "vessel_type": "Destroyer",
                    "sources": [{"name": "NOAA", "url": "https://www.noaa.gov/test"}],
                    "position": {"latitude": 1.0, "longitude": 2.0, "observed_at": observed,
                                 "position_kind": "historical", "source_name": "NOAA AccessAIS",
                                 "sources": [{"name": "NOAA AccessAIS", "url": "https://coast.noaa.gov/accessais/"}]},
                }],
                "formations": [],
            }
            naval_assets.import_bundle(Path(folder), bundle)
            result = naval_assets.geojson(Path(folder), (0.0, 0.0, 3.0, 3.0), {"surface-combatants"})
            self.assertEqual(len(result["features"]), 1)
            self.assertEqual(result["features"][0]["properties"]["position_kind"], "historical")
            self.assertEqual(result["features"][0]["properties"]["hull_number"], "T-1")

    def test_historical_formation_membership_is_not_assumed_current(self):
        def bundle(observed):
            return {
                "vessels": [{
                    "id": "test-ship", "name": "Test Ship", "hull_number": "T-1",
                    "country_code": "GB", "category_key": "surface-combatants",
                    "icon_key": "destroyer", "formation_memberships": ["test-formation"],
                    "sources": [{"name": "Navy", "url": "https://www.navy.example/test"}],
                    "position": {"latitude": 1.0, "longitude": 2.0, "observed_at": observed,
                                 "position_kind": "historical", "source_name": "Navy",
                                 "sources": [{"name": "Navy", "url": "https://www.navy.example/test"}]},
                }],
                "formations": [{
                    "id": "test-formation", "name": "Test Formation", "formation_type": "Carrier Strike Group",
                    "country_code": "GB", "flagship_id": None, "members": ["test-ship"],
                    "observed_on": "2015-11-14", "sources": [{"name": "Navy", "url": "https://www.navy.example/test"}],
                }],
            }
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            naval_assets.import_bundle(data, bundle("2015-11-14T12:00:00+00:00"))
            historical = naval_assets.geojson(data)["features"][0]
            self.assertEqual(historical["properties"]["formation_id"], "test-formation")
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            naval_assets.import_bundle(data, bundle("2024-01-01T12:00:00+00:00"))
            later = naval_assets.geojson(data)["features"][0]
            self.assertIsNone(later["properties"]["formation_id"])

    def test_import_rejects_inconsistent_formation_membership(self):
        with tempfile.TemporaryDirectory() as folder:
            vessel = {"id": "test-ship", "name": "Test Ship", "hull_number": "T-1",
                      "country_code": "GB", "category_key": "surface-combatants",
                      "icon_key": "destroyer", "formation_memberships": ["test-formation"],
                      "sources": [{"name": "Navy", "url": "https://www.navy.example/test"}]}
            formation = {"id": "test-formation", "name": "Test Formation",
                         "formation_type": "Carrier Strike Group", "country_code": "GB",
                         "flagship_id": None, "members": ["usn-cvn-73"],
                         "observed_on": "2015-11-14",
                         "sources": [{"name": "Navy", "url": "https://www.navy.example/test"}]}
            with self.assertRaisesRegex(ValueError, "conflicts with the formation member list"):
                naval_assets.import_bundle(Path(folder), {"vessels": [vessel], "formations": [formation]})

    def test_noaa_coverage_and_licence_limits_are_explicit(self):
        source = next(item for item in naval_assets.SOURCE_REGISTER if "NOAA" in item["name"])
        self.assertIn("CC0 1.0", source["licence"])
        self.assertIn("U.S. coastal waters", source["coverage"])
        self.assertIn("no live feed", source["limitation"])
        self.assertIn("user email", source["method"])
        self.assertTrue(all(item.get("update_frequency") for item in naval_assets.SOURCE_REGISTER))

    def test_excluded_commercial_sources_are_not_in_the_approved_register(self):
        names = " ".join(item["name"] for item in naval_assets.SOURCE_REGISTER)
        for excluded in naval_assets.EXCLUDED_SOURCES:
            self.assertNotIn(excluded, names)


if __name__ == "__main__":
    unittest.main()
