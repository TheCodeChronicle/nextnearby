import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from commercial_store import Store
from commercial_backup import backup,restore,inspect

class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.source=self.root/"source.db"
        self.archive=self.root/"backup.db"
        self.recovered=self.root/"recovered.db"
        self.store=Store(self.source)
        self.store.save("offer",dict(mode="test",enabled_live=False,code="DEMO",kind="percent",plan="plus",value=50,start="2026-12-16",duration_days=30,state="draft"),0)
    def test_roundtrip(self):
        meta=backup(self.source,self.archive)
        self.assertEqual(meta["records"],1)
        restore(self.archive,self.recovered)
        self.assertEqual(Store(self.recovered).list("offer"),self.store.list("offer"))
        self.assertEqual(Store(self.recovered).history("offer","DEMO"),self.store.history("offer","DEMO"))
    def test_no_overwrite(self):
        backup(self.source,self.archive)
        with self.assertRaises(FileExistsError):restore(self.archive,self.source)
    def test_checksum(self):
        backup(self.source,self.archive)
        with self.archive.open("ab") as f:f.write(b"changed")
        with self.assertRaises(ValueError):restore(self.archive,self.recovered)
        self.assertFalse(self.recovered.exists())
    def test_audit_mismatch(self):
        from contextlib import closing
        with closing(self.store.connect()) as db:
            db.execute("DELETE FROM audit")
            db.commit()
        with self.assertRaises(ValueError):inspect(self.source)
    def test_missing_source(self):
        with self.assertRaises(ValueError):backup(self.root/"missing",self.archive)
    def test_existing_backup(self):
        backup(self.source,self.archive)
        with self.assertRaises(FileExistsError):backup(self.source,self.archive)
if __name__=="__main__":unittest.main()
