import unittest
import tempfile
from pathlib import Path
from municipal_document_ledger import store_review
from municipal_document_import import review_document

class LedgerTests(unittest.TestCase):
    def test_persistence_and_conflicts(self):
        raw=b'<tr><td>12/14/2026</td><a href="/docview.aspx?id=1">Agenda</a></tr>'
        report=review_document(raw,kind="html",source="aberdeen-town")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ledger.sqlite"
            self.assertEqual(store_review(path,report)["status"],"stored")
            self.assertEqual(store_review(path,report)["status"],"duplicate")
            changed=dict(report,source="aberdeen-planning")
            self.assertEqual(store_review(path,changed)["status"],"metadata_conflict")
            self.assertEqual(store_review(path,report)["status"],"duplicate")
    def test_reject_invalid_reports(self):
        valid={"publication_allowed":False,"claim_verified":False,"manual_review":True,
               "document_sha256":"a"*64,"document_kind":"html","status":"review_required",
               "records":[{"claim_verified":False,"manual_review":True}]}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ledger.sqlite"
            for change in ({"publication_allowed":True},{"claim_verified":True},{"manual_review":False},
                           {"document_sha256":"bad"},{"records":[]},{"records":[{"claim_verified":True}]},
                           {"status":"extraction_failed"},{"document_kind":"zip"}):
                with self.subTest(change=change):
                    with self.assertRaises(ValueError):
                        store_review(path,dict(valid,**change))
            self.assertFalse(path.exists())

if __name__=="__main__":
    unittest.main()
