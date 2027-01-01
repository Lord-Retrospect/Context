import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import size_estimates


class SizeEstimateTests(unittest.TestCase):
    def test_unknown_is_never_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            result = size_estimates.estimate("a", ["u"], Path(folder), lambda url: None)
            self.assertEqual(result["status"], "unavailable")
            self.assertNotIn("bytes", result)
            self.assertEqual(size_estimates.estimate("b", [], Path(folder))["status"], "unavailable")

    def test_failed_refresh_keeps_earlier_measurement(self):
        def broken(url):
            raise TimeoutError()
        with tempfile.TemporaryDirectory() as folder:
            size_estimates.estimate("a", ["u", "v"], Path(folder), lambda url: 10)
            result = size_estimates.estimate("a", ["u", "v"], Path(folder), broken)
            self.assertEqual((result["bytes"], result["stale"]), (20, True))
            self.assertEqual(size_estimates.load(Path(folder))["a"]["bytes"], 20)


if __name__ == "__main__":
    unittest.main()
