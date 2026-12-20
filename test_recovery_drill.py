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
