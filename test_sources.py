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

    def test_milestone_months(self):
        from publish_search import milestone_months
        dates=dict(proposed="2025-06-10",approved="2025-02-29",
                   construction_start="2026-01-01",completed="2026-01-02")
        day=date(2026,1,1)
        self.assertEqual(milestone_months({"dates":dates},day),{"construction_start":"2026-01"})
        self.assertEqual(milestone_months({"status":"completed","dates":None},day),{})
        dates.update(proposed="2024-02-29",approved="2024-02-29",completed=2025)
        self.assertEqual(milestone_months({"dates":dates},day),dict(
            proposed="2024-02",approved="2024-02",construction_start="2026-01"))

    def test_timeline_identity(self):
        from publish_search import collect
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for folder in ("towns","data/demo","docs/demo"):
                (root/folder).mkdir(parents=True)
            (root/"towns/demo.json").write_text('{"name":"Demo","slug":"demo"}')
            (root/"docs/demo/index.html").touch()
            record=dict(name="Example",group="business",status="approved",dates={"approved":"2024-02-29"})
            (root/"data/demo/projects.json").write_text(json.dumps({"A":record,"B":dict(record,name="")}))
            timeline={}
            rows=collect(root,timeline,date(2026,1,1))
            self.assertEqual(timeline,{rows[0]["id"]:{"approved":"2024-02"}})
            self.assertEqual(rows,collect(root))
