import copy
import json
from pathlib import Path
import unittest
from apex_source_links import REPAIRS, preserve_links

class ApexSourceLinkTests(unittest.TestCase):
    def test_all_reviewed_urls_preserved_without_other_changes(self):
        self.assertEqual(len(REPAIRS), 30)
        projects = {key: {"link": old, "status": "Proposed", "dates": {"approved": None}, "name": key}
                    for key, (old, new) in REPAIRS.items()}
        expected = copy.deepcopy(projects)
        for key, (_, new) in REPAIRS.items():
            expected[key]["link"] = new
        self.assertEqual(preserve_links(projects), 30)
        self.assertEqual(projects, expected)
        self.assertEqual(preserve_links(projects), 0)
        self.assertEqual(projects, expected)

    def test_unknown_and_changed_links_remain_untouched(self):
        key, (old, new) = next(iter(REPAIRS.items()))
        projects = {key: {"link": "https://www.apexnc.org/DocumentCenter/View/999999"},
                    "unrelated": {"link": old}}
        expected = copy.deepcopy(projects)
        self.assertEqual(preserve_links(projects), 0)
        self.assertEqual(projects, expected)

    def test_missing_records_not_created(self):
        projects = {}
        self.assertEqual(preserve_links(projects), 0)
        self.assertEqual(projects, {})

    def test_committed_dataset_has_no_known_obsolete_links(self):
        root = Path(__file__).resolve().parent
        projects = json.loads((root / "data" / "apex" / "projects.json").read_text())
        for key, (old, new) in REPAIRS.items():
            if key in projects:
                with self.subTest(key=key):
                    self.assertNotEqual(projects[key].get("link"), old)

if __name__ == "__main__":
    unittest.main()
