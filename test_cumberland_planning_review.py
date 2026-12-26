import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from cumberland_planning_documents import discover, discover_inline, HOST
from municipal_source_priorities import candidates, shared_sources, report
from collect_cumberland_review import collect, fetch_with_retry
from urllib.error import HTTPError

BASE = "https://" + HOST + "/departments/planning-group/planning-and-inspections/public-notices"
PDF = "/docs/default-source/planning-documents/public-notices/zon-26-0048.pdf"
HTML = f'<a href="{PDF}">ZON-26-0048 hearing notice</a><a href="{PDF}#page=2">duplicate</a>'

class SourceTests(unittest.TestCase):
    def test_document_deduplication(self):
        rows = discover(HTML, BASE)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["case_ids"], ["ZON-26-0048"])
        self.assertTrue(rows[0]["review_required"])

    def test_reject_untrusted_links(self):
        html = f'<a href="https://example.com{PDF}">Notice</a><a href="http://{HOST}{PDF}">Notice</a><a href="/unrelated/agenda.pdf">Agenda</a>'
        self.assertEqual(discover(html, BASE), [])
        with self.assertRaises(ValueError):
            discover(HTML, "https://example.com/")

    def test_inline_notice_distinct_cases(self):
        html = '<h3>Rezoning ZON-26-0048</h3><button>Public hearing ZON-26-0061</button><h4>Zoning ZON-26-0048</h4>'
        rows = discover_inline(html, BASE)
        self.assertEqual([r["case_ids"] for r in rows], [["ZON-26-0048"], ["ZON-26-0061"]])
        self.assertEqual(len({r["candidate_key"] for r in rows}), 2)
        self.assertTrue(all(r["review_required"] for r in rows))
        self.assertEqual(discover_inline(html, "https://example.com/"), [])

    def test_shared_collection(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "towns").mkdir()
            for slug in ("wade", "godwin"):
                config = {"slug": slug, "name": slug.title(), "county": "Cumberland",
                          "agendas": {"type": "none"}, "projects": {"type": "none"},
                          "display": {"map_page": BASE, "agenda_center": BASE}}
                (root / "towns" / (slug + ".json")).write_text(json.dumps(config))
            sources = shared_sources(candidates(root))
            self.assertEqual(len(sources), 1)
            self.assertEqual(sources[0]["towns"], ["godwin", "wade"])
            report = collect(root, loader=lambda url: HTML + '<h3>Rezoning ZON-26-0061</h3>')
            self.assertFalse(report["publication_allowed"])
            self.assertEqual(report["record_count"], 2)
            self.assertIsNone(report["records"][0]["jurisdiction"])
            self.assertEqual(report["records"][0]["potential_service_areas"], ["godwin", "wade"])
            self.assertEqual(report["records"][0]["review_status"], "pending_manual_review")
            def fail(url):
                raise TimeoutError("source timeout")
            failed = collect(root, loader=fail, sleeper=lambda _: None)
            self.assertEqual(failed["record_count"], 0)
            self.assertEqual(failed["sources"][0]["status"], "source_error")

    def test_county_priority_summary(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "towns").mkdir()
            for slug, county in (("alpha", "Wake"), ("beta", "Lee")):
                config = {"slug": slug, "name": slug.title(), "county": county,
                          "agendas": {"type": "example"}, "projects": {"type": "none"}}
                (root / "towns" / (slug + ".json")).write_text(json.dumps(config))
                folder = root / "data" / slug
                folder.mkdir(parents=True)
                if slug == "alpha":
                    (folder / "state.json").write_text(json.dumps({"agenda_checked": "2026-12-25", "agenda_result_count": 0}))
            result = report(root)
            self.assertFalse(result["publication_allowed"])
            self.assertEqual(result["priority_count"], 4)
            self.assertEqual(result["county_summary"]["Wake"]["reasons"], {"empty_source": 1, "not_connected": 1})
            self.assertEqual(result["county_summary"]["Wake"]["without_candidate_links"], 2)
            self.assertEqual(result["county_summary"]["Lee"]["reasons"], {"not_verified": 1, "not_connected": 1})
            self.assertEqual(result["county_summary"]["Lee"]["without_candidate_links"], 2)

    def test_retry_transient_not_denied(self):
        calls = []
        def transient(url):
            calls.append(url)
            if len(calls) == 1:
                raise TimeoutError("timeout")
            return HTML
        self.assertEqual(fetch_with_retry(BASE, transient, lambda _: None), (HTML, 2))
        self.assertEqual(len(calls), 2)
        calls.clear()
        def denied(url):
            calls.append(url)
            raise HTTPError(url, 403, "Denied", {}, None)
        with self.assertRaises(HTTPError):
            fetch_with_retry(BASE, denied, lambda _: None)
        self.assertEqual(len(calls), 1)

    def test_catalog_only_municipalities_are_prioritized(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "towns").mkdir()
            catalog = {"places": {
                "nc-example": {"name": "Example", "type": "municipality", "primary_county": "Moore"},
                "nc-region": {"name": "Region", "type": "region", "primary_county": "Moore"}}}
            (root / "regions.json").write_text(json.dumps(catalog))
            rows = candidates(root)
            self.assertEqual(len(rows), 2)
            self.assertEqual({row["source"] for row in rows}, {"agendas", "projects"})
            self.assertTrue(all(row["reason"] == "not_onboarded" for row in rows))
            self.assertEqual(report(root)["county_summary"]["Moore"]["town_count"], 1)

if __name__ == "__main__":
    unittest.main()
