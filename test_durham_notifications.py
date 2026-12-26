import unittest
from durham_notifications import parse_notice, reconcile

URL = "https://www.durhamnc.gov/CivicSend/ViewMessage/message/308665"

class NoticeTests(unittest.TestCase):
    def test_review_only_and_invalid_year(self):
        html = """<p>Durham City Council will hold public hearings on December 21, 2026</p>
        <ul><li>Example (BDG2500024)</li><li>Example (Z2500036)</li>
        <li>Example (Z2500036)</li></ul>
        <p>Contact Information:</p><li>Ignore (Z2500001)</li>
        <p>Durham City Council will hold public hearings on January 4, 2026</p>
        <li>Invalid year (Z2500026)</li>"""
        out = parse_notice(html, URL, "2026-12-18")
        self.assertEqual([r["case_number"] for r in out["records"]], ["BDG2500024","Z2500036"])
        self.assertFalse(out["publication_allowed"])
        self.assertTrue(all(not r["publish"] and r["status"]=="scheduled_hearing_only" for r in out["records"]))
        self.assertEqual(len(out["warnings"]), 1)
    def test_reconcile_preserves_separate_cases_and_existing_status(self):
        html = """<p>Durham City Council will hold public hearings on December 21, 2026</p>
        <li>Example (BDG2500024)</li><li>Example (Z2500036)</li><li>Other (Z2500001)</li>"""
        projects = {"a":{"number":"BDG2500024","status":"Proposed"},
                    "b":{"number":"Z2500036","status":"Approved"},
                    "c":{"number":"Z2500036","status":"Proposed"}}
        report = reconcile(parse_notice(html, URL, "2026-12-18"), projects)
        self.assertEqual([r["reconciliation"] for r in report["records"]],
                         ["existing_case","ambiguous_case","unmatched_case"])
        self.assertEqual(report["records"][1]["existing_project_keys"], ["b","c"])
        self.assertEqual(projects["b"]["status"], "Approved")
        self.assertFalse(report["publication_allowed"])
        self.assertTrue(all(not r["publish"] for r in report["records"]))

    def test_source_guard(self):
        with self.assertRaises(ValueError):
            parse_notice("", "https://example.org", "2026-12-18")

if __name__ == "__main__":
    unittest.main()
