import unittest
from unittest.mock import Mock
from run_municipal_sync import run
from test_sync_development_candidates import fixture

class ClaytonIntegrationTests(unittest.TestCase):
    def row(self,source):
        return {"source_id":source,"source_key":source+":test","jurisdiction":"Test","provisional_city":None,"category":"commercial_review","stage":"planning_approved","review_flags":[],"development_name":"Test development"}
    def test_all_regions_route_to_separate_writers(self):
        profiles={p["id"]:p for p in fixture()}
        c,w,h,k=[Mock(side_effect=len) for _ in range(4)]
        wake=self.row("wake-county-development")
        harnett=self.row("harnett-planning-projects")
        clayton=self.row("clayton-active-development")
        result=run(write=True,fetch_profile=lambda s:profiles[s["id"]],writer=c,include_wake=True,wake_loader=lambda s:[wake],wake_writer=w,include_harnett=True,harnett_loader=lambda s:[harnett],harnett_writer=h,include_clayton=True,clayton_loader=lambda s:[clayton],clayton_writer=k)
        self.assertEqual(result["confirmed"],5)
        self.assertEqual(result["by_source"]["clayton-active-development"],1)
        self.assertEqual(len(c.call_args.args[0]),2)
        w.assert_called_once_with([wake])
        h.assert_called_once_with([harnett])
        k.assert_called_once_with([clayton])
    def test_empty_clayton_blocks_all_writes(self):
        profiles={p["id"]:p for p in fixture()}
        c=Mock()
        with self.assertRaises(ValueError):
            run(write=True,fetch_profile=lambda s:profiles[s["id"]],writer=c,include_clayton=True,clayton_loader=lambda s:[])
        c.assert_not_called()
