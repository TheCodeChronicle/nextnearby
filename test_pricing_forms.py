import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from commercial_store import Store
from pricing_forms import parse,render
from monetization import preview

class PricingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store=Store(Path(self.tmp.name)/"test.db")
    def test_persist_and_audit(self):
        _,config=self.store.pricing()
        config["plans"][1]["monthly_cents"]=499
        self.assertEqual(self.store.save_pricing(config["plans"],0),1)
        version,current=Store(self.store.path).pricing()
        self.assertEqual(version,1)
        self.assertEqual(preview(current,"plus")["monthly_cents"],499)
        self.assertEqual(self.store.history("pricing","membership")[0]["before"]["plans"][1]["monthly_cents"],399)
    def test_free_remains_free(self):
        _,config=self.store.pricing()
        config["plans"][0]["monthly_cents"]=100
        with self.assertRaises(ValueError):self.store.save_pricing(config["plans"],0)
    def test_version_conflict(self):
        _,config=self.store.pricing()
        config["plans"][1]["monthly_cents"]=499
        self.store.save_pricing(config["plans"],0)
        with self.assertRaises(ValueError):self.store.save_pricing(config["plans"],0)
    def test_unknown_feature(self):
        _,config=self.store.pricing()
        config["plans"][0]["features"].append("unknown")
        with self.assertRaises(ValueError):self.store.save_pricing(config["plans"],0)
    def test_form_roundtrip(self):
        _,config=self.store.pricing()
        fields={}
        for p in config["plans"]:
            k=p["id"]
            fields[k+"_price"]=[str(p["monthly_cents"]/100)]
            fields[k+"_features"]=p["features"]
            for limit in ("saved_limit","town_limit"):
                fields[k+"_"+limit]=[str(p[limit]) if p[limit] is not None else ""]
        self.assertEqual(self.store.save_pricing(parse(fields,config),0),0)
        self.assertIn("Save test pricing",render(self.store,"token"))
    def test_invalidates_existing_offer(self):
        self.store.save("offer",dict(mode="test",enabled_live=False,code="DEMO",kind="fixed",plan="plus",value=350,start="2026-12-16",duration_days=30,state="draft"),0)
        _,config=self.store.pricing()
        config["plans"][1]["monthly_cents"]=299
        with self.assertRaises(ValueError):self.store.save_pricing(config["plans"],0)
if __name__=="__main__":unittest.main()
