import json
import ssl
import sys
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bulk_acquisition as bulk
import global_data
import global_master
import netutil


def item(i, parent=None):
    return {"id": i, "name": i, "url": i, "parent_id": parent}


class PlanTests(unittest.TestCase):
    def test_descends_only_into_oversized_and_skips_composites(self):
        rows = [item("europe"), item("france", "europe"), item("alps", "europe"), item("us", "na"),
                item("na"), item("us/texas", "na"), item("asia"), item("sea", "europe")]
        sizes = {"europe": 30, "france": 4, "na": 20, "us": 11, "us/texas": 1, "asia": 12}
        chosen, unavailable = global_master.select_extracts(rows, sizes.get, ceiling=9)
        self.assertEqual([r["id"] for r in chosen], ["france", "us/texas"])
        self.assertEqual([r["id"] for r in unavailable], ["asia"])


class TlsTests(unittest.TestCase):
    def test_retries_certificate_failure_with_a_verified_context(self):
        failure = urllib.error.URLError("[SSL: CERTIFICATE_VERIFY_FAILED]")
        with mock.patch("urllib.request.urlopen", side_effect=[failure, "ok"]) as opener:
            self.assertEqual(netutil.urlopen("https://example.invalid"), "ok")
        self.assertEqual(opener.call_args.kwargs["context"].verify_mode, ssl.CERT_REQUIRED)


class MasterRunTests(unittest.TestCase):
    def test_one_failure_does_not_stop_others_and_completed_are_not_repeated(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            point = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]},
                     "properties": {"source_id": "a"}}
            supplements = [("s", "Spaceports", "ports-spaceports", "Wikidata", lambda: [point])]
            plan = {"extracts": [{"id": "bad", "name": "bad", "url": "u", "size_bytes": 1},
                                 {"id": "good", "name": "good", "url": "g", "size_bytes": 1}],
                    "unavailable": [], "download_bytes": 2}
            global_data._atomic_json(directory / global_master.PLAN_NAME, plan)

            def download(url, destination, expected, progress):
                if url == "u":
                    raise ValueError("boom")
                progress(1)
                return 1, "x"

            imported = {"dataset_feature_count": 3, "objects_skipped": 0}
            usage = mock.Mock(free=10 ** 12)
            with mock.patch.object(bulk, "_download_resumable", side_effect=download) as fetch, \
                    mock.patch.object(bulk, "_remote_md5", return_value="v"), \
                    mock.patch.object(bulk, "_verify_md5", return_value={"status": "passed"}), \
                    mock.patch.object(bulk, "import_pbf", return_value=imported), \
                    mock.patch("shutil.disk_usage", return_value=usage):
                for expected_calls in (2, 3):
                    self.assertEqual(global_master.start(directory, True, supplements)["status"], "started")
                    global_master._worker.join(10)
                    self.assertEqual(fetch.call_count, expected_calls)
            state = global_master.status(directory)
            self.assertEqual(state["status"], "completed_with_errors")
            self.assertEqual({d["id"]: d["status"] for d in state["datasets"]},
                             {"s": "complete", "bad": "failed", "good": "complete"})


if __name__ == "__main__":
    unittest.main()
