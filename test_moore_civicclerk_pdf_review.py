import unittest
from urllib.error import HTTPError
from moore_civicclerk_pdf_review import collect, valid

def row(fid=12,board="Planning Board"):
    return {"jurisdiction":"Moore County","id":"cc2511","file_id":fid,"board":board,"meeting_date":"2026-12-03","url":f"https://mooreconc.portal.civicclerk.com/event/2511/files/agenda/{fid}","file_url":f"https://mooreconc.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId={fid},plainText=false)"}

def discovery(rows):
    return {"tenant":"mooreconc","status":"references_discovered","documents":rows}

class CountyPdfReviewTests(unittest.TestCase):
    def test_validated_case_mentions_only(self):
        report=collect(discovery([row()]),get=lambda r:b"%PDF-test",convert=lambda raw:"RZ-26-02 "+("planning reference "*10))
        self.assertEqual(report["documents"][0]["cases"][0]["status"],"case_mention_only")
        self.assertFalse(report["documents"][0]["publication_allowed"])
    def test_identity(self):
        self.assertFalse(valid(dict(row(),file_url="https://example.org/a.pdf")))
        self.assertFalse(valid(dict(row(),jurisdiction="Vass")))
        self.assertTrue(valid(row()))
    def test_restrictions_stop(self):
        def denied(r):
            raise HTTPError(r["file_url"],403,"Forbidden",{},None)
        report=collect(discovery([row(),row(13)]),get=denied)
        self.assertEqual(report["attempted_document_count"],1)
        self.assertEqual(report["documents"][0]["status"],"restricted")
    def test_budget_and_board_priority(self):
        report=collect(discovery([row(i,"Board of Commissioners") for i in range(10,16)]+[row(20)]),get=lambda r:b"%PDF-test",convert=lambda raw:"text")
        self.assertEqual(report["attempted_document_count"],4)
        self.assertEqual(report["documents"][0]["file_id"],20)
        self.assertEqual(report["unprocessed_reference_count"],3)

    def test_topic_screening_without_case_number(self):
        report=collect(discovery([row()]),get=lambda r:b"%PDF-test",convert=lambda raw:"Proposed subdivision and public hearing. "+("planning discussion "*10))
        doc=report["documents"][0]
        self.assertEqual(doc["cases"],[])
        self.assertEqual({x["topic"] for x in doc["topics"]},{"subdivision","public_hearing"})
        self.assertTrue(all(not x["publication_allowed"] for x in doc["topics"]))
    def test_offset_reaches_remaining_documents(self):
        rows=[row(i) for i in range(10,17)]
        report=collect(discovery(rows),get=lambda r:b"%PDF-test",convert=lambda raw:"text",offset=4)
        self.assertEqual([x["file_id"] for x in report["documents"]],[14,15,16,10])
        self.assertEqual(report["review_offset"],4)

    def test_location_candidates_require_planning_context(self):
        report=collect(discovery([row()]),get=lambda r:b"%PDF-test",convert=lambda raw:"Meeting at 10 Main Street\nRezoning at 6201 NC Highway 211, parcel ID: 12345678\n"+("Planning discussion "*10))
        findings=report["documents"][0]["location_candidates"]
        self.assertEqual({x["value"] for x in findings},{"6201 NC Highway 211","12345678"})
        self.assertTrue(all(not x["publication_allowed"] for x in findings))

    def test_county_reconciliation_never_assigns_jurisdiction(self):
        projects={"vass":{"a":{"parcel_id":"1234-5678"}},"cameron":{"b":{"parcel_id":"12345678"}},"pinehurst":{"c":{"parcel_id":"99999999"}}}
        report=collect(discovery([row()]),get=lambda r:b"%PDF-test",convert=lambda raw:"Rezoning parcel ID: 12345678 "+("planning reference "*10),projects=projects)
        match=report["documents"][0]["reconciliation"][0]
        self.assertEqual(match["possible_matches"],[{"town":"cameron","project_key":"b"},{"town":"vass","project_key":"a"}])
        self.assertFalse(match["jurisdiction_verified"])
        self.assertFalse(match["publication_allowed"])
    def test_unmatched_parcel_remains_review_only(self):
        report=collect(discovery([row()]),get=lambda r:b"%PDF-test",convert=lambda raw:"Rezoning parcel ID: 00012345 "+("planning reference "*10),projects={"vass":{"a":{"parcel_id":"12345"}}})
        match=report["documents"][0]["reconciliation"][0]
        self.assertEqual(match["status"],"no_indexed_match")
        self.assertFalse(match["publication_allowed"])

    def test_address_reconciliation_highway_variants(self):
        projects={"pinehurst":{"a":{"address":"6201 NC Highway 211"}},"vass":{"b":{"address":"6202 NC Highway 211"}}}
        report=collect(discovery([row()]),get=lambda r:b"%PDF-test",convert=lambda raw:"Rezoning at 6201 NC 211 Hwy "+("planning reference "*10),projects=projects)
        match=report["documents"][0]["reconciliation"][0]
        self.assertEqual(match["possible_matches"],[{"town":"pinehurst","project_key":"a"}])
        self.assertFalse(match["jurisdiction_verified"])
        self.assertFalse(match["publication_allowed"])

    def test_minutes_identity_and_priority(self):
        minutes=dict(row(42),document_type="minutes",url="https://mooreconc.portal.civicclerk.com/event/2511/files")
        self.assertTrue(valid(minutes))
        self.assertFalse(valid(dict(minutes,document_type="packet")))
        report=collect(discovery([row(),minutes]),get=lambda r:b"%PDF-test",convert=lambda raw:"text")
        self.assertEqual(report["documents"][0]["document_type"],"minutes")
        self.assertFalse(report["documents"][0]["publication_allowed"])
