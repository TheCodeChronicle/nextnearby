import unittest
from datetime import date
from lee_permit_archive import discover, report_id


class ArchiveTests(unittest.TestCase):
    def test_months_and_canonical_links(self):
        html = '<a href="/Archive.aspx?ADID=751">2026 November (PDF)</a>'
        html += '<a href="/ArchiveCenter/ViewFile/Item/751">2026 November (PDF)</a>'
        html += '<a href="/Archive.aspx?ADID=700">2025 October Permits (PDF)</a>'
        html += '<a href="/Archive.aspx?ADID=1">2024 January (PDF)</a>'
        html += '<a href="/Archive.aspx?ADID=900">2027 January (PDF)</a>'
        rows = discover(html, date(2026,12,27))
        self.assertEqual([r["month"] for r in rows], ["2026-11","2025-10"])
        self.assertTrue(rows[0]["url"].endswith("/751"))

    def test_reject_unsafe_links(self):
        for href in ("https://example.com/Archive.aspx?ADID=1",
                     "https://www.sanfordnc.net.evil.test/Archive.aspx?ADID=1",
                     "https://user@www.sanfordnc.net/Archive.aspx?ADID=1",
                     "/Archive.aspx?ADID=1&ADID=2", "/other/1",
                     "http://www.sanfordnc.net/Archive.aspx?ADID=1"):
            self.assertIsNone(report_id(href))

    def test_ambiguous_or_empty_fails(self):
        with self.assertRaises(ValueError):
            discover('<a href="/Archive.aspx?ADID=1">2026 November (PDF)</a>'
                     '<a href="/Archive.aspx?ADID=2">2026 November (PDF)</a>',
                     date(2026,12,27))
        with self.assertRaises(ValueError):
            discover("<html>No reports</html>", date(2026,12,27))


if __name__ == "__main__":
    unittest.main()
