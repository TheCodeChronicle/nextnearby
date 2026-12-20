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

    def test_municipal_denials_never_change_identity(self):
        from unittest.mock import patch
        import scrape
        for url in ("https://www.durhamnc.gov/AgendaCenter", "https://wadenc.com/meetings.pl"):
            with patch("urllib.request.urlopen",side_effect=HTTPError(url,403,"Denied",{},None)) as get:
                with self.assertRaises(HTTPError):
                    retry_source(scrape.fetch,url,lambda _:self.fail("unexpected retry"))
                self.assertEqual(get.call_count,1)

    def test_minutes_timeout_retries_same_url(self):
        from unittest.mock import Mock
        url="https://wadenc.com/meetings.pl"
        fetch=Mock(side_effect=[TimeoutError(), b"archive"])
        waits=[]
        self.assertEqual(retry_source(fetch,url,waits.append),(b"archive",2))
        self.assertEqual([call.args for call in fetch.call_args_list],[(url,),(url,)])
        self.assertEqual(waits,[2])

    def test_holly_springs_repeats_only_the_failed_layer(self):
        from unittest.mock import Mock
        import hollymap
        fetch=Mock(side_effect=[TimeoutError(), {"features":[{"attributes":{"Name":"Plan"}}]}])
        self.assertEqual(hollymap.query(0,fetch)[0]["attributes"]["Name"],"Plan")
        self.assertEqual(fetch.call_count,2)
        self.assertEqual(fetch.call_args_list[0],fetch.call_args_list[1])
        denied=Mock(side_effect=HTTPError("https://example.org",403,"Denied",{},None))
        with self.assertRaises(HTTPError):
            hollymap.query(0,denied)
        self.assertEqual(denied.call_count,1)
