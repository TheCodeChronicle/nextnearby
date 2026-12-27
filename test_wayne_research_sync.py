import io
import json
import unittest
import urllib.error

from wayne_research_archive import canonical, envelope
from wayne_research_sync import SyncError, oidc_token, sync

URL = "https://example.invalid/sync"


def http_error(code):
    return urllib.error.HTTPError(URL, code, "x", {}, io.BytesIO())


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.archive = envelope("wayne", {"publication_allowed": False, "records": [
            {"claim_verified": False, "manual_review": True, "excerpt": "Planning evidence"}]})

    def reply(self, status="stored", **changes):
        data = {"sha256": self.archive["sha256"], "bytes": self.archive["bytes"], "status": status}
        data.update(changes)
        return json.dumps(data).encode()

    def run_sync(self, *outcomes, archive=None):
        self.calls, queue = [], list(outcomes)

        def opener(request):
            self.calls.append(request)
            item = queue.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        return sync(archive or self.archive, URL, "t", opener=opener, sleep=lambda _: None)

    def test_sends_exact_hashed_bytes(self):
        self.assertEqual(self.run_sync(self.reply()), "stored")
        self.assertEqual(self.calls[0].data, canonical(self.archive["payload"]))

    def test_duplicate_is_success(self):
        self.assertEqual(self.run_sync(self.reply("duplicate")), "duplicate")

    def test_retries_transient_failures(self):
        self.assertEqual(self.run_sync(http_error(503), urllib.error.URLError("down"), self.reply()), "stored")
        self.assertEqual(len(self.calls), 3)

    def test_gives_up(self):
        with self.assertRaises(SyncError):
            self.run_sync(*[http_error(503)] * 4)

    def test_auth_failure_not_retried(self):
        with self.assertRaises(SyncError):
            self.run_sync(http_error(403))
        self.assertEqual(len(self.calls), 1)

    def test_bad_readback_rejected(self):
        for raw in [self.reply(sha256="0" * 64), self.reply(bytes=1), self.reply("queued"), b"[]", b"no"]:
            with self.assertRaises(SyncError):
                self.run_sync(raw)

    def test_tampered_archive_never_sent(self):
        self.archive["payload"]["report"]["records"][0]["excerpt"] = "Changed"
        with self.assertRaises(ValueError):
            self.run_sync()
        self.assertEqual(self.calls, [])

    def test_https_and_oidc_required(self):
        with self.assertRaises(SyncError):
            sync(self.archive, "http://example.invalid", "t")
        with self.assertRaises(SyncError):
            oidc_token({})


if __name__ == "__main__":
    unittest.main()
