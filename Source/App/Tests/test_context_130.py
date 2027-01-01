import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import empire_data
import global_master


def failing(message, calls):
    def requester(url):
        calls.append(url)
        raise RuntimeError(message) if message != "timeout" else TimeoutError()
    return requester


class TimelineResilienceTests(unittest.TestCase):
    def test_global_infrastructure_preflight_covers_six_continents(self):
        regions = global_master.SAMPLE_PREFLIGHT_REGIONS
        self.assertEqual(len(regions), 6)
        labels = " ".join(name for name, _ in regions)
        for continent in ("Africa", "Asia", "Europe", "North America", "South America", "Oceania"):
            self.assertIn(continent, labels)

    def test_no_cache_failures_are_structured_and_backed_off(self):
        for message, minimum in (("HTTP 404", 3000), ("HTTP 502", 1), ("HTTP 429", 1), ("timeout", 1)):
            with tempfile.TemporaryDirectory() as folder:
                calls = []
                first = empire_data.load_cliopatria_timeline(Path(folder), failing(message, calls))
                second = empire_data.load_cliopatria_timeline(Path(folder), failing(message, calls))
                self.assertEqual(first["status"], "unavailable")
                self.assertEqual(first["segments"], [])
                self.assertGreaterEqual(first["retry_after_seconds"], minimum)
                self.assertEqual(second["status"], "unavailable")
                self.assertEqual(len(calls), 1)

    def test_stale_cache_survives_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empire" / "cliopatria-timeline.json"
            path.parent.mkdir(parents=True)
            text = '{"status": "live", "segments": [{"name": "Fixture"}]}'
            path.write_text(text, encoding="utf-8")
            os.utime(path, (0, 0))
            result = empire_data.load_cliopatria_timeline(Path(folder), failing("HTTP 404", []))
            self.assertEqual(result["status"], "stale")
            self.assertEqual(result["segments"][0]["name"], "Fixture")
            self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_every_request_stays_under_the_url_limit(self):
        urls = []

        def requester(url):
            urls.append(url)
            if "outStatistics" in url:
                return {"features": [{"attributes": {"Year": -3000 + i, "MaxArea": 12345678.5}} for i in range(300)]}
            return {"features": [{"attributes": {"Year": 1, "Name": "x", "AreaSqKM": 5}}]}

        with tempfile.TemporaryDirectory() as folder:
            empire_data.load_cliopatria_timeline(Path(folder), requester)
        self.assertGreater(len(urls), 2)
        self.assertLess(max(map(len, urls)), 2000)


if __name__ == "__main__":
    unittest.main()
