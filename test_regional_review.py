import unittest
from regional_pdf_evidence import enrich, document_url
from http.client import InvalidURL
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from regional_project_matching import match
from regional_review_priority import prioritize
from consolidate_regional_review import consolidate
from collect_regional_review import discover, collect, SameOriginRedirect
from urllib.request import Request
from urllib.error import HTTPError
from vass_meeting_documents import discover as vass
class RegionalTests(unittest.TestCase):
    def test_inventory_catalog_only(self):
        from unittest.mock import patch
        from collect_regional_review import inventory
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "towns").mkdir()
            (root / "towns" / "configured.json").write_text(json.dumps({
                "base": "https://example.gov", "display": {"agenda_center": "https://example.gov/agendas"}
            }), encoding="utf-8")
            rows = [
                {"slug": "alamance", "town": "Alamance", "source": "agendas", "reason": "not_onboarded"},
                {"slug": "configured", "town": "Configured", "source": "agendas", "reason": "not_connected"}
            ]
            with patch("collect_regional_review.candidates", return_value=rows), patch("collect_regional_review.SOURCES", []):
                self.assertEqual(inventory(root), [{"url": "https://example.gov/agendas", "areas": ["Configured"]}])
    def test_targeted_areas(self):
        from collect_regional_review import select_areas
        sources = [{"url":"https://townofgoldston.gov/meetings/","areas":["Goldston"]}, {"url":"https://example.gov/","areas":["Other"]}]
        self.assertEqual(select_areas(sources, [" goldston "]), sources[:1])
        self.assertEqual(select_areas(sources, []), sources)
        self.assertEqual(select_areas(sources, ["unknown"]), [])
    def test_goldston_document_discovery(self):
        report = collect([{"url":"https://townofgoldston.gov/meetings/","areas":["Goldston"]}], lambda _: '<a href="/uploads/meeting-minutes.pdf">Minutes</a><a href="https://example.org/agenda.pdf">Agenda</a>')
        self.assertEqual(report["record_count"], 1)
        self.assertFalse(report["publication_allowed"])
        self.assertIsNone(report["records"][0]["jurisdiction"])
    def test_county_historical_document(self):
        rows = discover('<a href="/home/showpublisheddocument/123/456">Planning Board Minutes</a>', "https://www.chathamcountync.gov/archive")
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["review_required"])
    def test_siler_case_and_access_restriction(self):
        base="https://www.silercity.gov/AgendaCenter"
        report=prioritize(collect([{"url":base,"areas":["Siler City"]}],lambda _: '<a href="/agenda1.pdf">Agenda R26-1002</a><a href="/agenda2.pdf">Agenda</a>'))
        self.assertEqual(report["records"][0]["metadata_case_candidates"],["R26-1002"])
        calls=[]
        def denied(url):
            calls.append(url)
            raise HTTPError(url,403,"Forbidden",None,None)
        result=enrich(report,loader=denied,include_standard=True)
        self.assertEqual(len(calls),1)
        self.assertEqual(result["records"][1]["pdf_evidence_status"],"skipped_access_restricted")
        self.assertFalse(result["publication_allowed"])

    def test_pdf_batch_rotation(self):
        base="https://www.silercity.gov/AgendaCenter"
        report=prioritize(collect([{"url":base,"areas":["Siler City"]}],lambda _: "".join(f'<a href="/agenda{i:02d}.pdf">Agenda</a>' for i in range(25))))
        batches=[]
        for batch in range(3):
            result=enrich(report,loader=lambda _: "Planning Board",include_standard=True,batch=batch)
            batches.append({r["url"] for r in result["records"] if r["pdf_evidence_status"]=="text_extracted"})
            self.assertEqual(result["pdf_batch_count"],3)
        self.assertEqual([len(s) for s in batches],[12,12,1])
        self.assertEqual(len(set.union(*batches)),25)
        self.assertEqual(enrich(report,loader=lambda _: "Planning Board",include_standard=True,batch=3)["pdf_batch_index"],0)
        with self.assertRaises(ValueError):
            enrich(report,batch=-1)

    def test_pdf_history_progress(self):
        base="https://www.silercity.gov/AgendaCenter"
        report=prioritize(collect([{"url":base,"areas":["Siler City"]}],lambda _: "".join(f'<a href="/agenda{i:02d}.pdf">Agenda</a>' for i in range(25))))
        first=enrich(report,loader=lambda _: "Planning Board",include_standard=True,history={"publication_allowed":False,"records":[]})
        second=enrich(report,loader=lambda _: "Planning Board",include_standard=True,history=first)
        third=enrich(report,loader=lambda _: "Planning Board",include_standard=True,history=second)
        self.assertEqual([r["pdf_extraction_attempted"] for r in (first,second,third)],[12,12,1])
        self.assertEqual(third["pdf_extraction_outcomes"],{"text_extracted":25})
        self.assertEqual(sum(bool(r.get("pdf_evidence_reused")) for r in third["records"]),24)
        self.assertFalse(third["publication_allowed"])
        with self.assertRaises(ValueError):
            enrich(report,history={"publication_allowed":True})

    def test_links(self):
        base="https://www.vwpnc.org/agenda.aspx"
        html='<a href="/files/agenda.pdf">Planning agenda</a><a href="/files/agenda.pdf#page=2">Agenda</a><a href="https://example.org/agenda.pdf">Agenda</a><a href="/files/menu.pdf">Menu</a>'
        self.assertEqual(len(discover(html,base)),1)
        self.assertEqual(discover(html,base)[0]["url"],"https://www.vwpnc.org/files/agenda.pdf")
    def test_civicengage(self):
        base="https://www.moorecountync.gov/agendacenter"
        self.assertEqual(len(discover('<a href="/AgendaCenter/ViewFile/Agenda/_123">Agenda</a>',base)),1)
    def test_vass(self):
        html='<a href="/apps/boards/meetings/viewdoc/agenda.ashx?meetingid=123">December 14, 2026 agenda</a>'
        self.assertEqual(vass(html)[0]["meeting_date"],"2026-12-14")
    def test_review_isolation(self):
        base="https://www.vwpnc.org/agenda.aspx"
        report=collect([{"url":base,"areas":["Whispering Pines"]}],lambda url:'<a href="/agenda.pdf">Agenda</a>')
        self.assertFalse(report["publication_allowed"])
        self.assertIsNone(report["records"][0]["jurisdiction"])
        self.assertEqual(report["records"][0]["review_status"],"pending_manual_review")
    def test_direct_pdf(self):
        url="https://www.moorecountync.gov/DocumentCenter/View/3272/TOWN-OF-TAYLORTOWN"
        report=collect([{"url":url,"areas":["Taylortown"]}],lambda _:{"pdf_url":url})
        self.assertEqual(report["record_count"],1)
        self.assertIsNone(report["records"][0]["jurisdiction"])
        self.assertFalse(report["publication_allowed"])

    def test_restricted_source(self):
        url="https://www.vwpnc.org/agenda.aspx"
        def fail(_):
            raise HTTPError(url,403,"Forbidden",None,None)
        report=collect([{"url":url,"areas":[]}],fail)
        self.assertEqual(report["sources"][0]["status"],"access_restricted")
        self.assertEqual(report["sources"][0]["http_status"],403)

    def test_redirect_policy(self):
        handler=SameOriginRedirect()
        req=Request("https://www.vwpnc.org/agenda.aspx")
        self.assertIsNone(handler.redirect_request(req,None,301,"Moved",{},"https://example.org/agenda.aspx"))
        self.assertIsNone(handler.redirect_request(req,None,301,"Moved",{},"http://www.vwpnc.org/agenda.aspx"))
        approved=handler.redirect_request(req,None,301,"Moved",{},"https://www.vwpnc.org/agendas")
        self.assertEqual(approved.full_url,"https://www.vwpnc.org/agendas")

    def test_consolidation(self):
        base="https://www.vwpnc.org/agenda.aspx"
        second="https://www.vwpnc.org/planning"
        loader=lambda _: '<a href="/agenda.pdf">Agenda</a>'
        first=collect([{"url":base,"areas":["Whispering Pines"]}],loader)
        later=collect([{"url":second,"areas":["Moore County"]}],loader)
        report=consolidate([first,later])
        self.assertEqual(report["record_count"],1)
        self.assertEqual(report["source_count"],2)
        self.assertEqual(report["records"][0]["index_urls"],sorted([base,second]))
        self.assertEqual(report["records"][0]["potential_service_areas"],["Moore County","Whispering Pines"])
        self.assertFalse(report["publication_allowed"])
        with self.assertRaises(ValueError):
            consolidate([{"publication_allowed":True}])

    def test_priority(self):
        base="https://www.vwpnc.org/agenda.aspx"
        report=collect([{"url":base,"areas":["Whispering Pines"]}],lambda _: '<a href="/rezoning.pdf">Rezoning RZ-26-02</a><a href="/agenda.pdf">Agenda</a>')
        ranked=prioritize(report)
        self.assertEqual(ranked["review_priorities"],{"high":1,"standard":1})
        self.assertEqual(ranked["records"][0]["metadata_case_candidates"],["RZ-26-02"])
        self.assertFalse(ranked["records"][0]["document_contents_reviewed"])
        self.assertIsNone(ranked["records"][0]["jurisdiction"])
        self.assertFalse(ranked["publication_allowed"])

    def test_existing_project_matching(self):
        base="https://www.vwpnc.org/agenda.aspx"
        report=prioritize(collect([{"url":base,"areas":["Whispering Pines"]}],lambda _: '<a href="/rezoning.pdf">Rezoning RZ-26-02</a><a href="/agenda.pdf">Agenda</a>'))
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/"data"/"vass"
            folder.mkdir(parents=True)
            (folder/"projects.json").write_text(json.dumps({"rz-26-02":{"name":"Existing project","link":"https://www.vwpnc.org/rezoning.pdf#page=2"}}))
            result=match(report,root)
        self.assertEqual(result["matching_summary"],{"possible_existing_reference":1,"no_metadata_match":1})
        self.assertEqual({m["reason"] for m in result["records"][0]["possible_existing_projects"]},{"case_reference","shared_source_url"})
        self.assertIsNone(result["records"][0]["jurisdiction"])
        self.assertFalse(result["publication_allowed"])

    def test_pdf_evidence(self):
        base="https://www.vwpnc.org/agenda.aspx"
        report=prioritize(collect([{"url":base,"areas":["Whispering Pines"]}],lambda _: '<a href="/rezoning.pdf">Rezoning RZ-26-02</a><a href="/agenda.pdf">Agenda</a>'))
        result=enrich(report,loader=lambda _: "Public hearing RZ-26-02 for rezoning",limit=1)
        self.assertEqual(result["pdf_extraction_attempted"],1)
        self.assertEqual(result["records"][0]["pdf_evidence_status"],"text_extracted")
        self.assertEqual(result["records"][0]["pdf_evidence"][0]["case_references"],["RZ-26-02"])
        self.assertFalse(result["records"][0]["document_contents_reviewed"])
        self.assertEqual(result["records"][1]["pdf_evidence_status"],"not_attempted")
        self.assertFalse(result["publication_allowed"])
        def fail(_): raise TimeoutError("timeout")
        self.assertEqual(enrich(report,loader=fail,limit=1)["records"][0]["pdf_evidence_status"],"extraction_error")

    def test_pdf_case_matching(self):
        base="https://www.vwpnc.org/agenda.aspx"
        report=prioritize(collect([{"url":base,"areas":["Whispering Pines"]}],lambda _: '<a href="/planning-board.pdf">Planning Board</a>'))
        report=enrich(report,loader=lambda _: "Public hearing RZ-26-02",limit=1)
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/"data"/"vass"
            folder.mkdir(parents=True)
            (folder/"projects.json").write_text(json.dumps({"rz-26-02":{"name":"Existing case"}}))
            result=match(report,root)
        self.assertEqual(result["records"][0]["possible_existing_projects"],[{"town_slug":"vass","project_key":"rz-26-02","reason":"pdf_case_reference"}])
        self.assertIsNone(result["records"][0]["jurisdiction"])
        self.assertFalse(result["publication_allowed"])

    def test_pdf_url_encoding(self):
        self.assertEqual(document_url("https://pinelevel.org/Minutes/Planning Board.pdf"),"https://pinelevel.org/Minutes/Planning%20Board.pdf")
        self.assertEqual(document_url("https://pinelevel.org/Minutes/Planning%20Board.pdf"),"https://pinelevel.org/Minutes/Planning%20Board.pdf")
        with self.assertRaises(ValueError):
            document_url("https://pinelevel.org/Minutes/\nBoard.pdf")
        report=prioritize(collect([{"url":"https://pinelevel.org/","areas":["Pine Level"]}],lambda _: '<a href="/planning-board.pdf">Planning Board</a>'))
        def fail(_): raise InvalidURL("invalid path")
        self.assertEqual(enrich(report,loader=fail)["records"][0]["pdf_evidence_status"],"extraction_error")

    def test_failure(self):
        def fail(url): raise TimeoutError("timeout")
        report=collect([{"url":"https://www.vwpnc.org/agenda.aspx","areas":[]}],fail)
        self.assertEqual(report["sources"][0]["status"],"source_error")
if __name__=="__main__": unittest.main()
