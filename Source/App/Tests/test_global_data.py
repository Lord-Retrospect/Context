import tempfile
import unittest
from pathlib import Path

from global_data import (
    TAG_REGISTER,
    acquisition_not_included_response,
    build_preflight,
    read_preflight,
)


class GlobalDataPreflightTests(unittest.TestCase):
    def test_preflight_reports_counts_as_bounds_not_byte_estimates(self):
        with tempfile.TemporaryDirectory() as folder:
            def fake_counts():
                return {
                    "counts": {"industrial=data_centre": 120, "aeroway=spaceport": 4},
                    "data_until": "2026-12-28",
                    "response_bytes": 512,
                }
            result = build_preflight(Path(folder), count_fetcher=fake_counts)
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["matched_object_count_lower_bound"], 120)
            self.assertEqual(result["matched_object_count_upper_bound"], 124)
            self.assertIsNone(result["download_size_bytes"])
            self.assertIsNone(result["final_database_bytes"])
            self.assertGreater(result["available_disk_bytes"], 0)
            self.assertFalse(result["download_started"])
            self.assertTrue(result["user_approval_required"])
            self.assertEqual(read_preflight(Path(folder))["tag_counts"], fake_counts()["counts"])

    def test_unavailable_taginfo_is_reported_without_fabricated_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            def fail():
                raise TimeoutError("source timed out")
            result = build_preflight(Path(folder), count_fetcher=fail)
            self.assertEqual(result["status"], "unavailable")
            self.assertIsNone(result["matched_object_count_lower_bound"])
            self.assertIsNone(result["download_size_bytes"])
            self.assertFalse(result["bulk_download_started"])
            self.assertIn("TimeoutError", result["source_error"])

    def test_bulk_acquisition_is_fail_closed_for_12_candidate(self):
        payload, status = acquisition_not_included_response()
        self.assertEqual(status, 409)
        self.assertEqual(payload["code"], "bulk_acquisition_not_included")
        self.assertFalse(payload["download_started"])

    def test_tag_register_has_spaceport_and_approved_core_categories(self):
        tags = {(key, value) for _, key, value in TAG_REGISTER}
        self.assertIn(("aeroway", "spaceport"), tags)
        self.assertIn(("industrial", "data_centre"), tags)
        self.assertIn(("barrier", "border_control"), tags)


if __name__ == "__main__":
    unittest.main()
