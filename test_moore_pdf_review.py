import unittest
from urllib.error import HTTPError
from moore_pdf_review import collect, review_cases, valid_url

URL="https://www.townofvassnc.gov/apps/boards/meetings/viewdoc/packet.ashx?meetingid=10791"
class PDFReviewTests(unittest.TestCase):
    def test_case_mentions_are_not_decisions(self):
        projects={"rz-26-02":{"status":"Hearing noticed"},"cz-2673":{"status":"Approved"}}
        cases=review_cases("RZ-26-02 and CZ-2673\fRZ-26-02",projects)
        self.assertEqual(len(cases),2)
        self.assertEqual(cases[1]["pages"],[1,2])
        self.assertEqual(cases[1]["existing_project_keys"],["rz-26-02"])
        self.assertTrue(all(r["status"]=="case_mention_only" and not r["publication_allowed"] for r in cases))
        self.assertEqual(projects["rz-26-02"]["status"],"Hearing noticed")
    def test_validate_and_hold(self):
        self.assertTrue(valid_url(URL,"vass"))
        self.assertFalse(valid_url(URL+"&extra=1","vass"))
        self.assertFalse(valid_url(URL,"foxfire"))
        self.assertFalse(valid_url(URL.replace("10791","abc"),"vass"))
        data={"documents":[{"town":"vass","url":URL},{"town":"vass","url":URL}]}
        report=collect(data,{"vass":{"rz-26-02":{}}},get=lambda *_:b"%PDF-fixture",convert=lambda _:"RZ-26-02 "+"x"*120,pause=lambda _:None)
        self.assertEqual(len(report["documents"]),1)
        self.assertEqual(report["documents"][0]["status"],"readable_pdf")
        self.assertFalse(report["publication_allowed"])
        bad=collect(data,{},get=lambda *_:b"<html>",convert=self.fail,pause=lambda _:None)
        self.assertEqual(bad["documents"][0]["status"],"manual_review")
    def test_stop_on_restriction(self):
        urls=[URL,URL.replace("10791","10792")]
        def denied(url,town):
            raise HTTPError(url,403,"Forbidden",None,None)
        result=collect({"documents":[{"town":"vass","url":u} for u in urls]}, {},get=denied,pause=lambda _:None)
        self.assertEqual(len(result["documents"]),1)
        self.assertEqual(result["documents"][0]["status"],"restricted")

    def test_restricted_discovery_remains_visible(self):
        sources=[{"town":"vass","status":"restricted","http_status":403}]
        result=collect({"sources":sources,"documents":[]},{},get=self.fail,pause=lambda _:None)
        self.assertEqual(result["source_status"],sources)
        self.assertEqual(result["discovered_document_count"],0)
        self.assertFalse(result["publication_allowed"])

    def test_round_robin_prevents_one_town_consuming_budget(self):
        rows=[{"town":"vass","url":URL.replace("10791",str(i)),"meeting_date":"2026-12-01"} for i in range(100,110)]
        rows.append({"town":"whispering-pines","url":"https://www.vwpnc.org/docs/agenda.pdf","meeting_date":"2026-12-20"})
        rows.append({"town":"foxfire","url":"https://www.foxfirenc.gov/docs/agenda.pdf","meeting_date":"2026-12-20"})
        report=collect({"documents":rows},{},get=lambda *_:b"%PDF-fixture",convert=lambda _:"x"*120,pause=lambda _:None)
        self.assertEqual([r["town"] for r in report["documents"][:3]],["vass","whispering-pines","foxfire"])
        self.assertEqual(report["attempted_document_count"],6)
        self.assertEqual(report["unprocessed_reference_count"],6)

    def test_newest_document_prioritized_within_town(self):
        rows=[{"town":"vass","url":URL,"meeting_date":"2026-12-01"},
              {"town":"vass","url":URL.replace("10791","10792"),"meeting_date":"2026-12-21"}]
        report=collect({"documents":rows},{},get=lambda *_:b"%PDF-fixture",convert=lambda _:"x"*120,pause=lambda _:None)
        self.assertEqual(report["documents"][0]["meeting_date"],"2026-12-21")
