import unittest
from publish_history import merge

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.event={"id":"abc","date":"2026-12-15","event":"Recorded status changed","stage":"approved","previous_stage":"proposed","name":"Example"}
    def test_idempotence(self):
        first=merge([], [self.event])
        self.assertEqual(first,merge(first,[self.event]))
    def test_retains_previous_events(self):
        second={**self.event,"date":"2026-12-16","stage":"completed","previous_stage":"approved"}
        rows=merge([self.event],[second])
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["stage"],"completed")
    def test_missing_record_not_deleted(self):
        self.assertEqual(len(merge([self.event],[])),1)
    def test_same_day_distinct_transitions(self):
        other={**self.event,"stage":"completed","previous_stage":"approved"}
        self.assertEqual(len(merge([self.event],[other])),2)
if __name__=="__main__":
    unittest.main()
