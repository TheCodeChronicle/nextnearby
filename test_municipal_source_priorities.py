import json
import tempfile
import unittest
from pathlib import Path
from municipal_source_priorities import report

class EmptySourceTests(unittest.TestCase):
    def test_connected_empty_sources_are_reviewed_not_declared_failed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "towns").mkdir()
            (root / "data/example").mkdir(parents=True)
            (root / "towns/example.json").write_text(json.dumps({
                "slug":"example","name":"Example","county":"Example",
                "agendas":{"type":"rss"},"projects":{"type":"arcgis"},
                "display":{"agenda_center":"https://example.invalid/agendas"}
            }))
            state = root / "data/example/state.json"
            state.write_text(json.dumps({"agenda_checked":"2026-12-26",
                "agenda_result_count":0,"project_coverage":"empty_source"}))
            result = report(root)
            self.assertFalse(result["publication_allowed"])
            self.assertEqual(result["priority_count"],2)
            self.assertEqual({r["reason"] for r in result["priorities"]},{"empty_source"})
            self.assertEqual(result["county_summary"]["Example"]["reasons"]["empty_source"],2)
            health = result["configuration_health"]
            self.assertEqual(health["municipalities_affected"], 1)
            self.assertEqual(health["reason_counts"], {"empty_source": 2})
            self.assertEqual(health["source_counts"], {"agendas": 1, "projects": 1})
            self.assertEqual(health["without_candidate_links"], 1)
            state.write_text(json.dumps({"agenda_errors":1,
                "agenda_checked":"2026-12-26","project_coverage":"available"}))
            result = report(root)
            self.assertEqual(result["priority_count"],1)
            self.assertEqual(result["priorities"][0]["reason"],"source_error")

if __name__ == "__main__":
    unittest.main()
