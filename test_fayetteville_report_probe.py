import unittest
from datetime import date
from fayetteville_report_probe import discover, inspect, approved, select_reports

class ReportProbeTests(unittest.TestCase):
    def test_links(self):
        markup = '<a href="/files/weekly-building-report-test.csv">one</a><a href="/files/weekly-building-report-test.csv">duplicate</a><a href="https://other.example/monthly-building-report-test.csv">external</a><a href="/files/other.csv">unrelated</a>'
        self.assertEqual(discover(markup), ["https://www.fayettevillenc.gov/files/weekly-building-report-test.csv"])

    def test_latest_reports_across_year_boundary(self):
        base = "https://www.fayettevillenc.gov/files/"
        names = [
            "weekly-building-report-12-20-2026-thru-12-26-2026.csv",
            "weekly-building-report-12-27-2026-thru-01-02-2027.csv",
            "weekly-building-report-01-03-2027-thru-01-09-2027.csv",
            "weekly-building-report-02-30-2026-thru-03-01-2026.csv",
            "monthly-building-report-november-2026.csv",
            "monthly-building-report-december-2026.csv",
            "monthly-building-report-february-2027.csv",
        ]
        self.assertEqual(select_reports([base + n for n in names], date(2027, 1, 3)),
                         [base + names[1], base + names[5]])

    def test_untrusted_invalid_and_reversed_reports(self):
        base = "https://www.fayettevillenc.gov/files/"
        urls = [
            "https://external.example/monthly-building-report-december-2026.csv",
            base + "weekly-building-report-12-26-2026-thru-12-20-2026.csv",
            base + "weekly-building-report-12-01-2026-thru-12-20-2026.csv",
            base + "monthly-building-report-invalid-2026.csv",
        ]
        self.assertEqual(select_reports(urls, date(2026, 12, 31)), [])

    def test_csv(self):
        self.assertEqual(inspect(b'Permit,Type\n1,Commercial\n2,Residential\n'), {"headers":["Permit","Type"],"data_rows":2,"inconsistent_width_rows":0})

    def test_width(self):
        self.assertEqual(inspect(b'A,B\n1\n')["inconsistent_width_rows"], 1)

    def test_html_rejected(self):
        with self.assertRaises(ValueError):
            inspect(b'<html>Not found</html>')

    def test_unapproved(self):
        self.assertFalse(approved("http://www.fayettevillenc.gov/file.csv"))
        self.assertFalse(approved("https://www.fayettevillenc.gov.other.example/file.csv"))
        self.assertFalse(approved("https://user@www.fayettevillenc.gov/file.csv"))

if __name__ == "__main__":
    unittest.main()
