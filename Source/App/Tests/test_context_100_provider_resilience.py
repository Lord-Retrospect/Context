from __future__ import annotations
import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.request import urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server as context_server

class CelesTrakResilienceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.cache_dir = Path(self.temp.name)
        self.failures = dict(context_server.CELESTRAK_FAILURES)
        context_server.CELESTRAK_FAILURES.clear()
        self.cache_patch = mock.patch.object(context_server, 'CELESTRAK_CACHE_DIR', self.cache_dir)
        self.cache_patch.start()

    def tearDown(self):
        self.cache_patch.stop()
        context_server.CELESTRAK_FAILURES.clear()
        context_server.CELESTRAK_FAILURES.update(self.failures)
        self.temp.cleanup()

    def test_failed_group_is_rate_limited_during_cooldown(self):
        with mock.patch.object(context_server, 'fetch_bytes', side_effect=RuntimeError('upstream HTTP 502')) as fetch:
            with self.assertRaisesRegex(RuntimeError, 'upstream HTTP 502'):
                context_server.load_satellite_group('starlink')
            with self.assertRaisesRegex(RuntimeError, 'cooldown'):
                context_server.load_satellite_group('starlink')
            self.assertEqual(fetch.call_count, 1)

    def test_stale_successful_cache_is_retained_after_provider_failure(self):
        required = {
            'OBJECT_NAME': 'STARLINK-TEST', 'EPOCH': '2026-12-01T00:00:00.000Z',
            'NORAD_CAT_ID': 999001, 'MEAN_MOTION': 15.0, 'ECCENTRICITY': 0.001,
            'INCLINATION': 53.0, 'RA_OF_ASC_NODE': 120.0, 'ARG_OF_PERICENTER': 45.0,
            'MEAN_ANOMALY': 90.0,
        }
        payload = {'schema_version': 2, 'group': 'starlink', 'fetched_at_epoch': time.time() - context_server.CELESTRAK_CACHE_TTL - 60,
                   'items': [required], 'count': 1, 'source': 'CelesTrak GP/OMM CSV'}
        (self.cache_dir / 'starlink.json').write_text(json.dumps(payload), encoding='utf-8')
        with mock.patch.object(context_server, 'fetch_bytes', side_effect=RuntimeError('upstream HTTP 502')) as fetch:
            result = context_server.load_satellite_group('starlink')
            self.assertEqual(result['status'], 'stale')
            self.assertEqual(result['items'][0]['NORAD_CAT_ID'], 999001)
            self.assertGreater(result['retry_after_seconds'], 0)
            self.assertEqual(fetch.call_count, 1)
            result2 = context_server.load_satellite_group('starlink')
            self.assertEqual(result2['status'], 'stale')
            self.assertEqual(fetch.call_count, 1)

    def test_optional_group_failure_is_structured_http_200(self):
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), context_server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with mock.patch.object(context_server, 'load_satellite_group', side_effect=RuntimeError('CelesTrak unavailable')):
                with urlopen(f'http://127.0.0.1:{httpd.server_port}/api/satellites?group=starlink', timeout=3) as response:
                    data = json.loads(response.read().decode('utf-8'))
                    self.assertEqual(response.status, 200)
                    self.assertEqual(data['status'], 'unavailable')
                    self.assertEqual(data['group'], 'starlink')
                    self.assertEqual(data['items'], [])
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=3)

if __name__ == '__main__':
    unittest.main()
