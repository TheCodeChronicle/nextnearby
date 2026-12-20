import unittest
from datetime import date
from publish_discovery import observations

class DiscoveryTests(unittest.TestCase):
    today=date(2026,12,16)
    def test_exact_calendar_window(self):
        from datetime import timedelta
        for age, count in [(0,1),(89,1),(90,0)]:
            day=(self.today-timedelta(days=age)).isoformat()
            self.assertEqual(len(observations({"first_seen":day},self.today)),count)

    def test_baseline_excluded(self):
        self.assertEqual(observations({"baseline":True,"first_seen":"2026-12-15"},self.today),[])
    def test_future_old_invalid_dates(self):
        for d in ("2026-12-17","2025-01-01","invalid",None):
            self.assertEqual(observations({"first_seen":d},self.today),[])
    def test_status_observation_not_opening(self):
        result=observations({"status_changed":"2026-12-15","status":"completed","previous_status":"approved"},self.today)
        self.assertEqual(result[0]["event"],"Recorded status changed")
        self.assertEqual(result[0]["stage"],"completed")
        self.assertEqual(result[0]["previous_stage"],"approved")
if __name__=="__main__":
    unittest.main()
