import unittest
from johnston_subdivision_manifest import prepare_johnston
class ManifestTests(unittest.TestCase):
    def read(self,year):
        return f"<h1>Approved Subdivisions {year}</h1><h2>January</h2><h4>Project {year}</h4><li>Site Data: 12 lots</li>"
    def test_manifest(self):
        rows=prepare_johnston(self.read)
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r["provisional_city"] is None and not r["publication_allowed"] for r in rows))
    def test_duplicate_across_years(self):
        with self.assertRaisesRegex(ValueError,"Cross-year"):
            prepare_johnston(lambda year:self.read(year).replace(f"Project {year}","Same Project"))
    def test_unverified_publication_rejected(self):
        from johnston_approved_subdivisions import extract
        def parser(html,year):
            rows=extract(html,year)
            rows[0]["publication_allowed"]=True
            return rows
        with self.assertRaisesRegex(ValueError,"Unsafe"):
            prepare_johnston(self.read,parser)
