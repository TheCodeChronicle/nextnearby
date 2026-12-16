import json
import tempfile
import unittest
from pathlib import Path
from research_queue import build, flags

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

if __name__ == "__main__":
    unittest.main()
