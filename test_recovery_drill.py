import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from recovery_drill import verify_snapshot, FILES, EXTRA

class RecoveryDrill(unittest.TestCase):
    def test_public_restore_and_no_overwrite(self):
        rows = [{"id":"sample"}]
        data = dict(zip(FILES+EXTRA,[rows,{"businesses":rows},{"records":rows},{"sources":rows}]))
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            read=lambda name:json.dumps(data[name]).encode()
            result=verify_snapshot(read,root)
            self.assertEqual(len(result),4)
            self.assertTrue(all(r["records"]==1 for r in result.values()))
            with self.assertRaises(FileExistsError):
                verify_snapshot(read,root)
    def test_invalid_dataset_fails(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                verify_snapshot(lambda _:b"[]",Path(tmp))

    def test_missing_cross_reference_fails(self):
        rows = [{"id":"sample"}]
        for project, mapped in ((rows,[{"id":"missing"}]),([{"id":"sample","businesses":[{"id":"missing"}]}],rows)):
            data = dict(zip(FILES+EXTRA,[project,{"businesses":rows},{"records":mapped},{"sources":rows}]))
            with TemporaryDirectory() as tmp:
                with self.assertRaises(ValueError):
                    verify_snapshot(lambda name:json.dumps(data[name]).encode(),Path(tmp))

class OfflineRecovery(unittest.TestCase):
    def test_independent_envelope(self):
        from offline_recovery import export, verify, TABLES, generate_key
        from datetime import datetime,timezone
        from cryptography.exceptions import InvalidTag
        with TemporaryDirectory() as tmp:
            key=Path(tmp)/"key"
            folder=Path(tmp)/"copies"
            folder.mkdir()
            out=folder/"sealed"
            generate_key(key)
            tables={k:[] for k in TABLES}
            tables["nn_owner_vault"]=[{"example":"synthetic-marker"}]
            def sample():
                return json.dumps(dict(captured=datetime.now(timezone.utc).isoformat(),tables=tables)).encode()
            result=export(out,key,sample)
            self.assertEqual(result,verify(out,key))
            self.assertNotIn(b"synthetic-marker",out.read_bytes())
            with self.assertRaises(FileExistsError):
                export(out,key,sample)
            data=out.read_bytes()
            out.write_bytes(data[:-1]+bytes([data[-1]^1]))
            with self.assertRaises(InvalidTag):
                verify(out,key)
            tables.pop("nn_google_token")
            with self.assertRaises(ValueError):
                export(folder/"bad",key,sample)
            self.assertFalse((folder/"bad").exists())
