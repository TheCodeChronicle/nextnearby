import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from commercial_store import Store
class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"test.sqlite"
        self.store=Store(self.path)
        self.offer=dict(mode="test",enabled_live=False,code="DEMO",kind="percent",plan="plus",value=50,start="2026-12-16",duration_days=30,state="scheduled")
    def test_persistence_and_history(self):
        self.assertEqual(self.store.save("offer",self.offer,0),1)
        self.assertEqual(Store(self.path).list("offer")[0]["version"],1)
        self.assertEqual(self.store.save("offer",{**self.offer,"value":25},1),2)
        audit=self.store.history("offer","DEMO")
        self.assertEqual(audit[1]["before"]["value"],50)
        self.assertEqual(audit[1]["after"]["value"],25)
    def test_stale_write(self):
        self.store.save("offer",self.offer,0)
        with self.assertRaises(ValueError):self.store.save("offer",self.offer,0)
        self.assertEqual(len(self.store.history("offer","DEMO")),1)
    def test_noop(self):
        self.store.save("offer",self.offer,0)
        self.assertEqual(self.store.save("offer",self.offer,1),1)
    def test_live_rejected(self):
        with self.assertRaises(ValueError):self.store.save("offer",{**self.offer,"enabled_live":True},0)
        self.assertEqual(self.store.list("offer"),[])
    def test_extra_fields_not_stored(self):
        self.store.save("offer",{**self.offer,"secret":"synthetic"},0)
        self.assertNotIn("secret",self.store.list("offer")[0]["record"])
    def test_exclusive_conflict(self):
        c=dict(id="one",package="exclusive_region",scope="region",target="triangle",sponsor="Demo",headline="Demo",description="Demo",url="https://example.com",start="2026-12-16",duration_days=30,state="scheduled",mode="test",publish=False)
        self.store.save("campaign",c,0)
        with self.assertRaises(ValueError):self.store.save("campaign",{**c,"id":"two","package":"region"},0)
        self.assertEqual(len(self.store.list("campaign")),1)
if __name__=="__main__":unittest.main()
