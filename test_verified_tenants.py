import unittest
from datetime import date
from verified_tenants import tenants
class TenantTests(unittest.TestCase):
    def test_split(self):
        rows=tenants("Holly Springs",{"number":"18-DP-15"},date(2026,12,20))
        self.assertEqual([r["status"] for r in rows],["open","coming_soon"])
    def test_scope(self):
        self.assertEqual(tenants("Other",{"number":"18-DP-15"},date(2026,12,16)),[])
        self.assertEqual(tenants("Holly Springs",{"number":"other"},date(2026,12,16)),[])
    def test_review(self):
        self.assertTrue(all(r["review_due"] for r in tenants("Holly Springs",{"number":"18-DP-15"},date(2027,4,1))))
    def test_future(self):
        self.assertEqual(tenants("Holly Springs",{"number":"18-DP-15"},date(2026,12,15)),[])
    def test_oid_scoped(self):
        rows=tenants("Wendell",{"id":142},date(2026,12,20))
        self.assertEqual(rows[0]["status"],"open")
        self.assertEqual(tenants("Other",{"id":142},date(2026,12,16)),[])
    def test_announced_not_open(self):
        rows=tenants("Fuquay-Varina",{"id":278},date(2026,12,16))
        self.assertEqual(rows[0]["status"],"announced")
    def test_initial_facilities(self):
        for case in ("21-DP-08","21-DP-10-A01"):
            rows=tenants("Holly Springs",{"number":case},date(2026,12,16))
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["status"],"open")
            self.assertIn("initial facility",rows[0]["name"])
    def test_knightdale_separate_evidence(self):
        rows=tenants("Knightdale",{"id":42},date(2026,12,16))
        self.assertEqual([r["status"] for r in rows],["open"])
        current=tenants("Knightdale",{"id":42},date(2026,12,21))
        clinic=next(r for r in current if r["id"]=="fresenius-knightdale")
        self.assertEqual(clinic["status"],"open")
        self.assertEqual(clinic["location"],"505 McKnight Drive")
        self.assertNotIn("opening_date",clinic)
        self.assertIn("freseniuskidneycare.com",clinic["source"])
        self.assertIn("knightdalenc.gov",clinic["supporting_source"])
    def test_gold_leaf_individual_tenants(self):
        rows=tenants("Fuquay-Varina",{"id":159},date(2026,12,20))
        self.assertGreaterEqual(len(rows),10)
        self.assertGreaterEqual(sum(r["status"]=="open" for r in rows),3)
    def test_academy_leases_not_open(self):
        rows=tenants("Fuquay-Varina",{"id":315},date(2026,12,16))
        self.assertEqual(len(rows),4)
        self.assertTrue(all(r["status"]=="announced" for r in rows))
    def test_peterson_individual_openings(self):
        rows=tenants("Holly Springs",{"number":"16-DP-17-A04"},date(2026,12,16))
        self.assertEqual(len(rows),4)
        self.assertTrue(all(r["status"]=="open" for r in rows))
        self.assertEqual(len({r["location"] for r in rows}),4)
    def test_mavis_exact_application(self):
        rows=tenants("Clayton",{"number":"2024-05-SP_CD"},date(2026,12,20))
        self.assertEqual(rows[0]["status"],"open")
        self.assertIn("12821",rows[0]["location"])
    def test_garner_phase_two_not_open(self):
        rows=tenants("Garner",{"number":"SP-26-007"},date(2026,12,16))
        self.assertEqual(rows[0]["status"],"coming_soon")
    def test_rolesville_mixed_use(self):
        import rolesvillemap
        def project(status):
            return rolesvillemap.fetch_projects(lambda url: {"features": [{"attributes": {
                "OBJECTID": 50, "DevName": "Wallbrook", "Status": status,
                "Case_": "SUP20-02; SP21-02", "dev_lots": 140}}]})[0]
        record = project("In Review")
        self.assertEqual((record["group"], record["status"], record["lots"]),
                         ("business", "Under Construction", 140))
        self.assertEqual(project("Complete")["status"], "Completed")
        rows = tenants("Rolesville", record, date(2026,12,19))
        states = {row["name"]:row["status"] for row in rows}
        self.assertEqual(states["Chipotle"], "open")
        self.assertEqual(states["Pineapple Sol"], "coming_soon")
        self.assertEqual(states["PNC Bank"], "announced")
        self.assertNotIn("Trattoria Franko", states)
