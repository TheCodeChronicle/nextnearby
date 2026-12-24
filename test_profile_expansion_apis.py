import unittest
from profile_expansion_apis import profile
class ProfileTests(unittest.TestCase):
    def test_counts(self):
        def fetch(u,p):
            if not u.endswith("/query"): return {"objectIdField":"OID","fields":[{"name":"OID"},{"name":"JURISDICTION"},{"name":"DATE_ASGN"}]}
            if p.get("returnIdsOnly"): return {"objectIds":[1,2]}
            return {"features":[{"attributes":{"OID":1,"JURISDICTION":"A","DATE_ASGN":0}},{"attributes":{"OID":2,"JURISDICTION":None,"DATE_ASGN":None}}]}
        r=profile({"id":"test","layer":"https://example.invalid"},fetch)
        self.assertEqual(r["profiled"],2)
        self.assertEqual(r["distribution"]["JURISDICTION"],{"A":1,"(missing)":1})
        self.assertEqual(r["distribution"]["DATE_ASGN"]["1970-01"],1)
        self.assertFalse(r["publication_allowed"])
    def test_incomplete_batch(self):
        def fetch(u,p):
            if not u.endswith("/query"): return {"objectIdField":"OID","fields":[{"name":"OID"}]}
            if p.get("returnIdsOnly"): return {"objectIds":[1]}
            return {"features":[]}
        with self.assertRaises(ValueError): profile({"id":"test","layer":"https://example.invalid"},fetch)
    def test_recent_permit_scope_and_fields(self):
        from datetime import datetime, timezone, timedelta
        calls = []
        def fetch(u,p):
            calls.append(p)
            if not u.endswith("/query"):
                return {"objectIdField":"OID","fields":[{"name":f} for f in ("OID","APPLYDATE","ISSUEDATE","FINALIZEDATE","TYPE","CITY","WORK_CLASS")]}
            if p.get("returnIdsOnly"):
                return {"objectIds":[1]}
            return {"features":[{"attributes":{"OID":1,"APPLYDATE":1767225600000,"ISSUEDATE":None,"FINALIZEDATE":None,"TYPE":"Commercial","CITY":"Hope Mills","WORK_CLASS":"New"}}]}
        before = datetime.now(timezone.utc).date() - timedelta(days=180)
        r=profile({"id":"cumberland-energov-permits","layer":"https://example.invalid"},fetch)
        after = datetime.now(timezone.utc).date() - timedelta(days=180)
        self.assertIn(calls[1]["where"], [f"APPLYDATE >= DATE '{d.isoformat()}'" for d in (before,after)])
        self.assertEqual(r["query_scope"],calls[1]["where"])
        self.assertEqual(r["distribution"]["CITY"],{"Hope Mills":1})
        self.assertEqual(r["distribution"]["WORK_CLASS"],{"New":1})
        self.assertEqual(r["distribution"]["APPLYDATE"],{"2026-01":1})
        self.assertFalse(r["publication_allowed"])

    def test_permit_missing_application_date_rejected(self):
        def fetch(u,p):
            self.assertFalse(u.endswith("/query"))
            return {"objectIdField":"OID","fields":[{"name":"OID"}]}
        with self.assertRaisesRegex(ValueError,"application date"):
            profile({"id":"cumberland-energov-permits","layer":"https://example.invalid"},fetch)

    def test_duplicate_ids_rejected(self):
        def fetch(u,p):
            if not u.endswith("/query"):
                return {"objectIdField":"OID","fields":[{"name":"OID"}]}
            return {"objectIds":[1,1]}
        with self.assertRaises(ValueError):
            profile({"id":"test","layer":"https://example.invalid"},fetch)

    def test_truncated_batch_rejected(self):
        def fetch(u,p):
            if not u.endswith("/query"):
                return {"objectIdField":"OID","fields":[{"name":"OID"}]}
            if p.get("returnIdsOnly"):
                return {"objectIds":[1]}
            return {"exceededTransferLimit":True,"features":[]}
        with self.assertRaises(ValueError):
            profile({"id":"test","layer":"https://example.invalid"},fetch)

    def test_live_staging_integration(self):
        fields = ("OID","TYPE","STATUS","JURISDICTION","WORKCLASS","PLAN_NUM")
        def fetch(u,p):
            if not u.endswith("/query"):
                return {"objectIdField":"OID","fields":[{"name":f} for f in fields]}
            if p.get("returnIdsOnly"):
                return {"objectIds":[1,2,3]}
            self.assertIn("PLAN_NUM",p["outFields"].split(","))
            common = {"TYPE":"Subdivision Plat","STATUS":"Approved",
                      "JURISDICTION":"Hope Mills","WORKCLASS":"Final Plat","PLAN_NUM":"PLAN-001"}
            return {"features":[{"attributes":dict(common,OID=1)},
                                {"attributes":dict(common,OID=2)},
                                {"attributes":dict(common,OID=3,PLAN_NUM="PLAN-002",STATUS="Denied")}]}
        r=profile({"id":"cumberland-energov-plans","layer":"https://example.invalid"},fetch)
        self.assertEqual(r["staging_summary"],{"candidates":1,"conflicts":0,"duplicates":1,"rejected_groups_or_missing_ids":1})
        self.assertFalse(r["staging"]["publication_allowed"])
        self.assertFalse(r["staging"]["candidates"][0]["opening_verified"])

if __name__=="__main__":
    unittest.main()
