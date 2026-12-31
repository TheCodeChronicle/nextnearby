from datetime import datetime
import tempfile
import unittest
from ops.hostinger.daily import tick


class Schedule(unittest.TestCase):
    def test_window_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def run(job,now):
                calls.append(job)
                self.assertEqual(tick(d,now,run),"busy")
            for time in ("2026-03-08T07:00Z","2026-11-01T08:00Z","2026-11-01T09:00Z","2026-11-01T10:00Z","2026-11-01T11:00Z","2026-11-01T12:00Z"):
                for _ in range(2):
                    tick(d,datetime.fromisoformat(time),run)
            self.assertEqual(calls,["municipal","municipal","maintenance","google","backup"])

    def test_uncertain_attempt_cannot_replay(self):
        with tempfile.TemporaryDirectory() as d:
            now=datetime.fromisoformat("2026-11-01T08:00Z")
            with self.assertRaises(RuntimeError):
                tick(d,now,lambda *_:1/0)
            with self.assertRaises(RuntimeError):
                tick(d,now,lambda *_:self.fail())

    def test_hourly_care_shares_daily_slot_and_handles_repeated_eastern_hour(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            for hour in range(5,12):
                for minute in (0,15,30,45):
                    now=datetime.fromisoformat(f"2026-11-01T{hour:02d}:{minute:02d}Z")
                    tick(d,now,lambda job,t: calls.append((job,t.hour)),hourly=True)
            self.assertEqual([h for job,h in calls if job=="maintenance"],list(range(5,12)))
            self.assertEqual([job for job,h in calls if job!="maintenance"],["municipal","google","backup"])
