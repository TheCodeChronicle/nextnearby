import json
import tempfile
import unittest
from pathlib import Path
from research_queue import build, flags, aliases, evidence_date_flags
from datetime import date

class ResearchQueueTests(unittest.TestCase):
    def test_flags(self):
        self.assertIn("negative_status_review", flags({"reported_stage": "Rezoning denied"}))
        self.assertIn("event_not_opening", flags({"reported_stage": "Ribbon cutting scheduled"}))
        self.assertIn("missing_source", flags({"source": "not a URL"}))
    def test_queue_preserves_duplicate_evidence_and_holds_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "research").mkdir()
            (root / "data" / "apex").mkdir(parents=True)
            row = {"name": "Example Retail", "jurisdiction": "Apex", "source": "https://example.org"}
            for suffix in ("one", "two"):
                (root / "research" / ("development-candidates-" + suffix + ".json")).write_text(json.dumps({"records": [row]}))
            (root / "data" / "apex" / "projects.json").write_text(json.dumps({"fid:1": {"name": "Example Retail"}}))
            result = build(root)
            self.assertEqual(result["record_count"], 2)
            self.assertFalse(result["publication_allowed"])
            self.assertEqual(result["flags"]["possible_research_duplicate"], 2)
            self.assertEqual(result["flags"]["exact_municipal_name_match"], 2)
            self.assertEqual(len({e["id"] for e in result["records"]}), 2)
    def test_bad_input_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "research").mkdir()
            (root / "research" / "development-candidates-bad.json").write_text("{")
            result = build(root)
            self.assertEqual(len(result["errors"]), 1)
            self.assertEqual(result["record_count"], 0)

    def test_event_date_flags(self):
        as_of = date(2026, 12, 15)
        cases = [(None, "event_date_missing"), ("2026-11", "event_date_not_day_precision"),
                 ("2026-02-30", "event_date_invalid"), ("2027-01-01", "future_event_date"),
                 ("2026-01-01", "older_event_review")]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertIn(expected, evidence_date_flags({"event_date": value}, as_of))
        self.assertEqual(evidence_date_flags({"event_date": "2026-12-01"}, as_of), [])

    def test_explicit_aliases(self):
        self.assertEqual(aliases("Ballantine Dairy Farms (formerly Gallaway Crossing)"),
                         {"ballantine dairy farms", "gallaway crossing"})
        self.assertEqual(aliases("Depot 499 (FKA Example Retail)"),
                         {"depot 499", "example retail"})

    def test_alias_match_stays_within_municipality(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "research").mkdir()
            for city in ("apex", "garner"):
                folder = root / "data" / city
                folder.mkdir(parents=True)
                (folder / "projects.json").write_text(json.dumps({city: {"name": "New Place (formerly Old Plaza)"}}))
            row = {"name": "Old Plaza", "jurisdiction": "Apex", "source": "https://example.org", "event_date": "2026-12-01"}
            (root / "research" / "development-candidates-example.json").write_text(json.dumps({"as_of": "2026-12-15", "records": [row]}))
            result = build(root)
            self.assertEqual(result["records"][0]["municipal_alias_matches"], ["apex"])
            self.assertIn("possible_renamed_project", result["records"][0]["flags"])
            self.assertFalse(result["publication_allowed"])

class PublicationTests(unittest.TestCase):
    def test_historical_publication_guard(self):
        from publish_research import eligible
        base = {"name": "Example Retail", "jurisdiction": "Fuquay-Varina",
                "source": "https://www.fuquay-varina.org/example",
                "reported_stage": "Proposed", "source_freshness": "Historical snapshot",
                "opening_verified": False}
        self.assertTrue(eligible(base))
        cases = [
            {"reported_stage": "Rezoning denied"},
            {"reported_stage": "Conflicting evidence"},
            {"reported_stage": "Ribbon cutting"},
            {"publication_status": "hold_pending_primary_verification"},
            {"source": "https://example.org"},
            {"source": "http://www.fuquay-varina.org/example"},
            {"source_freshness": ""},
            {"opening_verified": True},
            {"opening_verified": None},
        ]
        for change in cases:
            with self.subTest(change=change):
                self.assertFalse(eligible({**base, **change}))
        self.assertFalse(eligible(None))

class SourceInventoryTests(unittest.TestCase):
    def test_shared_sources_and_invalid_urls(self):
        from research_sources import inventory
        q = {"records": [
            {"id": "b", "source": "https://example.org/plan"},
            {"id": "a", "source": "https://example.org/plan"},
            {"id": "c", "source": "https://example.org/other"},
            {"id": "d", "source": None},
            {"id": "e", "source": "file:///tmp/example"},
        ]}
        report = inventory(q)
        self.assertEqual(report["unique_sources"], 2)
        shared = next(s for s in report["sources"] if s["url"].endswith("/plan"))
        self.assertEqual(shared["record_ids"], ["a", "b"])
        self.assertEqual(shared["host"], "example.org")
        self.assertEqual(shared["availability"], "not_checked")
        self.assertFalse(shared["claim_verified"])
        self.assertFalse(report["publication_allowed"])

    def test_empty_inventory(self):
        from research_sources import inventory
        self.assertEqual(inventory({"records": []})["unique_sources"], 0)

class DateCandidateTests(unittest.TestCase):
    def test_extraction_and_collection_reference(self):
        from research_queue import date_candidates
        row = {"reported_stage": "Approved September 3, 2026",
               "source_freshness": "Reviewed December 15, 2026"}
        found = date_candidates(row)
        self.assertEqual([(x["date"], x["kind"]) for x in found],
                         [("2026-09-03", "unclassified_date"), ("2026-12-15", "collection_reference")])
        self.assertNotIn("event_date", row)

    def test_invalid_and_partial_dates(self):
        from research_queue import date_candidates
        self.assertEqual(date_candidates({"reported_stage": "February 30, 2026; 2026-13-01; March 2026"}), [])

if __name__ == "__main__":
    unittest.main()
