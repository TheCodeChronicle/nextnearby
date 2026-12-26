import json
import tempfile
import unittest
from pathlib import Path
from research_review import review, registry, project_inventory

TOWNS={"aberdeen":{"moore"},"selma":{"johnston"},"cary":{"wake","chatham"}}
BASE={"id":"test","name":"Example","jurisdiction":"Aberdeen","county":"Moore","address":"123 Main St","source_url":"https://example.org/project"}

class ResearchReviewTests(unittest.TestCase):
    def check(self, **changes):
        return review(dict(BASE,**changes),TOWNS,[])
    def test_valid_still_requires_review(self):
        row=self.check()
        self.assertEqual(row["flags"],[])
        self.assertFalse(row["publish"])
        self.assertEqual(row["status"],"needs_review")
    def test_known_wrong_state(self):
        row=self.check(name="Danger von Dempsey's",address="Aberdeen SD")
        self.assertIn("known_out_of_state_lead",row["flags"])
        self.assertIn("explicit_out_of_state_address",row["flags"])
    def test_county_mismatch(self):
        self.assertIn("county_mismatch_or_cross_county",self.check(county="Wake")["flags"])
    def test_cross_county(self):
        self.assertEqual(self.check(jurisdiction="Cary",county="Chatham")["flags"],[])
    def test_etj(self):
        self.assertIn("confirm_etj_boundary",self.check(jurisdiction="Selma (ETJ)",county="Johnston")["flags"])
    def test_county_authority(self):
        self.assertIn("confirm_county_planning_authority",self.check(jurisdiction="Harnett County",county="Harnett")["flags"])
    def test_unknown_place(self):
        self.assertIn("unknown_jurisdiction",self.check(jurisdiction="Unknown")["flags"])
    def test_source_validation(self):
        for url in ["http://example.org","https://user@example.org","https://","not a url"]:
            self.assertIn("invalid_source_url",self.check(source_url=url)["flags"])
    def test_missing_address_and_reported_match(self):
        flags=self.check(address=None,existing_match=["existing"])["flags"]
        self.assertIn("missing_address",flags)
        self.assertIn("reported_existing_match",flags)
    def test_duplicate_signals(self):
        row=review(dict(BASE,case_number="RZ-01-26",parcel_id="001"),TOWNS,[
            {"id":"existing","name":"Example","address":"123 MAIN ST","case_number":"RZ-01-26","parcel_id":"001"}])
        self.assertEqual(row["matches"],[{"id":"existing","signals":["case","parcel","name","address"]}])
        self.assertFalse(row["publish"])
    def test_missing_values_do_not_match(self):
        row=review(dict(BASE,address=None),TOWNS,[{"id":"empty","name":None,"address":None}])
        self.assertEqual(row["matches"],[])
    def test_repository_shapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"towns").mkdir()
            (root/"data/cary").mkdir(parents=True)
            (root/"towns/cary.json").write_text(json.dumps({"name":"Cary","counties":["Wake","Chatham"]}))
            (root/"data/cary/projects.json").write_text(json.dumps({"project-key":{"name":"Example"}}))
            self.assertEqual(registry(root),{"cary":{"wake","chatham"}})
            self.assertEqual(project_inventory(root),[{"name":"Example","id":"cary:project-key"}])

if __name__=="__main__":
    unittest.main()
