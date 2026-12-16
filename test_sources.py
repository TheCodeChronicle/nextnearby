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
