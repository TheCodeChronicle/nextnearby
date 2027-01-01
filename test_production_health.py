import unittest
from datetime import date
from production_health import check,validate
class ProductionHealthTest(unittest.TestCase):
    def test_disputed_dates(self):
        import json
        row = dict(id="case", date_conflict=True)
        with self.assertRaises(ValueError):
            validate("projects",json.dumps([row]).encode(),date.today())
        pair = dict(earlier_field="proposed", earlier_date="2025-10-01",
                    later_field="approved", later_date="2024-10-01")
        row["date_conflict_pairs"] = [pair]
        self.assertEqual(validate("projects",json.dumps([row]).encode(),date.today()), {"records":1})
        pair["earlier_date"] = "2023-10-01"
        with self.assertRaises(ValueError):
            validate("projects",json.dumps([row]).encode(),date.today())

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

    def test_malformed_source_reports(self):
        for raw in (b"[]",b'{"sources":[{}]}',b'{"generated":"2026-12-20","sources":[null]}'):
            with self.subTest(raw=raw):
                self.assertEqual(check("source","/","source",lambda _:raw,lambda _:None)["status"],"failed")
    def test_search_record_identity(self):
        self.assertEqual(validate("projects",b'[{"id":"sample"}]',date.today()),{"records":1})
        for raw in (b'[null]',b'[{}]',b'[{"id":"a"},{"id":"a"}]'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                validate("projects",raw,date.today())

    def test_canonical_sitemap(self):
        prefix='<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        suffix='</urlset>'
        from production_health import BASE
        home=f'<url><loc>{BASE}/</loc></url>'
        def xml(body): return (prefix+body+suffix).encode()
        self.assertEqual(validate("xml",xml(home),date.today()),{"sitemap_urls":1})
        for body in ("",home+home,home+'<url/>',home+'<url><loc>https://example.com/</loc></url>',home+f'<url><loc>{BASE}/search/?q=x</loc></url>',home+f'<url><loc>{BASE}/search</loc></url>'):
            with self.subTest(body=body),self.assertRaises(ValueError):
                validate("xml",xml(body),date.today())
        self.assertEqual(check("sitemap","/sitemap.xml","xml",lambda _:b"<urlset>",lambda _:None)["status"],"failed")

    def test_registry_and_map_payloads(self):
        for kind,key in (("registry","businesses"),("map","records")):
            self.assertEqual(validate(kind,('{"'+key+'":[{"id":"a"}]}').encode(),date.today()),{"records":1})
            for raw in (b"[]",b"{}",('{"'+key+'":[]}').encode(),('{"'+key+'":[{"id":"a"},{"id":"a"}]}').encode()):
                with self.subTest(kind=kind,raw=raw),self.assertRaises(ValueError):
                    validate(kind,raw,date.today())

class CollectorCheck(unittest.TestCase):
    def test_no_write_origin_check(self):
        from production_health import collector_check, BASE
        from unittest.mock import MagicMock
        def request(probe,timeout):
            self.assertTrue(probe.full_url.endswith('/check'))
            self.assertEqual(probe.data,b'check')
            context=MagicMock()
            res=context.__enter__.return_value
            res.geturl.return_value=probe.full_url
            res.status=204
            res.headers={'Access-Control-Allow-Origin':origin}
            return context
        for origin,expected in [(BASE,'healthy'),('*','failed'),('', 'failed')]:
            result=collector_check(request)
            self.assertEqual(result['status'],expected)
            self.assertEqual(result['attempts'],1)

class HealthSummaryTest(unittest.TestCase):
    def test_coverage_is_independent_of_public_availability(self):
        from production_health import summarize
        result = summarize([dict(check="homepage", status="healthy"),
                            dict(check="source coverage", status="healthy", source_errors=2, unconnected=60)])
        self.assertEqual(result["public_service_status"], "healthy")
        self.assertEqual(result["coverage_status"], "incomplete")
        self.assertEqual(result["source_errors"], 2)
        self.assertEqual(result["unconnected_sources"], 60)
        self.assertTrue(all(v == "not_checked" for v in result["private_checks"].values()))

    def test_missing_and_failed_coverage(self):
        from production_health import summarize
        for rows in ([], [dict(check="source coverage",status="failed")]):
            result = summarize(rows)
            self.assertEqual(result["coverage_status"], "unknown")
            self.assertIsNone(result["source_errors"])
        self.assertEqual(summarize([])["public_service_status"], "unknown")

    def test_recovered_and_failed_checks(self):
        from production_health import summarize
        rows = [dict(check="homepage",status="recovered"),
                dict(check="source coverage",status="healthy",source_errors=0,unconnected=0)]
        result = summarize(rows)
        self.assertEqual(result["public_service_status"],"recovered")
        self.assertEqual(result["coverage_status"],"no_reported_gaps")
        self.assertEqual(result["recovered_checks"],["homepage"])
        rows.append(dict(check="search",status="failed"))
        result = summarize(rows)
        self.assertEqual(result["public_service_status"],"failed")
        self.assertEqual(result["failed_checks"],["search"])

class HostingerDiagnostics(unittest.TestCase):
    def test_report_identity(self):
        import json
        from production_health import BASE, OWNER
        for kind,raw in [('traffic',(OWNER+'/event').encode()),('town',b'{"checks":[{"town":"apex"}]}'),
                         ('seo',json.dumps(dict(host=BASE,total=4032)).encode())]:
            validate(kind,raw,date.today())
            for bad in [b'<html>missing</html>', b'{}',b'{"host":"https://example.org","total":1}']:
                with self.assertRaises(ValueError):
                    validate(kind,bad,date.today())

    def test_failed_report_survives_cleanup(self):
        import json, subprocess, tempfile
        from pathlib import Path
        from ops.hostinger.monitor import run_health
        with tempfile.TemporaryDirectory() as d:
            output, dest = Path(d)/'temp', Path(d)/'archive'
            def failure(cmd):
                output.write_text(json.dumps(dict(summary=dict(public_service_status='failed'),automatic_writes=False)))
                raise subprocess.CalledProcessError(1,cmd)
            with self.assertRaises(subprocess.CalledProcessError):
                run_health(failure,output,dest)
            self.assertTrue(dest.is_file())
            self.assertFalse(output.exists())

class DomainRedirect(unittest.TestCase):
    def test_redirect_requires_exact_permanent_destination(self):
        from production_health import redirect_check, WWW
        from urllib.error import HTTPError
        from unittest.mock import patch
        target = WWW + "/apex/?from=route-check"
        for code, dest, expected in [(301,target,"healthy"), (302,target,"failed"),
                                     (301,WWW+"/","failed"),(301,target.split("?")[0],"failed")]:
            with self.subTest(code=code, dest=dest), patch("urllib.request.build_opener") as opener:
                opener.return_value.open.side_effect = HTTPError("https://explorenextnearby.com",code,"redirect",{"Location":dest},None)
                self.assertEqual(redirect_check()["status"], expected)
