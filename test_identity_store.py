import unittest
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from accounts import assign
from commercial_backup import backup, restore, inspect
from commercial_store import Store
from identity_store import Directory


class IdentityTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.store=Store(self.root/"db")
        self.auth=Directory(self.store)
        self.auth.add("owner","test-only-owner","owner")

    def test_restart_and_reset(self):
        self.auth.add("user","test-only-user","customer")
        token=self.auth.login("user","test-only-user")
        self.assertIsNotNone(token)
        self.auth.reset("user","new-test-password")
        self.assertIsNone(self.auth.session(token))
        restarted=Directory(self.store)
        self.assertIsNone(restarted.login("user","test-only-user"))
        self.assertIsNotNone(restarted.login("user","new-test-password"))
        self.assertNotIn("new-test-password",repr(restarted.history()))

    def test_reserved(self):
        with self.assertRaises(ValueError):
            self.auth.add("other","test-only-other","owner")
        with self.assertRaises(ValueError):
            self.auth.add("owner","test-only-owner","admin")

    def test_legacy(self):
        assign(self.store,"demo","owner",0,"plus","",True,"",date.today())
        with self.assertRaises(ValueError):
            self.auth.add("demo","test-only-demo","customer")
        self.auth.add("demo","test-only-demo","customer",link=True)
        self.assertEqual(self.store.history("member","demo")[0]["actor"],"owner")

    def test_backup_and_history(self):
        self.auth.add("user","test-only-user","customer")
        token=self.auth.login("user","test-only-user")
        self.assertIsNotNone(token)
        backup(self.store.path,self.root/"backup")
        restore(self.root/"backup",self.root/"restore")
        restored=Directory(Store(self.root/"restore"))
        self.assertIsNone(restored.session(token))
        self.assertIsNotNone(restored.login("user","test-only-user"))
        self.assertIsNone(restored.login("owner","test-only-owner"))
        with closing(self.store.connect()) as db:
            db.execute("DELETE FROM identity_events")
            db.commit()
        with self.assertRaises(ValueError):inspect(self.store.path)

    def test_upgrade(self):
        plans=self.store.pricing()[1]["plans"]
        plans[1]["monthly_cents"]=499
        self.store.save_pricing(plans,0)
        with closing(self.store.connect()) as db:
            db.execute("ALTER TABLE audit DROP COLUMN actor")
            db.commit()
        upgraded=Store(self.store.path)
        plans[1]["monthly_cents"]=599
        upgraded.save_pricing(plans,1,actor="owner")
        self.assertEqual([r["actor"] for r in upgraded.history("pricing","membership")],["legacy","owner"])

    def test_expiry_and_revocation(self):
        self.auth.add("user","test-only-user","customer")
        self.auth.clock=lambda:100
        def issue():
            return self.auth.issue_code("user","test-only-user")
        def recover(code):
            return self.auth.recover("user",code,"other-password")
        first=issue()
        second=issue()
        self.assertFalse(recover(first))
        self.auth.clock=lambda:1000
        self.assertFalse(recover(second))
        third=issue()
        for _ in range(5):self.assertFalse(recover("incorrect"))
        self.assertFalse(recover(third))
        last=issue()
        self.auth.reset("user","reset-password")
        self.assertFalse(recover(last))
