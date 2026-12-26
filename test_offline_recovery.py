"""Synthetic off-project archive checks. Never connects to a live database."""
import json
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from offline_recovery import TABLES, TABLES_V2, export, verify, inspect_snapshot
from protected_backup import generate_key

class OfflineRecoveryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        (root / "keys").mkdir()
        (root / "archives").mkdir()
        self.key = root / "keys" / "key"
        self.other = root / "keys" / "wrong"
        self.archive = root / "archives" / "snapshot.bin"
        generate_key(self.key)
        generate_key(self.other)
        self.doc = {"captured": datetime.now(timezone.utc).isoformat(),
                    "tables": {t: [] for t in TABLES}}
        self.doc["tables"]["nn_owner_vault"] = [{"id": 1, "payload": "synthetic-encrypted-vault"}]
        self.doc["tables"]["nn_google_token"] = [{"id": 1, "payload": {"fixture": True}}]
        self.doc["tables"]["nn_traffic_hourly"] = [{"total": 42}]

    def data(self):
        return json.dumps(self.doc).encode()

    def test_independent_archive_and_disconnected_verification(self):
        expected = inspect_snapshot(self.data())
        self.assertEqual(export(self.archive, self.key, reader=self.data), expected)
        self.assertEqual(verify(self.archive, self.key), expected)
        self.assertNotIn(b"synthetic-encrypted-vault", self.archive.read_bytes())
        original = self.archive.read_bytes()
        with self.assertRaises(FileExistsError):
            export(self.archive, self.key, reader=self.data)
        self.assertEqual(self.archive.read_bytes(), original)

    def test_wrong_key_and_corruption_rejected(self):
        export(self.archive, self.key, reader=self.data)
        with self.assertRaises(Exception):
            verify(self.archive, self.other)
        raw = bytearray(self.archive.read_bytes())
        raw[-1] ^= 1
        self.archive.write_bytes(raw)
        with self.assertRaises(Exception):
            verify(self.archive, self.key)

    def test_stale_missing_and_wrong_scope_rejected(self):
        self.doc["captured"] = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
        with self.assertRaises(ValueError):
            export(self.archive, self.key, reader=self.data)
        self.assertFalse(self.archive.exists())
        self.doc["captured"] = datetime.now(timezone.utc).isoformat()
        self.doc["tables"]["nn_owner_vault"] = []
        with self.assertRaises(ValueError):
            export(self.archive, self.key, reader=self.data)
        self.doc["tables"]["extra"] = []
        with self.assertRaises(ValueError):
            inspect_snapshot(self.data())
        self.assertFalse(self.archive.exists())

    def test_key_and_archive_must_be_separate(self):
        with self.assertRaises(ValueError):
            export(self.key.parent / "same-directory.bin", self.key, reader=self.data)

    def test_expanded_archive_requires_all_twelve_tables(self):
        for name in TABLES_V2 - TABLES:
            self.doc["tables"][name] = [{"fixture": name}]
        expected = inspect_snapshot(self.data(), expanded=True)
        self.assertEqual(len(expected["counts"]), 12)
        self.assertEqual(export(self.archive, self.key, reader=self.data, expanded=True), expected)
        self.assertEqual(verify(self.archive, self.key, expanded=True), expected)
        with self.assertRaises(ValueError):
            verify(self.archive, self.key)
        for name in TABLES_V2 - TABLES:
            rows = self.doc["tables"].pop(name)
            with self.assertRaises(ValueError):
                inspect_snapshot(self.data(), expanded=True)
            self.doc["tables"][name] = rows

    def test_v1_archive_cannot_be_certified_as_expanded(self):
        export(self.archive, self.key, reader=self.data)
        with self.assertRaises(ValueError):
            verify(self.archive, self.key, expanded=True)
