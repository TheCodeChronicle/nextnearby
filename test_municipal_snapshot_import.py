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

    def test_durham_notice(self):
        raw=b'<p>Durham Planning Commission will hold public hearings on December 15, 2026</p><p>Example rezoning (Z2600001)</p>'
        url="https://www.durhamnc.gov/CivicSend/ViewMessage/message/123"
        report=review_snapshot("durham-notice",raw,url,"2026-12-01")
        self.assertFalse(report["publication_allowed"])
        self.assertEqual(report["snapshot_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertEqual(len(report["records"]),1)
        row=report["records"][0]
        self.assertEqual(row["case_number"],"Z2600001")
        self.assertEqual(row["hearing_date"],"2026-12-15")
        self.assertEqual(row["status"],"scheduled_hearing_only")
        self.assertTrue(row["manual_review"])
        self.assertFalse(row["claim_verified"])
        self.assertFalse(row["publish"])
    def test_durham_reject_invalid_metadata(self):
        for url,issued in [(None,None),("https://example.org/CivicSend/ViewMessage/message/123","2026-12-01"),("https://www.durhamnc.gov/CivicSend/ViewMessage/message/123","invalid")]:
            with self.subTest(url=url,issued=issued):
                with self.assertRaises(ValueError):
                    review_snapshot("durham-notice",b"<p>Notice</p>",url,issued)
    def test_durham_outside_notice_window(self):
        raw=b'<p>Durham Planning Commission will hold public hearings on December 15, 2026</p><p>Example rezoning (Z2600001)</p>'
        report=review_snapshot("durham-notice",raw,"https://www.durhamnc.gov/CivicSend/ViewMessage/message/123","2026-01-01")
        self.assertEqual(report["records"],[])
        self.assertTrue(report["warnings"])

if __name__=="__main__":
    unittest.main()
