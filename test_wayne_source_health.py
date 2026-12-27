import unittest
import json
from unittest.mock import MagicMock
from urllib.error import HTTPError
from wayne_source_health import safe, probe, report, SafeRedirect

class SourceHealthTests(unittest.TestCase):
    def setUp(self):
        self.source = {"id":"test","url":"https://www.waynegov.com/333/Planning-Department"}
    def response(self, body=b"", content_type="text/html"):
        opener = MagicMock()
        r = opener.open.return_value.__enter__.return_value
        r.geturl.return_value = self.source["url"]
        r.status = 200
        r.headers = {"Content-Type":content_type}
        r.read.return_value = body
        return opener
    def test_allowed_hosts(self):
        self.assertTrue(safe(self.source["url"]))
        for url in ["http://www.waynegov.com","https://www.waynegov.com.evil.example","https://user@www.waynegov.com","https://www.waynegov.com:8080"]:
            self.assertFalse(safe(url))
    def test_html(self):
        r = probe(self.source,self.response())
        self.assertEqual(r["availability"],"reachable")
        self.assertIs(r["claim_verified"],False)
    def test_api(self):
        self.source.update(url="https://services5.arcgis.com/test/FeatureServer",purpose="boundary_reference")
        for body,status in [(b'{"layers":[]}',"api_metadata_available"),(b'{"error":{}}',"invalid_api_response"),(b'x'*262145,"response_too_large")]:
            self.assertEqual(probe(self.source,self.response(body,"application/json"))["availability"],status)
    def test_http_failure(self):
        opener=MagicMock()
        opener.open.side_effect=HTTPError(self.source["url"],404,"Not found",{},None)
        r=probe(self.source,opener)
        self.assertEqual(r["http_status"],404)
        self.assertEqual(r["availability"],"unavailable")
    def test_redirect_rejection(self):
        with self.assertRaises(ValueError):
            SafeRedirect().redirect_request(None,None,302,"",{},"https://example.org")
    def test_guard(self):
        with self.assertRaises(ValueError):
            report({"publication_allowed":True,"sources":[]})
        with self.assertRaises(ValueError):
            report({"publication_allowed":False,"sources":[self.source,self.source]})
        result=report({"publication_allowed":False,"sources":[self.source]},lambda s:probe(s,self.response()))
        self.assertIs(result["publication_allowed"],False)
        self.assertIs(result["sources"][0]["claim_verified"],False)
