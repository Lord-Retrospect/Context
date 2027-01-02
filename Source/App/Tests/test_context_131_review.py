import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import global_data
import server

APP = (Path(__file__).resolve().parents[1] / "app.js").read_text(encoding="utf-8")


def fake_fetch(url, **_):
    unit = "cubic meters" if "fossil-fuels" in url else "terawatt-hours"
    if ".metadata.json" in url:
        return json.dumps({"columns": {"c": {"unit": unit}}}).encode()
    if "fossil-fuels" in url:
        return b"Entity,Code,Year,Oil\nWorld,OWID_WRL,2021,1000000\n"
    if "metric=demand" in url:
        return b"Entity,Code,Year,Electricity demand\nWorld,OWID_WRL,2025,2\n"
    return (b"Entity,Code,Year,Other renewables,Bioenergy,Solar,Wind,Hydropower,Nuclear,Gas,Oil,Coal\n"
            b"World,OWID_WRL,2025,1,1,1,1,1,2,2,2,2\n")


class EnergyCounters(unittest.TestCase):
    def test_published_headers_and_units_produce_all_four_counters(self):
        with mock.patch.object(server, "fetch_bytes", fake_fetch):
            data = server.load_operational_energy_counters()
        values = {key: item["value"] for key, item in data["items"].items()}
        self.assertEqual(values, {"renewable_generation_kwh": 5_000_000_000,
                                  "nonrenewable_generation_kwh": 8_000_000_000,
                                  "electricity_consumption_kwh": 2_000_000_000,
                                  "oil_reserves_barrels": 6_289_811})
        for key in values:  # the browser counter ids must map onto these keys
            self.assertIn("'" + key.replace("_", "-") + "'", APP)
        self.assertIn("id.replace(/-/g,'_')", APP)

    def test_unexpected_unit_is_refused(self):
        def wrong(url, **kwargs):
            if ".metadata.json" in url:
                return b'{"columns":{"c":{"unit":"tonnes"}}}'
            return fake_fetch(url, **kwargs)
        with mock.patch.object(server, "fetch_bytes", wrong):
            self.assertEqual(server.load_operational_energy_counters()["items"], {})


class LargePackageDeletion(unittest.TestCase):
    def test_deletes_a_package_with_more_features_than_sqlite_parameters(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder)
            features = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [i % 300 / 10, i // 300 / 10]},
                         "properties": {"source_id": str(i), "name": str(i)}} for i in range(260_000)]
            global_data.initialize_global_cache(data_dir)
            global_data.upsert_global_features("energy-solar", {"type": "FeatureCollection", "features": features},
                                               data_dir=data_dir, dataset_id="osm:big")
            global_data.upsert_global_features("energy-solar", {"type": "FeatureCollection", "features": features[:5]},
                                               data_dir=data_dir, dataset_id="osm:other")
            import sqlite3
            with sqlite3.connect(global_data._db_path(data_dir)) as db:
                required = [row[1] for row in db.execute("PRAGMA table_info(global_sync_state)") if row[3] or row[5]]
                values = {name: "osm:big" if name == "dataset_id" else 0 for name in set(required) | {"dataset_id"}}
                db.execute(f"INSERT OR REPLACE INTO global_sync_state({','.join(values)}) VALUES({','.join('?' * len(values))})",
                           list(values.values()))
            result = global_data.delete_global_dataset("osm:big", data_dir)
            self.assertEqual(result["removed_features"], 259_995)


if __name__ == "__main__":
    unittest.main()
