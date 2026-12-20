import unittest
from datetime import date
from production_health import check,validate
class ProductionHealthTest(unittest.TestCase):
    def test_retry(self):
        calls=[]
        def fetch(url):
            calls.append(url)
            if len(calls)==1: raise OSError()
            return b"<html></html>"
        self.assertEqual(check("home","/","html",fetch,lambda _:None)["status"],"recovered")
        self.assertEqual(len(calls),2)
    def test_invalid(self):
        self.assertEqual(check("home","/","html",lambda _:b"bad",lambda _:None)["status"],"failed")
    def test_stale(self):
        with self.assertRaises(ValueError):
            validate("source",b'{"generated":"2026-01-01","sources":[{}]}',date(2026,12,20))
    def test_empty(self):
        with self.assertRaises(ValueError): validate("projects",b"[]",date.today())
