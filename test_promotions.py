import unittest
from datetime import date
from monetization import load
from promotions import quote,normalize_offer

class PromotionTests(unittest.TestCase):
    def setUp(self):
        self.c=load()
        self.raw=dict(mode="test",enabled_live=False,code="WELCOME",kind="percent",plan="plus",value=50,start="2026-12-16",duration_days=30,state="scheduled")
        self.today=date(2026,12,16)
    def test_percent_rounding(self):
        self.assertEqual(quote(self.raw,self.c,self.today)["preview_monthly_cents"],200)
    def test_fixed(self):
        self.assertEqual(quote({**self.raw,"kind":"fixed","value":100},self.c,self.today)["preview_monthly_cents"],299)
    def test_expired(self):
        self.assertFalse(quote(self.raw,self.c,date(2027,2,1))["eligible_preview"])
    def test_paused(self):
        self.assertFalse(quote({**self.raw,"state":"paused"},self.c,self.today)["eligible_preview"])
    def test_trial(self):
        r={**self.raw,"kind":"trial","value":None,"benefit_days":7}
        result=quote(r,self.c,self.today)
        self.assertEqual(result["preview_monthly_cents"],0)
        self.assertEqual(result["benefit_end_inclusive"],"2026-12-22")
        self.assertFalse(result["billing_enabled"])
    def test_complimentary(self):
        r={**self.raw,"kind":"complimentary","value":None,"benefit_days":30,"plan":"business"}
        self.assertEqual(quote(r,self.c,self.today)["preview_monthly_cents"],0)
    def test_grandfathered(self):
        r={**self.raw,"kind":"grandfathered","value":199,"existing_member_only":True}
        self.assertEqual(quote(r,self.c,self.today,True)["preview_monthly_cents"],199)
        self.assertFalse(quote(r,self.c,self.today)["eligible_preview"])
    def test_no_live(self):
        with self.assertRaises(ValueError):normalize_offer({**self.raw,"enabled_live":True},self.c)
    def test_ambiguous_schedule(self):
        with self.assertRaises(ValueError):normalize_offer({**self.raw,"end":"2027-01-01"},self.c)
    def test_invalid_percent(self):
        with self.assertRaises(ValueError):normalize_offer({**self.raw,"value":101},self.c)
if __name__=="__main__":unittest.main()
