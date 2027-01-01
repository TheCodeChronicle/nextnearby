import unittest
from publication_guard import compare, identifiers, FILES

def rows(n, prefix="id"):
    return [{"id":f"{prefix}{i}"} for i in range(n)]

class PublicationGuardTest(unittest.TestCase):
    def test_additions_pass(self):
        self.assertFalse(compare(rows(100), rows(105), FILES[0])["blocked"])
    def test_bulk_loss_blocks_even_when_replaced(self):
        report=compare(rows(100), rows(94)+rows(20,"new"), FILES[0])
        self.assertTrue(report["blocked"])
        self.assertEqual(report["removed"],6)
    def test_small_correction_is_reported(self):
        report=compare({"businesses":rows(100)},{"businesses":rows(99)},FILES[1])
        self.assertFalse(report["blocked"])
        self.assertEqual(report["removed_ids"],["id99"])
    def test_empty_and_duplicate_fail(self):
        for data in ([],[{"id":"a"},{"id":"a"}],[{}]):
            with self.assertRaises(ValueError):
                identifiers(data,FILES[0])


class ArchiveEvidenceTests(unittest.TestCase):
    def test_saved_identity_is_stable(self):
        from publish_search import tracking_id
        self.assertEqual(tracking_id("raleigh","rz:z-19-2025"), "4dc2c66d4679f29422671c01ba9c3db6")

    def test_only_appended_matching_archive_is_accepted(self):
        import json, tempfile
        from pathlib import Path
        from unittest.mock import patch
        from publication_guard import check_archives
        from publish_search import tracking_id
        key = "case-1"
        row = dict(id=tracking_id("apex",key),slug="apex",town="Apex",name="Example",
                   record_source="https://example.org/1")
        event = dict(absent_on="2026-12-31",project=dict(name="Example",link=row["record_source"]))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "data/apex/project-archive.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({key:[event]}))
            for old, source, blocked in [
                ({},row["record_source"],False),
                ({key:[event]},row["record_source"],True),
                ({},"https://example.org/2",True),
                ({},None,True)
            ]:
                report = compare(rows(100)+[row],rows(100),FILES[0])
                with patch("publication_guard.subprocess.check_output",
                           side_effect=[b"entry",json.dumps(old).encode()]):
                    check_archives(report,[dict(row,record_source=source)],root,"HEAD")
                self.assertEqual(report["blocked"],blocked)
                self.assertEqual(report["needs_review"],[row["id"]] if blocked else [])

if __name__ == "__main__":
    unittest.main()
