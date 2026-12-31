from datetime import date, datetime, timezone
from unittest import TestCase
from unittest.mock import patch
import scrape
from announcement_leads import record_checks


class StopAfterIndex(Exception):
    pass


class SourceChecks(TestCase):
    @patch.object(scrape, "TITLE_ITEMS", False)
    @patch.object(scrape, "IGNORE_CASES", None)
    def test_failed_index_keeps_records_and_success(self):
        for slug in ("apex", "eastover", "falcon", "kenly", "micro", "pine-level", "wade", "wilsons-mills"):
            state = {"minutes_success": "2026-12-01", "minutes": [{"url": "saved"}]}
            with self.subTest(slug=slug), patch.object(scrape, "load_state", return_value=state), \
                    patch.object(scrape, "fetch", side_effect=ValueError("offline")), \
                    patch.object(scrape, "update", side_effect=StopAfterIndex), \
                    patch.object(scrape.render, "set_town"):
                with self.assertRaises(StopAfterIndex):
                    scrape.run_town(slug, date(2026, 12, 31))
                self.assertEqual(state["minutes_checked"], "2026-12-31")
                self.assertEqual(state["minutes_success"], "2026-12-01")
                self.assertEqual(state["minutes_coverage"], "source_error")
                self.assertEqual(state["minutes"], [{"url": "saved"}])

    def test_eastern_day_and_missing_data(self):
        for month, day in ((1, "2025-12-31"), (7, "2026-07-01")):
            data = {s: dict(status=s, count=int(s=="available")) for s in
                    ("available", "empty_source", "source_error", "not_connected")}
            record_checks(data, {"empty_source": {"last_success": "2025-12-20"}},
                          datetime(2026, month, 1, 4, 30, tzinfo=timezone.utc))
            self.assertEqual({x["checked"] for x in data.values()}, {day})
            self.assertEqual(data["available"]["last_success"], day)
            self.assertEqual(data["empty_source"]["last_success"], "2025-12-20")
            self.assertNotIn("last_success", data["source_error"])
            self.assertNotIn("last_success", data["not_connected"])
