import unittest
from unittest.mock import Mock
from run_municipal_sync import run
from test_sync_development_candidates import fixture

class WakeIntegrationTests(unittest.TestCase):
    def test_combined_import_routes_to_distinct_writers(self):
        profiles={p["id"]:p for p in fixture()}
        wake={"source_id":"wake-county-development","source_key":"wake-county-development:test","jurisdiction":"Wake County","provisional_city":None,"category":"subdivision","stage":"planning_review","review_flags":["planning_record_only","opening_unverified"]}
        c=Mock(side_effect=len)
        w=Mock(side_effect=len)
        result=run(write=True,fetch_profile=lambda s:profiles[s["id"]],writer=c,include_wake=True,wake_loader=lambda s:[wake],wake_writer=w)
        self.assertEqual(result["confirmed"],3)
        self.assertEqual(len(c.call_args.args[0]),2)
        w.assert_called_once_with([wake])
    def test_wake_failure_prevents_all_writes(self):
        profiles={p["id"]:p for p in fixture()}
        c=Mock()
        with self.assertRaises(ValueError):
            run(write=True,fetch_profile=lambda s:profiles[s["id"]],writer=c,include_wake=True,wake_loader=lambda s:[])
        c.assert_not_called()
