import unittest
from expansion_classification import stage_energov

class ConflictTests(unittest.TestCase):
    def test_versions_are_held(self):
        row=dict(PERMITNUMBER="sample",TYPE="Building (Commercial)",
                 WORKCLASS="New Construction",STATUS="Issued",CITY="Wade")
        other=dict(row,CITY="Falcon",STATUS="Complete")
        result=stage_energov([row,other,other],"cumberland-energov-permits")
        self.assertEqual(result["candidates"],[])
        self.assertEqual(result["conflicts"][0]["differences"],["stage","provisional_city"])
        self.assertFalse(result["conflicts"][0]["publication_allowed"])
        self.assertEqual(result["duplicate_count"],0)
        same=stage_energov([row,row,row],"cumberland-energov-permits")
        self.assertEqual(same["duplicate_count"],2)
        self.assertEqual(len(same["candidates"]),1)
