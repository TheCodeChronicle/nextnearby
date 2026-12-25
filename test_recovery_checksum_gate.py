import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from recovery_checksum_gate import verify_recorded_archive


class RecoveryChecksumGate(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "archive"
        self.source.write_bytes(b"synthetic encrypted payload")
        self.sha = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.key = Path(tmp.name) / "key"

    def test_verified_bytes_and_cleanup(self):
        copies = []
        def verifier(path, key):
            copies.append(path)
            self.assertEqual(path.read_bytes(), self.source.read_bytes())
            self.assertEqual(key, self.key)
            self.assertEqual(path.stat().st_mode & 0o077, 0)
            return {"counts": {"synthetic": 1}}
        report = verify_recorded_archive(self.source, self.key, self.sha.upper(), verifier)
        self.assertFalse(report["production_restore_verified"])
        self.assertEqual(report["sha256"], self.sha)
        self.assertFalse(copies[0].exists())
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(), self.sha)

    def test_corruption_blocks_verifier(self):
        self.source.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            verify_recorded_archive(self.source, self.key, self.sha, lambda *_: self.fail("called verifier"))

    def test_invalid_digest_and_size(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify_recorded_archive(self.source, self.key, "bad", lambda *_: self.fail("called verifier"))
        with patch("recovery_checksum_gate.MAX_BYTES", 1):
            with self.assertRaisesRegex(ValueError, "size limit"):
                verify_recorded_archive(self.source, self.key, self.sha, lambda *_: self.fail("called verifier"))

    def test_verifier_failure_propagates(self):
        def fail(*_):
            raise ValueError("wrong key")
        with self.assertRaisesRegex(ValueError, "wrong key"):
            verify_recorded_archive(self.source, self.key, self.sha, fail)


if __name__ == "__main__":
    unittest.main()
