import unittest
from source_records import conflict_pairs

class DateConflictTests(unittest.TestCase):
    def test_reported_dates_not_corrected(self):
        dates={"proposed":"2026-07-23","approved":"2025-10-29","completed":"2026-12-01"}
        self.assertEqual(conflict_pairs({"dates":dates}),[{"earlier_field":"proposed","earlier_date":"2026-07-23","later_field":"approved","later_date":"2025-10-29"}])
        self.assertEqual(dates["proposed"],"2026-07-23")
    def test_placeholder_and_missing_dates(self):
        self.assertEqual(conflict_pairs({"dates":{"proposed":"2099-01-01","approved":"2026-01-01","completed":None}},"2099-01-01"),[])

    def test_ashburn_report_is_narrowly_scoped(self):
        from datetime import datetime
        import apexmap
        from source_records import date_evidence
        def epoch(day):
            return int(datetime.fromisoformat(day+"T00:00:00+00:00").timestamp()*1000)
        attrs = dict(FID=574, Name="Ashburn", Status="Approved",
                     Submittal_Date=epoch("2026-07-23"), Action_Date=epoch("2025-10-29"))
        row = apexmap.record({"attributes":attrs})
        self.assertEqual(row["dates"]["proposed"], "2024-06-03")
        self.assertFalse(conflict_pairs(row))
        self.assertTrue(date_evidence("Apex", row).endswith("#page=7"))
        for change in [dict(FID=575),dict(Name="Another plan"),dict(Action_Date=epoch("2025-11-01"))]:
            self.assertTrue(conflict_pairs(apexmap.record({"attributes":dict(attrs,**change)})))
