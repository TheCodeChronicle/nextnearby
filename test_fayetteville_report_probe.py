import unittest
from fayetteville_report_probe import discover, inspect, approved

class ReportProbeTests(unittest.TestCase):
    def test_links(self):
        markup = '<a href="/files/weekly-building-report-test.csv">one</a><a href="/files/weekly-building-report-test.csv">duplicate</a><a href="https://other.example/monthly-building-report-test.csv">external</a><a href="/files/other.csv">unrelated</a>'
        self.assertEqual(discover(markup), ["https://www.fayettevillenc.gov/files/weekly-building-report-test.csv"])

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
