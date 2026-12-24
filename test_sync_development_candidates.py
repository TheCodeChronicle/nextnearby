import unittest
from sync_development_candidates import prepare, sync

def fixture():
    out=[]
    for source,category,stage in [
        ("cumberland-energov-plans","subdivision","planning_approved"),
        ("cumberland-energov-permits","commercial_building","permit_issued")]:
        c={"source_key":source+":sample","jurisdiction":None,"provisional_city":"Hope Mills",
           "category":category,"stage":stage,"review_flags":["unknown_jurisdiction"],
           "publication_allowed":False,"opening_verified":False,"review_candidate":True}
        out.append({"id":source,"publication_allowed":False,"profiled":1,"source_count":1,
                    "staging":{"publication_allowed":False,"candidates":[c],"conflicts":[]},
                    "staging_summary":{"candidates":1}})
    return out

class SyncTests(unittest.TestCase):
    def test_prepare(self):
        rows=prepare(fixture())
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["provisional_city"],"Hope Mills")
        self.assertNotIn("review_status",rows[0])
    def test_missing_source(self):
        with self.assertRaises(ValueError): prepare(fixture()[:1])
    def test_publication_block(self):
        p=fixture()
        p[0]["staging"]["candidates"][0]["publication_allowed"]=True
        with self.assertRaises(ValueError): prepare(p)
    def test_conflict(self):
        p=fixture()
        p[0]["staging"]["conflicts"]=[{"source_key":p[0]["staging"]["candidates"][0]["source_key"]}]
        with self.assertRaises(ValueError): prepare(p)
    def test_duplicate(self):
        p=fixture()
        p[0]["staging"]["candidates"]*=2
        p[0]["staging_summary"]["candidates"]=2
        with self.assertRaises(ValueError): prepare(p)
    def test_incomplete(self):
        p=fixture()
        p[0]["source_count"]=2
        with self.assertRaises(ValueError): prepare(p)
    def test_batches(self):
        sizes=[]
        def writer(batch):
            sizes.append(len(batch))
            return len(batch)
        self.assertEqual(sync([{}]*401,writer),401)
        self.assertEqual(sizes,[200,200,1])
    def test_failed_batch(self):
        sizes=[]
        def writer(batch):
            sizes.append(len(batch))
            return len(batch) if len(sizes)==1 else 0
        with self.assertRaisesRegex(RuntimeError,"200 earlier rows confirmed"):
            sync([{}]*401,writer)
        self.assertEqual(sizes,[200,200])

if __name__=="__main__":
    unittest.main()
