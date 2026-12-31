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

    def test_live_snapshot_and_current_export_are_distinct(self):
        from offline_recovery import TABLES_V2_SEO, TABLES_CURRENT, CURRENT_QUERY
        from recovery_checksum_gate import verify_recorded_archive
        import hashlib
        self.assertEqual(len(TABLES_CURRENT),17)
        self.assertNotIn("nn_owner_sessions",CURRENT_QUERY)
        self.assertIn("REPEATABLE READ READ ONLY",CURRENT_QUERY)
        for scope,options in [(TABLES_V2_SEO,dict(expanded=True)),(TABLES_CURRENT,dict(current=True))]:
            for name in scope-TABLES:
                self.doc["tables"][name]=[{"fixture":name}]
            archive=self.archive.with_suffix("."+str(len(scope)))
            expected=export(archive,self.key,reader=self.data,**options)
            self.assertEqual(set(expected["counts"]),scope)
            digest=hashlib.sha256(archive.read_bytes()).hexdigest()
            report=verify_recorded_archive(archive,self.key,digest,
                lambda a,k:verify(a,k,**options))
            self.assertEqual(report["verified"],expected)
            with self.assertRaises(ValueError):
                verify(archive,self.key,current=len(scope)==13,expanded=len(scope)==17)
            self.doc["tables"]["nn_owner_sessions"]=[]
            with self.assertRaises(ValueError):
                inspect_snapshot(self.data(),**options)
            del self.doc["tables"]["nn_owner_sessions"]
        for name in TABLES_CURRENT:
            rows=self.doc["tables"].pop(name)
            with self.assertRaises(ValueError):
                inspect_snapshot(self.data(),current=True)
            self.doc["tables"][name]=rows

    def test_hostinger_public_directory_rejected_before_read(self):
        for name in ("public_html","wwwroot","htdocs"):
            with self.assertRaises(ValueError):
                export(self.archive.parent/name/"backup.enc",self.key,
                       reader=lambda:self.fail("Unexpected data read"),current=True)

class ScheduledCoverage(unittest.TestCase):
    def test_sql_and_offline_scope_match(self):
        import re
        from offline_recovery import TABLES_CURRENT
        sql=(Path(__file__).parent/'supabase/migrations/20261231042004_expand_recovery_history.sql').read_text()
        pairs=re.findall(r"'(nn_\w+)',\(select .*? from public\.(nn_\w+) t\)",sql)
        self.assertEqual(sorted(pairs),sorted((name,name) for name in TABLES_CURRENT))

    def test_saved_current_requires_all_tables_and_never_reads_live_fallback(self):
        from unittest.mock import patch
        from offline_recovery import TABLES_CURRENT, TABLES_V2_SEO, export_saved_current
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'keys').mkdir()
            key=root/'keys/k'
            generate_key(key)
            target=root/'snapshot.bin'
            for scope in (TABLES_V2_SEO,TABLES_CURRENT):
                doc={'captured':datetime.now(timezone.utc).isoformat(),'tables':{name:[{}] for name in scope}}
                with patch('offline_recovery.read_latest',return_value=json.dumps(doc).encode()) as read:
                    if scope==TABLES_CURRENT:
                        self.assertEqual(export_saved_current(target,key),verify(target,key,current=True))
                    else:
                        with self.assertRaises(ValueError):
                            export_saved_current(target,key)
                        self.assertFalse(target.exists())
                    read.assert_called_once_with(expanded=True)
