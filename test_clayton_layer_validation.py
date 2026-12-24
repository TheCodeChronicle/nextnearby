import unittest
from clayton_layer_validation import inspect,SOURCE,LAYER
class ClaytonTests(unittest.TestCase):
    def test_unapproved_layer(self):
        with self.assertRaises(ValueError):
            inspect({"id":SOURCE,"layer":"https://example.invalid","publication_allowed":False})
    def test_publication_rejected(self):
        with self.assertRaises(ValueError):
            inspect({"id":SOURCE,"layer":LAYER,"publication_allowed":True})
    def test_valid_metadata(self):
        def fetch(url,p):
            if p.get("returnCountOnly"):
                return {"count":1}
            if url.endswith("/query"):
                return {"features":[{"attributes":{"OBJECTID":1}}]}
            return {"name":"Development Projects","objectIdField":"OBJECTID","fields":[{"name":"OBJECTID","type":"esriFieldTypeOID"}]}
        r=inspect({"id":SOURCE,"layer":LAYER,"fields":[],"publication_allowed":False},fetch)
        self.assertEqual(r["validation"]["record_count"],1)
        self.assertFalse(r["publication_allowed"])
