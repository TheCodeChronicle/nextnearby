import unittest
from unittest.mock import Mock
from run_municipal_sync import run
from test_sync_development_candidates import fixture

class HarnettIntegrationTests(unittest.TestCase):
    def row(self,source):
        return {"source_id":source,"source_key":source+":test","jurisdiction":"Test","provisional_city":None,"category":"subdivision","stage":"planning_review","review_flags":[]}
    def test_all_regions_route_to_separate_writers(self):
        profiles={p["id"]:p for p in fixture()}
        c,w,h=[Mock(side_effect=len) for _ in range(3)]
        wake=self.row("wake-county-development")
        harnett=self.row("harnett-planning-projects")
        result=run(write=True,fetch_profile=lambda s:profiles[s["id"]],writer=c,include_wake=True,wake_loader=lambda s:[wake],wake_writer=w,include_harnett=True,harnett_loader=lambda s:[harnett],harnett_writer=h)
        self.assertEqual(result["confirmed"],4)
        self.assertEqual(result["by_source"]["harnett-planning-projects"],1)
        self.assertEqual(len(c.call_args.args[0]),2)
        w.assert_called_once_with([wake])
        h.assert_called_once_with([harnett])
    def test_empty_harnett_blocks_all_writes(self):
        profiles={p["id"]:p for p in fixture()}
        c=Mock()
        with self.assertRaises(ValueError):
            run(write=True,fetch_profile=lambda s:profiles[s["id"]],writer=c,include_harnett=True,harnett_loader=lambda s:[])
        c.assert_not_called()
