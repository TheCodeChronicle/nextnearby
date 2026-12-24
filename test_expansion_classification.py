import unittest
from expansion_classification import classify, normalize_jurisdiction, classify_energov, stage_energov

class ClassificationTests(unittest.TestCase):
    def test_aliases(self):
        for raw in ["CITY OF FAYETTEVILLE"," City of Fayetteville ","Fayetteville"]:
            self.assertEqual(normalize_jurisdiction(raw),"Fayetteville")
        self.assertEqual(normalize_jurisdiction("Town of Hope Mills"),"Hope Mills")
        self.assertEqual(normalize_jurisdiction("Eastover "),"Eastover")
    def test_county_not_city(self):
        self.assertNotEqual(normalize_jurisdiction("County"),"Fayetteville")
        self.assertNotEqual(normalize_jurisdiction("Unincorporated"),normalize_jurisdiction("County"))
    def test_unknown(self):
        self.assertIsNone(normalize_jurisdiction("Unknown"))
        self.assertIsNone(normalize_jurisdiction(None))
    def test_codes_never_imply_opening(self):
        for code in ["F ","f","P",None]:
            r=classify({"STATUS":code,"TYPE":"SDR","JURISDICTION":"Fayetteville"})
            self.assertFalse(r["opening_verified"])
            self.assertFalse(r["publication_allowed"])
            self.assertEqual(r["stage"],"unverified")

    def permit(self, **changes):
        a = {"TYPE":"Building (Commercial)", "WORK_CLASS":"New Construction",
             "STATUS":"Issued", "JURISDICTION":"Hope Mills", "PERMITNUMBER":"P-123"}
        a.update(changes)
        return a

    def test_commercial_candidate(self):
        r = classify_energov(self.permit(), "cumberland-energov-permits")
        self.assertTrue(r["review_candidate"])
        self.assertEqual(r["stage"], "permit_issued")
        self.assertFalse(r["opening_verified"])
        self.assertFalse(r["publication_allowed"])

    def test_maintenance_and_rejection(self):
        for a in (self.permit(WORK_CLASS="Change Out"), self.permit(STATUS="Rejected - City of Fayetteville")):
            self.assertFalse(classify_energov(a, "cumberland-energov-permits")["review_candidate"])

    def test_duplicate_and_conflict(self):
        source = "cumberland-energov-permits"
        r = stage_energov([self.permit(), self.permit(PERMITNUMBER=" p-123 ")], source)
        self.assertEqual(len(r["candidates"]), 1)
        self.assertEqual(r["duplicate_count"], 1)
        r = stage_energov([self.permit(), self.permit(STATUS="Complete")], source)
        self.assertEqual(r["candidates"], [])
        self.assertEqual(len(r["conflicts"]), 1)
        self.assertFalse(r["publication_allowed"])

    def test_missing_id(self):
        r = stage_energov([self.permit(PERMITNUMBER=None)], "cumberland-energov-permits")
        self.assertEqual(r["rejected_count"], 1)
        self.assertEqual(r["candidates"], [])

    def test_planning_case_not_opening(self):
        r = classify_energov({"TYPE":"Subdivision Plat","WORKCLASS":"Final Plat","STATUS":"Approved",
                              "PLAN_NUM":"P-123","JURISDICTION":"Cumberland County"},
                             "cumberland-energov-plans")
        self.assertTrue(r["review_candidate"])
        self.assertEqual(r["category"],"subdivision")
        self.assertFalse(r["opening_verified"])
        self.assertNotEqual(r["source_key"],classify_energov(self.permit(),"cumberland-energov-permits")["source_key"])
    def test_city_only_is_provisional(self):
        r=classify_energov(self.permit(JURISDICTION=None,CITY="Hope Mills"),"cumberland-energov-permits")
        self.assertIsNone(r["jurisdiction"])
        self.assertEqual(r["provisional_city"],"Hope Mills")
        self.assertIn("city_only_boundary_unverified",r["review_flags"])
        self.assertFalse(r["publication_allowed"])

    def test_county_preserved_despite_postal_city(self):
        r=classify_energov(self.permit(JURISDICTION="Unincorporated",CITY="Fayetteville"),"cumberland-energov-permits")
        self.assertEqual(r["jurisdiction"],"Cumberland County (unincorporated)")
        self.assertEqual(r["provisional_city"],"Fayetteville")
        self.assertIn("city_jurisdiction_difference",r["review_flags"])

    def test_matching_city_and_jurisdiction(self):
        r=classify_energov(self.permit(CITY="Town of Hope Mills"),"cumberland-energov-permits")
        self.assertEqual(r["jurisdiction"],"Hope Mills")
        self.assertNotIn("city_jurisdiction_difference",r["review_flags"])

    def test_unknown_jurisdiction_flag(self):
        r=classify_energov(self.permit(JURISDICTION="Other",CITY="Unknown"),"cumberland-energov-permits")
        self.assertIsNone(r["jurisdiction"])
        self.assertIsNone(r["provisional_city"])
        self.assertIn("unrecognized_source_jurisdiction",r["review_flags"])

if __name__=="__main__":
    unittest.main()
