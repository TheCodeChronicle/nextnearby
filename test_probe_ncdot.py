import unittest
from probe_ncdot import probe, HOST, PREFIX

class ProbeTests(unittest.TestCase):
    source={"id":"test","layer":"https://"+HOST+PREFIX+"0","geometry":"point","publication_allowed":False}
    def fetch(self,url):
        if "returnCountOnly" in url:
            return {"count":12}
        if "/query?" in url:
            return {"features":[{"attributes":{"OID":1}}]}
        return {"geometryType":"esriGeometryPoint","fields":[{"name":"OID","type":"esriFieldTypeOID"},{"name":"TIP","type":"esriFieldTypeString"}]}
    def test_valid_staged_probe(self):
        result=probe(self.source,self.fetch)
        self.assertEqual(result["count"],12)
        self.assertFalse(result["publication_allowed"])
    def test_bad_response(self):
        with self.assertRaises(ValueError):
            probe(self.source,lambda _:{"error":{"code":403}})
    def test_no_arbitrary_hosts_or_publication(self):
        for s in ({**self.source,"layer":"https://example.org/"},{**self.source,"publication_allowed":True}):
            with self.assertRaises(ValueError):
                probe(s,self.fetch)
    def test_geometry_mismatch(self):
        with self.assertRaises(ValueError):
            probe({**self.source,"geometry":"line"},self.fetch)

    def test_multipoint_schema(self):
        def fetch(url):
            data=self.fetch(url)
            if "geometryType" in data:
                data["geometryType"]="esriGeometryMultipoint"
            return data
        result=probe({**self.source,"geometry":"multipoint"},fetch)
        self.assertEqual(result["geometry"],"esriGeometryMultipoint")
        self.assertFalse(result["publication_allowed"])
