"""Local synthetic membership acceptance. No live payments or network."""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from accounts import assign, effective, member
from commercial_backup import backup, restore
from commercial_store import Store


class MembershipLifecycle(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = Store(self.root / "source.db")
        self.today = date(2026, 12, 27)

    def offer(self, kind, **terms):
        self.store.save("offer", dict(mode="test", enabled_live=False, code="DEMO",
            plan="plus", kind=kind, state="scheduled", start=self.today.isoformat(),
            duration_days=2, **terms), 0)

    def apply(self, code="DEMO", version=0, active=True):
        assign(self.store, "demo", "owner", version, "plus", code, active, "", self.today)

    def at(self, days):
        return effective(self.store, "demo", self.today + timedelta(days=days))

    def test_trial_expires_without_renewal(self):
        self.offer("trial", benefit_days=2)
        self.apply()
        self.assertTrue(self.at(1)[1]["temporary"])
        self.assertEqual(self.at(1)[1]["cents"], 0)
        _, record, features = self.at(2)
        self.assertEqual(record["plan"], "explorer")
        self.assertFalse(record["temporary"])
        self.assertNotIn("alerts", features)
        self.assertEqual(member(self.store,"demo")[1]["offer"], "DEMO")

    def test_inactive_complimentary_access(self):
        self.offer("complimentary", benefit_days=7)
        self.apply(active=False)
        self.assertFalse(self.at(1)[2])
        self.assertEqual(self.at(7)[1]["plan"], "explorer")

    def test_unrecognized_code_has_no_side_effect(self):
        with self.assertRaisesRegex(ValueError, "Offer unavailable"):
            self.apply("MISSING")
        self.assertEqual(self.at(0)[0], 0)

    def test_discount_expires_but_not_plan(self):
        self.offer("percent", value=50)
        self.apply()
        self.assertEqual(self.at(1)[1]["cents"], 200)
        self.assertEqual(self.at(2)[1]["cents"], 399)
        self.assertEqual(self.at(2)[1]["plan"], "plus")

    def test_existing_rate_preserved_after_restore(self):
        self.offer("grandfathered", value=125, existing_member_only=True)
        with self.assertRaises(ValueError):
            self.apply()
        self.apply(code="")
        self.apply(version=1)
        plans=self.store.pricing()[1]["plans"]
        plans[1]["monthly_cents"]=599
        self.store.save_pricing(plans,0)
        self.assertEqual(self.at(30)[1]["cents"],125)
        original=self.at(30)
        backup(self.store.path,self.root/"archive.db")
        restore(self.root/"archive.db",self.root/"restored.db")
        restored=Store(self.root/"restored.db")
        self.assertEqual(original,effective(restored,"demo",self.today+timedelta(days=30)))
        self.assertFalse(restored.pricing()[1]["billing_enabled"])
