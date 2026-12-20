import unittest
from datetime import date
from urllib.error import HTTPError
from source_retry import retry_source

class SourceRetryTests(unittest.TestCase):
    def test_temporary_error_recovers(self):
        calls, waits = [], []
        def fetch(today):
            calls.append(today)
            if len(calls) < 3:
                raise HTTPError("https://example.org", 503, "Unavailable", {}, None)
            return [{"id":"record"}]
        self.assertEqual(retry_source(fetch, date.today(), waits.append), ([{"id":"record"}],3))
        self.assertEqual(waits,[2,4])
    def test_access_restrictions_and_bad_data_not_retried(self):
        for code in (401,403,429):
            waits=[]
            def fetch(today):
                raise HTTPError("https://example.org",code,"Restricted",{},None)
            with self.assertRaises(HTTPError):
                retry_source(fetch,date.today(),waits.append)
            self.assertEqual(waits,[])
        with self.assertRaises(ValueError):
            retry_source(lambda _: int("invalid"),date.today(),lambda _: self.fail("Unexpected retry"))
    def test_retry_exhaustion(self):
        waits=[]
        def fetch(today):
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            retry_source(fetch,date.today(),waits.append)
        self.assertEqual(waits,[2,4])
