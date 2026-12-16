import unittest
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import date,timedelta
from municipal_stage import stage_mebane
from opening_reviews import load_reviews,evidence


class Sources(unittest.TestCase):
    def test_mebane(self):
        feature=dict(attributes=dict(OBJECTID=1,Name="Test",Category="Other",Statue="Approved",CaseNumber="A"))
        def run(ids,features):
            return stage_mebane(lambda p:dict(objectIds=ids,features=features))
        self.assertTrue(run([1],[feature])[0]["review_required"])
        for ids,features in [([],[]),([1,2],[feature]),([1],[feature,feature]),([2],[feature])]:
            with self.assertRaises(ValueError):run(ids,features)

    def test_openings(self):
        today=date.today()
        row=dict(id="a"*32,group="business",slug="test",name="Example")
        project=dict(site_address="1 Main")
        review=dict(**row,authority="business",decision="opened",checked=today.isoformat(),
                    site="1 Main",source="https://example.com/",reviewer="editor")
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"opening-reviews.json"
            path.write_text(json.dumps([review]))
            reviews=load_reviews(root)
            self.assertIn("opening_source",evidence(reviews,row,project,today))
            self.assertFalse(evidence(reviews,row,{},today))
            self.assertFalse(evidence(reviews,row,project,today+timedelta(days=91)))
            self.assertFalse(evidence({},row,project,today))
            path.write_text(json.dumps([review,review]))
            with self.assertRaises(ValueError):load_reviews(root)

    def test_fayetteville(self):
        from municipal_stage import stage_fayetteville
        def feed(params):
            if "where" in params:
                return {"objectIds":[1,2]}
            return {"features":[{"attributes":dict(OBJECTID=i,projname="Road",projtype="Roadway",
                projstatus="Proposed",projid="shared")} for i in (1,2)]}
        rows=stage_fayetteville(request=feed)
        self.assertEqual([r["source_id"] for r in rows],["1","2"])
        self.assertTrue(all(r["review_required"] for r in rows))

    def test_permit_scope(self):
        from municipal_stage import stage_fayetteville
        def feed(params):
            if "where" in params:
                self.assertEqual(params["where"],"Year=2026")
                return {"objectIds":[1]}
            self.assertNotIn("Owner",params["outFields"])
            self.assertNotIn("Contractor",params["outFields"])
            return {"features":[{"attributes":dict(OBJECTID=1,Year=year,Construction_Type="New",
                Sub_Type="Commercial",Pemit_Number="123",Owner="omit")} ]}
        year=2026
        rows=stage_fayetteville(True,feed)
        self.assertNotIn("omit",str(rows))
        year=2025
        with self.assertRaises(ValueError):stage_fayetteville(True,feed)
