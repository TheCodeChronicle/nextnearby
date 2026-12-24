import unittest
from johnston_document_discovery import Index,inspect,fetch
class IndexTests(unittest.TestCase):
 def test_links(self):
  p=Index("https://www.johnstonnc.gov/planning/")
  p.feed('<a href="/2026.pdf">Approved Subdivisions</a><a href="https://example.com/a">Agenda</a>')
  self.assertEqual(len(p.links),1)
 def test_forms(self):
  p=Index("https://www.johnstonnc.gov/insp/")
  p.feed('<form action="search.cfm" method="post"><input name="date"><input type="hidden" name="token" value="secret"></form>')
  self.assertEqual(p.forms[0]["fields"],["date"])
 def test_source_restriction(self):
  with self.assertRaises(ValueError): fetch("https://example.com")
 def test_read_only(self):
  self.assertTrue(all(not r["publication_allowed"] for r in inspect(lambda u:"<html></html>")))
