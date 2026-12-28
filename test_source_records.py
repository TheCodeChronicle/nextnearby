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

    def test_revision_context_stops_on_changed_dates(self):
        from source_records import action_context
        row = {"number":"ASR-0026-2022","dates":{"proposed":"2025-08-06","approved":"2022-10-26"}}
        note, url = action_context("Raleigh",row)
        self.assertIn("revision",note)
        self.assertTrue(url.endswith("ASR-0026-2022_AA.pdf"))
        self.assertIsNone(action_context("Cary",row))
        row["dates"]["approved"]="2026-01-02"
        self.assertIsNone(action_context("Raleigh",row))

    def test_unconfirmed_source_notes_never_replace_milestones(self):
        from source_records import action_context
        for town,key,num,submitted,approved,final in [
                ("Cary","an:22-dp-7716","22-DP-7716","2025-07-11","2023-09-12",None),
                ("Raleigh","pl:sub-0007-2022","SUB-0007-2022","2025-08-12","2023-03-09",None),
                ("Clayton","oid:55","2024-114-SP_CD","2024-10-04","2024-08-21",None),
                ("Clayton","oid:151","2022-195-CZM","2025-11-05","2024-03-18",None),
                ("Wendell","permit:wake:cbpr-173805-2026","CBPR-173805-2026","2026-06-17","2026-07-07","2026-06-24")]:
            row=dict(key=key,number=num,dates=dict(proposed=submitted,approved=approved,completed=final))
            original=row['dates'].copy()
            self.assertTrue(action_context(town,row)[1].startswith('https://'))
            self.assertEqual(row['dates'],original)
            self.assertIsNone(action_context(town,dict(row,number='different')))
            self.assertIsNone(action_context(town,dict(row,dates=dict(original,approved=None))))
