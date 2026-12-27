import unittest
from municipal_snapshot_import import review_snapshot, MAX_BYTES
import hashlib

class SnapshotTests(unittest.TestCase):
    def test_review_boundary(self):
        raw=b'<tr><td>12/14/2026</td><a href="/docview.aspx?id=1">Agenda</a></tr>'
        result=review_snapshot("aberdeen-town",raw)
        self.assertFalse(result["publication_allowed"])
        self.assertEqual(result["snapshot_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["provenance"],"owner_supplied_unverified_snapshot")
        self.assertEqual(len(result["records"]),1)
        row=result["records"][0]
        self.assertEqual(row["town"],"Aberdeen")
        self.assertTrue(row["manual_review"])
        self.assertFalse(row["claim_verified"])
    def test_reject_invalid_inputs(self):
        for source,raw in [("unknown",b"x"),("aberdeen-town",b""),("aberdeen-town",b"x"*(MAX_BYTES+1)),("aberdeen-town",b"\xff")]:
            with self.subTest(source=source,size=len(raw)):
                with self.assertRaises(ValueError):
                    review_snapshot(source,raw)
    def test_empty_not_success(self):
        self.assertEqual(review_snapshot("aberdeen-planning",b"<html>Access denied</html>")["status"],"no_records_extracted")
    def test_untrusted_links(self):
        raw=b'<tr>12/14/2026<a href="https://example.org/docview.aspx?id=1">Agenda</a></tr>'
        self.assertEqual(review_snapshot("aberdeen-town",raw)["records"],[])

if __name__=="__main__":
    unittest.main()
