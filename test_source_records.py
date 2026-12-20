import unittest
from source_records import conflict_pairs

class DateConflictTests(unittest.TestCase):
    def test_reported_dates_not_corrected(self):
        dates={"proposed":"2026-07-23","approved":"2025-10-29","completed":"2026-12-01"}
        self.assertEqual(conflict_pairs({"dates":dates}),[{"earlier_field":"proposed","earlier_date":"2026-07-23","later_field":"approved","later_date":"2025-10-29"}])
        self.assertEqual(dates["proposed"],"2026-07-23")
    def test_placeholder_and_missing_dates(self):
        self.assertEqual(conflict_pairs({"dates":{"proposed":"2099-01-01","approved":"2026-01-01","completed":None}},"2099-01-01"),[])
