from __future__ import annotations

import ssl
import tempfile
import unittest
from pathlib import Path

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server


class NaturalEventsPersistentCacheTests(unittest.TestCase):
    def sample_payload(self):
        return {
            "status": "live",
            "source": "NASA EONET",
            "retrieved_at": "2026-12-29T00:00:00Z",
            "count": 1,
            "items": [{"id": "EONET_TEST", "title": "Test event", "lat": 25.0, "lon": -80.0}],
        }

    def test_live_payload_is_persisted_and_reused_within_ttl(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            def loader():
                calls.append("live")
                return self.sample_payload()
            first = server.load_natural_events_cached(Path(folder), loader=loader, now=1000)
            self.assertEqual(first["cache"], "updated")
            self.assertEqual(first["status"], "live")
            second = server.load_natural_events_cached(Path(folder), loader=lambda: self.fail("fresh cache should be reused"), now=1100)
            self.assertEqual(second["cache"], "fresh")
            self.assertEqual(second["items"][0]["id"], "EONET_TEST")
            self.assertEqual(calls, ["live"])

    def test_tls_refresh_failure_returns_last_successful_payload_as_stale(self):
        with tempfile.TemporaryDirectory() as folder:
            server.load_natural_events_cached(Path(folder), loader=self.sample_payload, now=1000)
            def fail():
                raise RuntimeError("TLS certificate validation failed: certificate has expired")
            result = server.load_natural_events_cached(Path(folder), loader=fail, now=2000)
            self.assertEqual(result["status"], "stale")
            self.assertEqual(result["cache"], "stale")
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["items"][0]["id"], "EONET_TEST")
            self.assertIn("certificate has expired", result["warning"])
            self.assertGreater(result["cache_age_seconds"], 0)

    def test_no_cache_and_provider_failure_is_explicitly_unavailable(self):
        with tempfile.TemporaryDirectory() as folder:
            def fail():
                raise RuntimeError("verified TLS handshake failed")
            result = server.load_natural_events_cached(Path(folder), loader=fail, now=2000)
            self.assertEqual(result["status"], "unavailable")
            self.assertEqual(result["items"], [])
            self.assertIn("verified TLS handshake failed", result["error"])

    def test_tls_contexts_require_certificate_and_hostname_verification(self):
        for context in server._ssl_contexts():
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
            self.assertTrue(context.check_hostname)


if __name__ == "__main__":
    unittest.main()
