import unittest
from county_permit_summary import aggregate,query,date
from review_milestones import day

def result(*items):
    return dict(features=[dict(attributes=dict(JURISDICTION=town,applications=n,CITY='Falcon')) for town,n in items])

class Summary(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(aggregate(result(('County',50),('TOWN OF WADE',3),('Wade',4),('Linden ETJ',9),(None,1),('Eastover',0))),{'Wade':7})
        self.assertNotIn('CITY',query(date(2026,12,27)))
    def test_reject(self):
        for item in [dict(error={}),result(('Wade',-1)),result(('Wade',1),('Wade',2)),dict(result(('Falcon',2)),exceededTransferLimit=True)]:
            with self.assertRaises(ValueError):aggregate(item)
    def test_days(self):
        self.assertEqual(day(0),'1970-01-01')
        self.assertIsNone(day(None))
        self.assertEqual(day('2026-12-27'),'2026-12-27')
