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
    def test_freshness(self):
        from county_permit_summary import refresh,covers,page
        now=date(2026,12,27)
        data=refresh(now,{},lambda _:result(('Town of Wade',4),('Fayetteville',3)))
        self.assertTrue(covers(data,'Wade',now))
        self.assertFalse(covers(data,'Fayetteville',now))
        self.assertFalse(covers(data,'Wade',date(2026,12,28)))
        self.assertIn('<a href="../../">Home</a>',page(data,''))
        self.assertEqual(data['end'],'2026-12-26')
        for response in (result(),dict(error=True)):
            failed=refresh(now,data,lambda _:response)
            self.assertEqual(failed['counts'],{'Wade':4})
            self.assertFalse(covers(failed,'Wade',now))
            self.assertIn('Current data unavailable',page(failed,''))
        self.assertNotIn('<script>',page(dict(data,start='<script>'),''))
    def test_stedman(self):
        from pdflist import minutes_archive
        files=['1.8.26-Minutes-Docs.pdf','May-7-2026-Regular-Meeting-All-Documents.pdf',
               'May-7-2027-Minutes.pdf','May-7-2025-Minutes-Cancelled.pdf','May-7-2025-Notice.pdf']
        html=''.join(f'<a href="/wp-content/uploads/{name}">' for name in files)
        html+='<a href="https://example.org/wp-content/uploads/1.7.26-Minutes.pdf">'
        docs=minutes_archive(html,'https://www.townofstedman.com','stedman',date(2026,12,27))
        self.assertEqual([d['date'] for d in docs],['2026-05-07','2026-01-08'])
