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

    def test_permit_years_and_pagination(self):
        from municipal_stage import stage_fayetteville,review
        calls=[]
        def request(params):
            if "where" in params:
                self.assertEqual(params["where"],"Year=2024")
                return {"objectIds":list(range(1,103))}
            ids=params["objectIds"].split(",")
            calls.append(len(ids))
            return {"features":[dict(attributes=dict(OBJECTID=int(k),Construction_Type="Test",
                    Sub_Type="Sample",Pemit_Number="R"+k,Year=2024)) for k in ids]}
        rows=stage_fayetteville(True,request,year=2024)
        self.assertEqual(calls,[100,2])
        self.assertEqual(review(rows)["records"],102)
        self.assertEqual(rows[0]["stage"],"Permit record (2024)")
        for value in [2018,2027,"2024",True]:
            with self.assertRaises(ValueError):stage_fayetteville(True,request,year=value)

    def test_reference_review(self):
        from municipal_stage import review
        rows=[dict(source="one",source_id=str(i),reference=ref) for i,ref in enumerate([" A ", "a", None])]
        rows.append(dict(source="two",source_id="1",reference="A"))
        result=review(rows)
        self.assertEqual(result["missing_reference"],1)
        self.assertEqual(result["repeated_reference_groups"],1)
        self.assertEqual(result["rows_with_repeated_reference"],2)
        with self.assertRaises(ValueError):review(rows+rows)

    def test_combined_years(self):
        from municipal_stage import permit_review
        def loader(permits,year):
            return [dict(source="test",source_id=str(year),reference="one")]
        summary=permit_review(loader)
        self.assertEqual(len(summary["years"]),8)
        self.assertEqual(summary["combined"]["rows_with_repeated_reference"],8)
        with self.assertRaises(ValueError):
            permit_review(lambda permits,year:[] if year==2020 else loader(permits,year))

    def test_municipality_report_guards(self):
        from opening_reviews import fingerprint,publication
        today=date(2026,12,16)
        row=dict(id="a"*32,slug="wendell",name="Shop",group="business")
        project=dict(id=123,name="Shop",description="Open for business",lat=35.7,lon=-78.4)
        reports={row["id"]:dict(checked=today.isoformat(),fingerprint=fingerprint(project))}
        def result(p=project,at=today,reviews=None):
            return publication(reviews or {},reports,row,p,at)
        self.assertIn("objectIds=123&",result()["opening_source"])
        self.assertFalse(result(dict(project,lat=36)))
        self.assertFalse(result(dict(project,description="Construction completed")))
        self.assertFalse(result(at=today+timedelta(days=91)))
        self.assertFalse(result(at=today-timedelta(days=1)))
        self.assertFalse(result(reviews={row["id"]:{"decision":"withdrawn"}}))
        self.assertFalse(publication({}, {}, row,project,today))

    def test_report_health(self):
        from opening_reviews import report_health
        today=date(2026,12,16)
        reports={key:{"checked":(today-timedelta(days=age)).isoformat()}
                 for key,age in enumerate([0,83,91,4,4,1,-1])}
        rows=[dict(id=i,opening_authority="municipality" if i<2 else None)
              for i in range(7) if i!=4]
        counts=report_health(reports,{3:{}},rows,today)
        self.assertEqual(counts,dict(current=1,due_in_seven_days=1,expired=1,
            overridden=1,missing=1,changed=1,future=1))
