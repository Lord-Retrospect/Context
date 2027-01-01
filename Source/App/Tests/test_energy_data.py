import tempfile
import unittest
from pathlib import Path

from energy_data import load_wikidata_nuclear_plants, nuclear_plant_feature_collection


def binding(value, datatype="http://www.w3.org/2001/XMLSchema#string"):
    return {"type": "literal", "value": value, "datatype": datatype}


def uri(value):
    return {"type": "uri", "value": value}


class WikidataNuclearPlantTests(unittest.TestCase):
    def test_global_nuclear_catalogue_merges_rows_caches_and_builds_geojson(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = {"count": 0}
            def requester():
                calls["count"] += 1
                return {"results": {"bindings": [
                    {
                        "item": uri("http://www.wikidata.org/entity/Q1739486"),
                        "itemLabel": binding("Turkey Point Nuclear Generating Station"),
                        "coord": binding("Point(-80.55 25.5)", "http://www.opengis.net/ont/geosparql#wktLiteral"),
                        "country": uri("http://www.wikidata.org/entity/Q30"),
                        "countryLabel": binding("United States of America"),
                        "operator": uri("http://www.wikidata.org/entity/Q123"),
                        "operatorLabel": binding("Florida Power & Light"),
                        "inception": binding("+1972-01-01T00:00:00Z", "http://www.w3.org/2001/XMLSchema#dateTime"),
                        "capacity": binding("2.3E9", "http://www.w3.org/2001/XMLSchema#decimal"),
                    },
                    {
                        "item": uri("http://www.wikidata.org/entity/Q1739486"),
                        "itemLabel": binding("Turkey Point Nuclear Generating Station"),
                        "coord": binding("Point(-80.55 25.5)", "http://www.opengis.net/ont/geosparql#wktLiteral"),
                        "owner": uri("http://www.wikidata.org/entity/Q456"),
                        "ownerLabel": binding("NextEra Energy"),
                        "serviceEntry": binding("+1972-12-01T00:00:00Z", "http://www.w3.org/2001/XMLSchema#dateTime"),
                    },
                ]}}
            catalogue = load_wikidata_nuclear_plants(Path(folder), requester=requester)
            self.assertEqual(catalogue["record_count"], 1)
            record = catalogue["records"][0]
            self.assertEqual(record["qid"], "Q1739486")
            self.assertEqual(record["name"], "Turkey Point Nuclear Generating Station")
            self.assertEqual(record["country"], "United States of America")
            self.assertEqual(record["operator"], "Florida Power & Light")
            self.assertEqual(record["owner"], "NextEra Energy")
            self.assertEqual(record["capacity"], "2300 MW")
            self.assertEqual(record["longitude"], -80.55)
            self.assertEqual(record["latitude"], 25.5)

            collection = nuclear_plant_feature_collection((-81, 25, -80, 26), Path(folder))
            self.assertEqual(collection["records"], 1)
            feature = collection["features"][0]
            self.assertEqual(feature["properties"]["layer"], "energy-nuclear")
            self.assertEqual(feature["properties"]["name:en"], "Turkey Point Nuclear Generating Station")
            self.assertEqual(feature["properties"]["operator:en"], "Florida Power & Light")
            self.assertEqual(feature["properties"]["wikidata"], "Q1739486")
            self.assertEqual(feature["properties"]["license"], "CC0 1.0")
            self.assertEqual(calls["count"], 1)

            outside = nuclear_plant_feature_collection((10, 10, 11, 11), Path(folder))
            self.assertEqual(outside["records"], 0)

    def test_invalid_or_missing_coordinates_are_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            result = load_wikidata_nuclear_plants(
                Path(folder),
                requester=lambda: {"results": {"bindings": [{
                    "item": uri("http://www.wikidata.org/entity/Q999"),
                    "itemLabel": binding("No coordinate plant"),
                    "coord": binding("not a point", "http://www.opengis.net/ont/geosparql#wktLiteral"),
                }]}},
            )
            self.assertEqual(result["record_count"], 0)


if __name__ == "__main__":
    unittest.main()
