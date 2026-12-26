import unittest
from datetime import date
from urllib.error import HTTPError
from durham_notification_archive import ARCHIVE, collect, discover

URL = "https://www.durhamnc.gov/CivicSend/ViewMessage/message/123"
INDEX = '<a href="/CivicSend/ViewMessage/message/123">December 18, 2026</a>'
NOTICE = "<p>Durham City Council will hold public hearings on December 21, 2026</p><li>Example (Z2500036)</li>"

class ArchiveTests(unittest.TestCase):
    def test_dated_official_links_only(self):
        self.assertEqual(discover(INDEX+'<a href="https://example.org/CivicSend/ViewMessage/message/456">December 19, 2026</a>'), [(URL,"2026-12-18")])
    def test_reconcile_and_hold(self):
        r = collect({"existing":{"number":"Z2500036"}},lambda u: INDEX if u==ARCHIVE else NOTICE, pause=lambda _:None,today=date(2026,12,26))
        self.assertEqual(r["records"][0]["existing_project_keys"],["existing"])
        self.assertFalse(r["publication_allowed"])
        self.assertFalse(r["records"][0]["publish"])
    def test_stop_on_denied_archive(self):
        def denied(u):
            raise HTTPError(u,403,"Forbidden",None,None)
        r=collect({},denied,pause=lambda _:None)
        self.assertEqual(r["archive_status"],"restricted")
        self.assertEqual(r["documents"],[])
    def test_stop_on_denied_message(self):
        requests=[]
        def get(u):
            requests.append(u)
            if u==ARCHIVE:
                return INDEX+'<a href="/CivicSend/ViewMessage/message/124">December 17, 2026</a>'
            raise HTTPError(u,429,"Rate limited",None,None)
        r=collect({},get,pause=lambda _:None,today=date(2026,12,26))
        self.assertTrue(r["stopped_on_restriction"])
        self.assertEqual(requests,[ARCHIVE,URL])
