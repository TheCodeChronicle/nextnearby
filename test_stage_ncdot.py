import unittest
from stage_ncdot import extract,FIELDS,county_names,county_summary,combine
from probe_ncdot import HOST,PREFIX
class StageTests(unittest.TestCase):
    source={"id":"lines","layer":"https://"+HOST+PREFIX+"1","geometry":"line","publication_allowed":False}
    def fetch(self,url):
        if "returnCountOnly" in url:return {"count":2}
        if "returnIdsOnly" in url:return {"objectIds":[2,1]}
        if "resultRecordCount" in url:return {"features":[{"attributes":{"OBJECTID":1}}]}
        if "/query?" in url:return {"features":[{"attributes":{"OBJECTID":i,"TIP":"R-123","ConstructionYear":"2027"}} for i in [1,2]]}
        return {"geometryType":"esriGeometryPolyline","fields":[{"name":k,"type":"esriFieldTypeOID" if k=="OBJECTID" else "esriFieldTypeString"} for k in FIELDS]}
    def test_same_tip_not_counted_twice(self):
        r=extract(self.source,self.fetch)
        self.assertEqual(r["feature_count"],2)
        self.assertEqual(r["distinct_tip_count"],1)
        self.assertFalse(r["publication_allowed"])
        self.assertIn("unverified",r["rows"][0]["status"])
    def test_reject_partial_batch(self):
        def fetch(url):
            if "objectIds=" in url:return {"features":[{"attributes":{"OBJECTID":1}}]}
            return self.fetch(url)
        with self.assertRaises(ValueError):extract(self.source,fetch)

    def test_county_labels_preserve_source_values(self):
        self.assertEqual(county_names("Wake; Harnett, Wake"),["Harnett","Wake"])
        self.assertEqual(county_summary([{"Counties":"Wake; Harnett"},{"Counties":"Wake"},{"Counties":None}]),{"Harnett":1,"Wake":2})

    def test_cross_feed_dedup_and_conflicts(self):
        a={"TIP":"R-1","source_layer":"line","Counties":"Wake","ConstructionYear":"2027"}
        b={"TIP":"R-1","source_layer":"point","Counties":"Harnett","ConstructionYear":"2029"}
        c={"TIP":"","source_layer":"point"}
        report=combine([{"publication_allowed":False,"rows":[a]},{"publication_allowed":False,"rows":[b,c]}])
        self.assertEqual(report["distinct_tip_count"],1)
        self.assertEqual(report["cross_feed_tip_count"],1)
        self.assertEqual(report["missing_tip_count"],1)
        self.assertEqual(report["projects"][0]["counties"],["Harnett","Wake"])
        self.assertEqual(report["projects"][0]["conflict_fields"],["ConstructionYear"])
        self.assertFalse(report["publication_allowed"])
