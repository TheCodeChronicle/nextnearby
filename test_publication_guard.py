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

if __name__ == "__main__":
    unittest.main()
