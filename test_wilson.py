import json
import unittest
from pathlib import Path
from wilson_arcgis import fetch_layer

ROOT = Path(__file__).resolve().parent


class WilsonTests(unittest.TestCase):
    def test_paging(self):
        pages = iter([{"features": [{"attributes": {"id": 1}}], "exceededTransferLimit": True},
                      {"features": [{"attributes": {"id": 2}}]}])
        self.assertEqual(len(fetch_layer("x", lambda u: next(pages), pause=0)), 2)

    def test_error_is_not_empty_success(self):
        with self.assertRaises(ValueError):
            fetch_layer("x", lambda u: {"error": {}}, pause=0)

    def test_ignored_offset(self):
        same = {"features": [{"attributes": {"id": 1}}], "exceededTransferLimit": True}
        with self.assertRaises(ValueError):
            fetch_layer("x", lambda u: same, pause=0)

    def test_leads_are_sourced_and_held_for_review(self):
        rows = json.loads((ROOT / "data/county-leads/wilson.json").read_text())["projects"]
        self.assertTrue(rows)
        for key, row in rows.items():
            self.assertEqual(key, row["key"])
            self.assertTrue(row["link"].startswith("https://"))
            self.assertIs(row["manual_review"], True)

    def test_bilingual_publication_boundary(self):
        data = json.loads((ROOT / 'data/county-leads/wilson.json').read_text())
        self.assertEqual(len(data['projects']), 42)
        for key, row in data['projects'].items():
            self.assertNotIn(row['evidence_confidence'], ['low', None])
            self.assertNotEqual(row['status'], 'Closed')
            self.assertNotEqual(row['es']['description'], row['summary'])
            self.assertEqual(len(row['discrepancies']), len(row['es']['discrepancies']))
            self.assertEqual(row['translation_source'], [row[k] for k in
                ('summary','category','status','discrepancies','evidence_basis','evidence_confidence')])
            self.assertTrue(row['es']['status_es'])
            self.assertTrue(row['es']['category_es'])
        for pair in data['duplicates']:
            self.assertEqual(len(set(pair)), 2)
            self.assertTrue(set(pair).issubset(data['projects']))

    def test_noindex_pair(self):
        import re
        leads = json.loads((ROOT / 'data/county-leads/wilson.json').read_text())['projects']
        for prefix in ('docs', 'docs/es'):
            page = (ROOT / prefix / 'county-leads/wilson/index.html').read_text()
            self.assertIn('name="robots" content="noindex,follow"',page)
            self.assertIn('<a href="/">Home</a>', page)
            self.assertCountEqual(re.findall('data-lead="([^"]+)"',page), leads)
            self.assertIn('Se recomendó la aprobación',page)
            self.assertIn('Apertura reportada',page)
            self.assertNotIn('Verified open',page)
        self.assertNotIn('county-leads/wilson/', (ROOT/'docs/sitemap.xml').read_text())
