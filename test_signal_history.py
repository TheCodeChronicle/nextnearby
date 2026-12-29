from datetime import date
import unittest
from publish_business_registry import track_transitions


class TransitionTests(unittest.TestCase):
    def test_location_history_survives_rebuilds(self):
        old = [dict(id='shop-apex', status='proposed'), dict(id='shop-cary', status='open')]
        rows = [dict(id='shop-cary', status='open'), dict(id='shop-apex', status='open')]
        track_transitions(rows, old, date(2026, 12, 17))
        track_transitions(rows, rows, date(2026, 12, 18))
        self.assertEqual(rows[0]['status_history'], [])
        self.assertEqual(rows[1]['status_history'], [dict(date='2026-12-17', previous_stage='proposed',
                                                         stage='open', event='Recorded status changed')])
