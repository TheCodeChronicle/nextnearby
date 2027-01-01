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

class MunicipalRecovery(unittest.TestCase):
    url = "https://example.org/meetings/"

    def setUp(self):
        from unittest.mock import patch
        for key in ("policies", "last"):
            self.enterContext(patch("municipal_check."+key, {}))
        self.raw = self.enterContext(patch("municipal_check.raw"))
        self.sleep = self.enterContext(patch("municipal_check.time.sleep"))
        self.policy = (b"User-agent: *\nAllow: /", "text/plain")

    def test_retry_preserves_policy_and_backoff(self):
        import municipal_check as m
        self.raw.side_effect = [TimeoutError(), self.policy, ConnectionError(), (b"ok","text/html")]
        self.assertEqual(m.checked(self.url)[0], b"ok")
        self.assertEqual(self.raw.call_count,4)
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list if c.args[0]>=2],[2,4])

    def test_no_retries_when_server_requests_delay(self):
        import municipal_check as m
        self.raw.side_effect = [self.policy, HTTPError(self.url,503,"busy",{"Retry-After":"120"},None)]
        self.assertEqual(m.status(self.url),"503")
        self.assertEqual(m.status(self.url),"access-restricted")
        self.assertEqual(self.raw.call_count,2)

    def test_unknown_policy_stays_unknown(self):
        import municipal_check as m
        self.raw.return_value = (b"unavailable","text/html")
        for _ in range(2):
            self.assertEqual(m.status(self.url),"policy-unavailable")
        self.raw.assert_called_once()

    def test_dynamic_index(self):
        import municipal_check as m
        self.raw.side_effect = [self.policy,(b'<div id="juniperMeetings">Loading agendas and minutes...</div>',"text/html")]
        self.assertEqual(m.status(self.url),"dynamic-index-review")

    def test_denied_host_is_not_retried(self):
        import municipal_check as m
        self.raw.side_effect = [self.policy,HTTPError(self.url,403,"restricted",{},None)]
        self.assertEqual(m.status(self.url),"403")
        self.assertEqual(m.status(self.url),"access-restricted")
        self.assertEqual(self.raw.call_count,2)
