import unittest
from copy import deepcopy
from municipal_change_detection import compare

def candidate(key="plans:1"):
    return {"source_key":key,"source_id":"plans","jurisdiction":"Town A",
            "provisional_city":None,"category":"development_review",
            "stage":"planning_review","review_flags":["needs_evidence"]}

class ChangeDetectionTests(unittest.TestCase):
    def test_new(self):
        self.assertEqual(compare([candidate()],[])["new"],["plans:1"])
    def test_stage_change_preserves_inputs(self):
        previous=candidate()
        previous["review_status"]="verified"
        current=deepcopy(previous)
        current["stage"]="planning_approved"
        before=deepcopy(previous)
        result=compare([current],[previous])
        self.assertEqual(result["changed"][0]["changed_fields"],["stage"])
        self.assertTrue(result["changed"][0]["review_required"])
        self.assertFalse(result["changed"][0]["publication_allowed"])
        self.assertEqual(previous,before)
    def test_location_and_category_change(self):
        previous=candidate()
        current=deepcopy(previous)
        current.update(jurisdiction="Town B",category="rezoning")
        self.assertEqual(compare([current],[previous])["changed_field_counts"],
                         {"jurisdiction":1,"category":1})
    def test_missing_not_deleted(self):
        result=compare([],[candidate()])
        self.assertEqual(result["not_observed"],["plans:1"])
        self.assertFalse(result["publication_allowed"])
    def test_review_flags_order(self):
        a=candidate()
        b=deepcopy(a)
        a["review_flags"]=["a","b"]
        b["review_flags"]=["b","a"]
        self.assertEqual(compare([a],[b])["unchanged"],["plans:1"])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            compare([candidate(),candidate()],[])
    def test_identity_change_rejected(self):
        a=candidate()
        b=deepcopy(a)
        b["source_id"]="permits"
        with self.assertRaises(ValueError):
            compare([a],[b])
    def test_incomplete_rejected(self):
        a=candidate()
        del a["stage"]
        with self.assertRaises(ValueError):
            compare([a],[])
if __name__=="__main__":
    unittest.main()
