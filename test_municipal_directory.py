import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from municipal_directory import ROOT, roster, publish, county_path, counties_with_results
from publish_regions import page
from render import render_index


class MunicipalDirectory(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT/"regions.json").read_text())
        self.places = roster()["municipalities"]

    def test_snapshot(self):
        counties = set(roster()["counties"])
        self.assertEqual(len(counties), 100)
        self.assertEqual(len(self.places), 550)
        self.assertEqual(len({v[1] for v in self.places.values()}), 550)
        self.assertEqual(len({v[0] for v in self.places.values()}), 550)
        self.assertEqual(sum(len(v[3]) for v in self.places.values()), 614)
        for name, fips, population, parts in self.places.values():
            self.assertRegex(fips, r"^[0-9]{5}$")
            self.assertTrue(parts and set(parts) <= counties)
            self.assertEqual(len(parts), len(set(parts)))
        self.assertEqual(counties - {c for v in self.places.values() for c in v[3]}, {"Hyde","Currituck"})

    def test_all_county_members_in_regions_and_compact_home(self):
        home = render_index([], date(2026,12,18))
        marker = '<details class="nn-home-directory"><summary>Browse towns and categories</summary>'
        self.assertEqual(home.count(marker), 1)
        visible_home, directory = home.split(marker, 1)
        self.assertIn('class="region-county"', directory)
        for region in self.catalog["regions"]:
            for county in region["coverage_counties"]:
                members = {pid for pid, v in self.places.items() if county in v[3]}
                self.assertTrue(members)
                self.assertNotIn(f'data-county="{county}"', visible_home)
                for pid in members:
                    self.assertIn(pid, region["place_ids"])
                    place = self.catalog["places"][pid]
                    self.assertEqual(place["counties"], self.places[pid][3])
                    self.assertEqual(place["name"], self.places[pid][0])
                    self.assertEqual(place["primary_county"],place["counties"][0])
        self.assertIn('href="counties/"', home)
        self.assertIn('href="regions/"', home)

    def test_published_counties(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"nc-municipalities.json").write_bytes((ROOT/"nc-municipalities.json").read_bytes())
            publish(root,self.catalog,{"mebane":"mebane"},page)
            index = (root/"docs/counties/index.html").read_text()
            self.assertEqual(index.count('class="nn-county-card"'),100)
            self.assertIn('id="county-coverage"',index)
            self.assertIn('Town pages available',index)
            self.assertIn('Directory only',index)
            self.assertIn('Explore Alamance County',index)
            self.assertNotIn('data-coverage="active"',index)
            for county in roster()["counties"]:
                html = (root/"docs"/county_path(county)/"index.html").read_text()
                members = [pid for pid, v in self.places.items() if county in v[3]]
                self.assertEqual(html.count('<article id="nc-'), len(members))
                for pid in members:
                    self.assertEqual(html.count(f'id="{pid}"'), 1)
                if members:
                    self.assertIn("Submit a local lead", html)
                if county in ("Orange","Alamance"):
                    self.assertIn('href="../../mebane/"',html)
                if not members:
                    self.assertIn('no incorporated municipalities',html)

    def test_county_visibility_uses_active_records_not_roster(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"nc-municipalities.json").write_bytes((ROOT/"nc-municipalities.json").read_bytes())
            (root/"towns").mkdir()
            def project(status, name):
                return {"name":name,"status":status,"group":"other","dates":{}}
            def town(slug, name, county, status):
                (root/"towns"/(slug+".json")).write_text(json.dumps({"slug":slug,"name":name,"county":county}))
                folder=root/"data"/slug
                folder.mkdir(parents=True,exist_ok=True)
                (folder/"projects.json").write_text(json.dumps({"a":project(status,name+" project")}))
            self.assertEqual(counties_with_results(root), set())
            town("raleigh","Raleigh","Wake","proposed")
            town("red-springs","Red Springs","Robeson","Open")
            town("madison-test","Madison test","Madison","completed")
            self.assertEqual(counties_with_results(root), {"Wake"})
            folder=root/"data"/"county-leads"
            folder.mkdir(parents=True)
            (folder/"harnett.json").write_text(json.dumps({"coverage":"source_error","projects":{"a":project("approved","Cached permit")}}))
            self.assertEqual(counties_with_results(root), {"Wake","Harnett"})
            town("red-springs","Red Springs","Robeson","approved")
            self.assertEqual(counties_with_results(root), {"Wake","Harnett","Robeson"})
