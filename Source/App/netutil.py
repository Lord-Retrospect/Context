"""Verified-TLS HTTP opening shared by every Context provider client.

Windows Python can fail certificate verification for hosts a browser accepts,
because its system root store is filled lazily. On that failure only, retry with
a bundled CA store. Verification is never disabled.
"""
from __future__ import annotations

import os
import ssl
import urllib.error
import urllib.request
from pathlib import Path

APP_DIR = Path(os.environ.get("CONTEXT_APP_DIR") or Path(__file__).resolve().parent).resolve()


def _fallback_contexts():
    bundle = APP_DIR / "cacert.pem"
    if bundle.is_file():
        try:
            yield ssl.create_default_context(cafile=str(bundle))
        except (OSError, ssl.SSLError):
            pass
    try:
        import certifi
        yield ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass


def urlopen(request, timeout: float = 30):
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError:
        raise
    except urllib.error.URLError as exc:
        if "CERTIFICATE_VERIFY_FAILED" not in str(exc.reason):
            raise
        last = exc
    for context in _fallback_contexts():
        try:
            return urllib.request.urlopen(request, timeout=timeout, context=context)
        except urllib.error.HTTPError:
            raise
        except urllib.error.URLError as exc:
            last = exc
    raise last
