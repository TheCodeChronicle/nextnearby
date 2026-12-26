import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from cumberland_planning_documents import discover, HOST
from municipal_source_priorities import candidates, shared_sources
from collect_cumberland_review import collect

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
            report = collect(root, loader=lambda url: HTML)
            self.assertFalse(report["publication_allowed"])
            self.assertEqual(report["record_count"], 1)
            self.assertIsNone(report["records"][0]["jurisdiction"])
            self.assertEqual(report["records"][0]["potential_service_areas"], ["godwin", "wade"])
            self.assertEqual(report["records"][0]["review_status"], "pending_manual_review")
            def fail(url):
                raise TimeoutError("source timeout")
            failed = collect(root, loader=fail)
            self.assertEqual(failed["record_count"], 0)
            self.assertEqual(failed["sources"][0]["status"], "source_error")

if __name__ == "__main__":
    unittest.main()
