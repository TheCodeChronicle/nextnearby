import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

import harnett as h
import pdflist

DAY = date(2026,12,17)
RING = [[-79,35.2],[-78.8,35.2],[-78.8,35.4],[-79,35.4],[-79,35.2]]


class HarnettTests(unittest.TestCase):
    def setUp(self):
        self.attrs = dict.fromkeys(h.FIELDS.split(","))
        self.attrs.update(OBJECTID=1, PROJECT_NO="SITE2601-0001",PROJECT_NAME="Example",STATUS="UNDER REVIEW",
                          PROJECTSUBTYPE="COMMUNITY",APPLIED=1772582400000)
        self.part = dict(attributes=self.attrs,geometry=dict(rings=[RING]))
        self.township = [dict(attributes=dict(TOWNSHIP_NAME="Duke"),geometry=dict(rings=[RING]))]
        self.city = [dict(attributes=dict(CITY="Erwin"),geometry=dict(rings=[RING]))]
        self.rules={"SITE2601-0001":dict(city="Erwin",township="Duke",source_name="Example",
                                         subtype="COMMUNITY",name="Example",kind="Site plan",group="business")}

    def test_multi_parcel_identity(self):
        rows,holds=h.normalize([self.part,self.part],self.township,self.city,self.rules,DAY)
        self.assertFalse(holds)
        self.assertEqual(len(rows["erwin"]),1)
        self.assertEqual(rows["erwin"][0]["status"],"under review")
        self.assertNotIn("harnett-county",rows)

    def test_no_guessing(self):
        for places,points in [([],self.part),(self.city,dict(self.part,geometry=None))]:
            rows,holds=h.normalize([points],self.township,places,self.rules,DAY)
            self.assertTrue(holds)
            self.assertFalse(rows)
        self.attrs["APPROVED"]=1772582400000
        self.assertFalse(h.normalize([self.part],self.township,self.city,self.rules,DAY)[0])

    def test_closed_is_not_completed(self):
        self.attrs["CLOSED"]=1772582400000
        rows,_=h.normalize([self.part],self.township,self.city,self.rules,DAY)
        self.assertIn("unconfirmed",rows["erwin"][0]["status"])

    def test_pending_candidates_are_not_published(self):
        self.city[0]["attributes"]["CITY"]="Angier"
        self.assertEqual(h.pending_municipal_counts([self.part,self.part],self.township,self.city,{}),{"angier":1})
        self.assertEqual(h.pending_municipal_cases([self.part,self.part],self.township,self.city,{}),{"angier":["SITE2601-0001"]})
        self.assertEqual(h.pending_municipal_counts([self.part],self.township,self.city,self.rules),{})
        self.assertEqual(h.pending_municipal_counts([dict(self.part,geometry=None)],self.township,self.city,{}),{})
        rows,_=h.normalize([self.part],self.township,self.city,{},DAY)
        self.assertFalse(rows)

    def test_candidate_evidence_excludes_conflicts_and_remains_unreviewed(self):
        self.city[0]["attributes"]["CITY"]="Angier"
        evidence=h.candidate_evidence([self.part],self.township,self.city,{})
        row=evidence["SITE2601-0001"]
        self.assertEqual(row["municipality"],"angier")
        self.assertEqual(row["review_state"],"unreviewed")
        self.assertEqual(row["name"],"Example")
        conflict=dict(self.part,attributes=dict(self.attrs,STATUS="APPROVED"))
        self.assertEqual(h.candidate_evidence([self.part,conflict],self.township,self.city,{}),{})

    def test_incomplete_download(self):
        with self.assertRaises(ValueError):
            h.download(lambda u:dict(objectIds=[1,2],features=[self.part],spatialReference=dict(wkid=4326)))

    def test_agenda_date(self):
        page='<p>Monday December 7, 2026 <a href="/planning/downloads/pb-agenda-december-2026.pdf">Agenda</a></p>'
        self.assertEqual(pdflist.harnett_planning(page,"https://www.harnett.org")[0]["meeting_date"],"2026-12-07")
        self.assertFalse(pdflist.harnett_planning(page.replace('/planning','https://other.example/planning'),"https://www.harnett.org"))

    def test_cache_on_failure(self):
        with TemporaryDirectory() as root, patch.object(h,"SLUGS",("erwin",)):
            root=Path(root)
            (root/"harnett-cases.json").write_text("{}")
            folder=root/"data/erwin"
            folder.mkdir(parents=True)
            (folder/"state.json").write_text("{}")
            (folder/"projects.json").write_text('{"test":{"manual_review":true}}')
            h.refresh(root,lambda _: {})
            self.assertEqual(json.loads((folder/"state.json").read_text())["supplement_coverage"],"source_error")
            self.assertTrue(json.loads((folder/"projects.json").read_text())["test"]["manual_review"])
