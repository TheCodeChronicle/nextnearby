import unittest
from command_forms import form,parse
from sponsorships import campaign
from promotions import normalize_offer
from monetization import load
class FormTests(unittest.TestCase):
    def test_campaign_fields(self):
        f={k:[v] for k,v in dict(id="demo",package="town",target="fuquay-varina",sponsor="Demo",headline="Example",description="Test",url="https://example.com",start="2026-12-16",duration_days="30",end="",state="draft").items()}
        self.assertEqual(campaign(parse("campaign",f,0),load())["end"],"2027-01-14")
    def test_offer_fields(self):
        f={k:[v] for k,v in dict(code="DEMO",kind="trial",plan="plus",value="",benefit_days="7",existing_member_only="false",start="2026-12-16",end="2026-12-31",duration_days="",state="draft").items()}
        self.assertEqual(normalize_offer(parse("offer",f,0),load())["benefit_days"],7)
    def test_identity(self):
        with self.assertRaises(ValueError):parse("offer",{"code":["NEW"],"original":["OLD"]},1)
    def test_escape(self):
        self.assertNotIn("<script>bad</script>",form("campaign",{"sponsor":"<script>bad</script>"},"token",0))
if __name__=="__main__":unittest.main()
