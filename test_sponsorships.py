import unittest
from datetime import date
from sponsorships import campaign,status,validate_schedule
from monetization import load

class SponsorshipTests(unittest.TestCase):
    def setUp(self):
        self.config=load()
        self.raw=dict(id="demo",package="exclusive_region",scope="region",target="triangle",sponsor="Example sponsor",headline="Local partner",description="Sample creative",url="https://example.com",start="2026-12-01",duration_days=31,state="scheduled",mode="test",publish=False)
    def test_duration(self):
        c=campaign(self.raw,self.config)
        self.assertEqual(c["end"],"2026-12-31")
        self.assertEqual(status(c,date(2026,12,16)),"active preview")
        self.assertEqual(status(c,date(2027,1,1)),"ended")
    def test_explicit_end(self):
        r={**self.raw,"duration_days":None,"end":"2026-12-20"}
        self.assertEqual(campaign(r,self.config)["duration_days"],20)
    def test_no_publication(self):
        with self.assertRaises(ValueError):campaign({**self.raw,"publish":True},self.config)
    def test_scope(self):
        with self.assertRaises(ValueError):campaign({**self.raw,"scope":"town"},self.config)
    def test_bad_url(self):
        with self.assertRaises(ValueError):campaign({**self.raw,"url":"javascript:alert(1)"},self.config)
    def test_exclusivity(self):
        a=campaign(self.raw,self.config)
        b=campaign({**self.raw,"id":"demo-two","package":"region"},self.config)
        with self.assertRaises(ValueError):validate_schedule([a,b])
    def test_nonoverlap(self):
        a=campaign(self.raw,self.config)
        b=campaign({**self.raw,"id":"demo-two","start":"2027-01-01"},self.config)
        self.assertEqual(len(validate_schedule([a,b])),2)
if __name__=="__main__":unittest.main()
