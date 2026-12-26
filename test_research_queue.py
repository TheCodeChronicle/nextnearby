import json
import tempfile
import unittest
from pathlib import Path
from research_queue import build, flags, aliases, evidence_date_flags
from datetime import date

class ResearchQueueTests(unittest.TestCase):
    def test_flags(self):
        self.assertIn("negative_status_review", flags({"reported_stage": "Rezoning denied"}))
        self.assertIn("event_not_opening", flags({"reported_stage": "Ribbon cutting scheduled"}))
        self.assertIn("missing_source", flags({"source": "not a URL"}))
    def test_queue_preserves_duplicate_evidence_and_holds_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "research").mkdir()
            (root / "data" / "apex").mkdir(parents=True)
            row = {"name": "Example Retail", "jurisdiction": "Apex", "source": "https://example.org"}
            for suffix in ("one", "two"):
                (root / "research" / ("development-candidates-" + suffix + ".json")).write_text(json.dumps({"records": [row]}))
            (root / "data" / "apex" / "projects.json").write_text(json.dumps({"fid:1": {"name": "Example Retail"}}))
            result = build(root)
            self.assertEqual(result["record_count"], 2)
            self.assertFalse(result["publication_allowed"])
            self.assertEqual(result["flags"]["possible_research_duplicate"], 2)
            self.assertEqual(result["flags"]["exact_municipal_name_match"], 2)
            self.assertEqual(len({e["id"] for e in result["records"]}), 2)
    def test_bad_input_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "research").mkdir()
            (root / "research" / "development-candidates-bad.json").write_text("{")
            result = build(root)
            self.assertEqual(len(result["errors"]), 1)
            self.assertEqual(result["record_count"], 0)

    def test_event_date_flags(self):
        as_of = date(2026, 12, 15)
        cases = [(None, "event_date_missing"), ("2026-11", "event_date_not_day_precision"),
                 ("2026-02-30", "event_date_invalid"), ("2027-01-01", "future_event_date"),
                 ("2026-01-01", "older_event_review")]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertIn(expected, evidence_date_flags({"event_date": value}, as_of))
        self.assertEqual(evidence_date_flags({"event_date": "2026-12-01"}, as_of), [])

    def test_explicit_aliases(self):
        self.assertEqual(aliases("Ballantine Dairy Farms (formerly Gallaway Crossing)"),
                         {"ballantine dairy farms", "gallaway crossing"})
        self.assertEqual(aliases("Depot 499 (FKA Example Retail)"),
                         {"depot 499", "example retail"})

    def test_alias_match_stays_within_municipality(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "research").mkdir()
            for city in ("apex", "garner"):
                folder = root / "data" / city
                folder.mkdir(parents=True)
                (folder / "projects.json").write_text(json.dumps({city: {"name": "New Place (formerly Old Plaza)"}}))
            row = {"name": "Old Plaza", "jurisdiction": "Apex", "source": "https://example.org", "event_date": "2026-12-01"}
            (root / "research" / "development-candidates-example.json").write_text(json.dumps({"as_of": "2026-12-15", "records": [row]}))
            result = build(root)
            self.assertEqual(result["records"][0]["municipal_alias_matches"], ["apex"])
            self.assertIn("possible_renamed_project", result["records"][0]["flags"])
            self.assertFalse(result["publication_allowed"])

class IdentifierMatchTests(unittest.TestCase):
    def test_identifiers_preserve_zeroes_and_ignore_placeholders(self):
        from research_queue import identifiers, PARCEL_FIELDS
        self.assertEqual(identifiers({"pins":["001-234", "N/A", None, True, 1234]}, PARCEL_FIELDS), {"001234", "1234"})

    def test_case_and_parcel_matches_are_jurisdiction_scoped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "research").mkdir()
            for city in ("apex", "garner"):
                folder = root / "data" / city
                folder.mkdir(parents=True)
                (folder / "projects.json").write_text(json.dumps({
                    city+":case": {"name":"Original name", "number":"RZ-2026-001"},
                    city+":parcel": {"name":"Different name", "pins":["001-234"]},
                    city+":other": {"name":"Other parcel", "pin":"1234"}
                }))
            row = {"name":"Renamed development", "jurisdiction":"Apex",
                   "source":"https://example.org", "case_number":"rz2026001", "parcel_id":"001234"}
            (root / "research" / "development-candidates-example.json").write_text(json.dumps({"records":[row]}))
            queue = build(root)
            item = queue["records"][0]
            self.assertEqual(item["municipal_case_matches"], ["apex:case"])
            self.assertEqual(item["municipal_parcel_matches"], ["apex:parcel"])
            self.assertIn("possible_case_identifier_match", item["flags"])
            self.assertIn("possible_parcel_identifier_match", item["flags"])
            self.assertEqual(item["municipal_exact_matches"], [])
            self.assertEqual(item["review_status"], "pending_manual_review")
            self.assertFalse(queue["publication_allowed"])

class PublicationTests(unittest.TestCase):
    def test_historical_publication_guard(self):
        from publish_research import eligible
        base = {"name": "Example Retail", "jurisdiction": "Fuquay-Varina",
                "source": "https://www.fuquay-varina.org/example",
                "reported_stage": "Proposed", "source_freshness": "Historical snapshot",
                "opening_verified": False}
        self.assertTrue(eligible(base))
        cases = [
            {"reported_stage": "Rezoning denied"},
            {"reported_stage": "Conflicting evidence"},
            {"reported_stage": "Ribbon cutting"},
            {"publication_status": "hold_pending_primary_verification"},
            {"source": "https://example.org"},
            {"source": "http://www.fuquay-varina.org/example"},
            {"source_freshness": ""},
            {"opening_verified": True},
            {"opening_verified": None},
        ]
        for change in cases:
            with self.subTest(change=change):
                self.assertFalse(eligible({**base, **change}))
        self.assertFalse(eligible(None))

class SourceInventoryTests(unittest.TestCase):
    def test_shared_sources_and_invalid_urls(self):
        from research_sources import inventory
        q = {"records": [
            {"id": "b", "source": "https://example.org/plan"},
            {"id": "a", "source": "https://example.org/plan"},
            {"id": "c", "source": "https://example.org/other"},
            {"id": "d", "source": None},
            {"id": "e", "source": "file:///tmp/example"},
        ]}
        report = inventory(q)
        self.assertEqual(report["unique_sources"], 2)
        shared = next(s for s in report["sources"] if s["url"].endswith("/plan"))
        self.assertEqual(shared["record_ids"], ["a", "b"])
        self.assertEqual(shared["host"], "example.org")
        self.assertEqual(shared["availability"], "not_checked")
        self.assertFalse(shared["claim_verified"])
        self.assertFalse(report["publication_allowed"])

    def test_empty_inventory(self):
        from research_sources import inventory
        self.assertEqual(inventory({"records": []})["unique_sources"], 0)

class DateCandidateTests(unittest.TestCase):
    def test_extraction_and_collection_reference(self):
        from research_queue import date_candidates
        row = {"reported_stage": "Approved September 3, 2026",
               "source_freshness": "Reviewed December 15, 2026"}
        found = date_candidates(row)
        self.assertEqual([(x["date"], x["kind"]) for x in found],
                         [("2026-09-03", "unclassified_date"), ("2026-12-15", "collection_reference")])
        self.assertNotIn("event_date", row)

    def test_invalid_and_partial_dates(self):
        from research_queue import date_candidates
        self.assertEqual(date_candidates({"reported_stage": "February 30, 2026; 2026-13-01; March 2026"}), [])

class MonitorTests(unittest.TestCase):
    def test_allowed_hosts(self):
        from research_source_monitor import allowed
        self.assertTrue(allowed("https://www.apexnc.org/example"))
        for url in ("http://www.apexnc.org/example", "https://www.apexnc.org.evil.example/",
                    "https://user@www.apexnc.org/", "https://www.apexnc.org:8443/",
                    "https://127.0.0.1/", "file:///tmp/a"):
            self.assertFalse(allowed(url))

    def test_expanded_official_hosts_and_published_inventory(self):
        from research_source_monitor import allowed, inventory_with_reviews
        self.assertTrue(allowed("https://www.cumberlandcountync.gov/example"))
        self.assertTrue(allowed("https://www.moorecountync.gov/example"))
        self.assertFalse(allowed("https://www.moorecountync.gov.example.org/example"))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"towns").mkdir()
            (root/"data"/"sample").mkdir(parents=True)
            (root/"regional-reviews.json").write_text("[]")
            (root/"towns"/"sample.json").write_text(json.dumps({"display":{"agenda_center":"https://www.moorecountync.gov/agenda","research_links":[["Planning","https://www.cumberlandcountync.gov/planning"]]}}))
            (root/"data"/"sample"/"projects.json").write_text(json.dumps({"p":{"link":"https://www.moorecountync.gov/project","manual_review":False}}))
            report=inventory_with_reviews(root,{"records":[]})
            self.assertEqual(report["unique_sources"],3)
            self.assertFalse(report["publication_allowed"])
            self.assertTrue(all(not row["claim_verified"] for row in report["sources"]))

    def test_recovery_recommendations(self):
        from research_source_monitor import recommendation
        for status,code,priority in [
            ("not_found",404,"high"),("redirect_review",302,"high"),
            ("restricted_or_rate_limited",429,"deferred"),
            ("restricted_or_rate_limited",403,"review"),
            ("server_error",503,"deferred"),("reachable",200,"none"),
            ("not_checked_budget",None,"deferred")]:
            with self.subTest(status=status,code=code):
                p, action=recommendation({"availability":status,"http_status":code})
                self.assertEqual(p,priority)
                self.assertTrue(action)
    def test_http_classification(self):
        from research_source_monitor import classify
        for code, expected in [(200, "reachable"), (302, "redirect_review"),
                               (429, "restricted_or_rate_limited"), (404, "not_found"),
                               (503, "server_error")]:
            self.assertEqual(classify(code), expected)

    def test_redirect_evidence_is_review_only(self):
        from research_source_monitor import redirect_evidence, check
        from unittest.mock import MagicMock
        from urllib.error import HTTPError
        from email.message import Message
        url = "https://www.apexnc.org/DocumentCenter/View/54535"
        candidate = redirect_evidence(url, "/DocumentCenter/View/12345/Plan?token=secret#page=2")
        self.assertEqual(candidate["redirect_candidate"], "https://www.apexnc.org/DocumentCenter/View/12345/Plan")
        self.assertTrue(candidate["redirect_query_omitted"])
        self.assertEqual(redirect_evidence(url, "https://example.org/DocumentCenter/View/123")["redirect_destination_status"], "outside_approved_hosts")
        self.assertEqual(redirect_evidence(url, "/Account/Login")["redirect_destination_status"], "manual_review_other_route")
        self.assertEqual(redirect_evidence(url, None)["redirect_destination_status"], "unavailable")
        headers = Message()
        headers["Location"] = "/DocumentCenter/View/12345"
        opener = MagicMock()
        opener.open.side_effect = HTTPError(url, 302, "Found", headers, None)
        result = check(url, opener)
        self.assertEqual(result["availability"], "redirect_review")
        self.assertEqual(result["redirect_candidate"], "https://www.apexnc.org/DocumentCenter/View/12345")
        self.assertEqual(opener.open.call_count, 1)

    def test_apex_document_range_request_is_bounded_and_host_specific(self):
        from research_source_monitor import check
        from unittest.mock import MagicMock
        for url, method, status in [
            ("https://www.apexnc.org/DocumentCenter/View/54535#page=1", "GET", 206),
            ("https://apexnc.org/DocumentCenter/View/54535", "GET", 200),
            ("https://www.apexnc.org/182/Planning-Board", "HEAD", 200),
            ("https://www.moorecountync.gov/DocumentCenter/View/123", "HEAD", 200)]:
            with self.subTest(url=url):
                opener = MagicMock()
                response = opener.open.return_value.__enter__.return_value
                response.status = status
                response.headers = {"ETag": "test"}
                result = check(url, opener)
                request = opener.open.call_args.args[0]
                self.assertEqual(request.get_method(), method)
                self.assertEqual(request.get_header("Range"), "bytes=0-0" if method == "GET" else None)
                self.assertNotIn("#", request.full_url)
                self.assertEqual(result["availability"], "reachable")
                self.assertEqual(result["check_method"], method)
                self.assertEqual(opener.open.call_count, 1)
                response.read.assert_not_called()
        opener = MagicMock()
        self.assertEqual(check("https://www.apexnc.org.example.org/DocumentCenter/View/123", opener)["availability"], "outside_approved_hosts")
        opener.open.assert_not_called()

    def test_rotation_and_fragment_deduplication(self):
        from research_source_monitor import audit
        from unittest.mock import patch
        urls = ["https://www.apexnc.org/a#page=1", "https://www.apexnc.org/a#page=2",
                "https://www.apexnc.org/b", "https://www.apexnc.org/c",
                "https://example.org/a"]
        report = {"sources": [{"url": url, "claim_verified": False} for url in urls]}
        with patch("research_source_monitor.check", return_value={"availability": "reachable"}) as check:
            first = audit(report, limit=2, opener=object(), pause=lambda _: None, slot=0)
            second = audit(report, limit=2, opener=object(), pause=lambda _: None, slot=1)
            self.assertEqual(first["requests_attempted"], 2)
            self.assertEqual(second["requests_attempted"], 1)
            self.assertEqual(first["batch_count"], 2)
            self.assertEqual(first["counts"]["reachable"], 3)
            self.assertEqual(second["counts"]["reachable"], 1)
            self.assertEqual(check.call_count, 3)
            self.assertFalse(first["publication_allowed"])
            self.assertTrue(all(not r["claim_verified"] for r in first["sources"]))

class HistoricalMonitorTests(unittest.TestCase):
    def test_observation_changes_and_repeated_failures(self):
        from research_source_monitor import compare_observations
        url = "https://www.apexnc.org/example"
        def report(status, validators=None):
            return {"checked_at":"2026-12-25T12:00:00+00:00","sources":[
                {"url":url,"availability":status,"validators":validators or {}},
                {"url":url+"#duplicate","availability":status,"validators":validators or {}}]}
        first = compare_observations(report("reachable", {"ETag":"one"}), {})
        self.assertEqual(first["events"], [])
        second = compare_observations(report("reachable", {"ETag":"two"}), first["observations"])
        self.assertEqual([e["kind"] for e in second["events"]], ["http_validator_changed"])
        failed = compare_observations(report("not_found"),second["observations"])
        self.assertEqual(failed["observations"][url]["consecutive_failures"],1)
        skipped = compare_observations(report("not_checked_budget"), failed["observations"])
        self.assertEqual(skipped["observations"],failed["observations"])
        repeated = compare_observations(report("not_found"),skipped["observations"])
        self.assertEqual([e["kind"] for e in repeated["events"]],["repeated_failure"])
        self.assertFalse(repeated["publication_allowed"])
        self.assertTrue(all(not e["claim_verified"] for e in repeated["events"]))
        restored = compare_observations(report("reachable"),repeated["observations"])
        self.assertEqual(restored["observations"][url]["consecutive_failures"],0)
        self.assertEqual([e["kind"] for e in restored["events"]],["availability_changed","source_recovered"])
        self.assertFalse(restored["publication_allowed"])
        self.assertTrue(all(not e["claim_verified"] for e in restored["events"]))
        unchanged = compare_observations(report("reachable"), restored["observations"])
        self.assertEqual(unchanged["events"], [])

class ApexRecoveryInventoryTests(unittest.TestCase):
    def test_recovery_inventory_retains_original_record_identity_and_review_hold(self):
        from urllib.parse import urlparse
        root = Path(__file__).resolve().parent
        inventory = json.loads((root / "research/apex-document-recovery-2026-12-26.json").read_text())
        self.assertFalse(inventory["publication_allowed"])
        self.assertEqual(inventory["municipality"], "Apex")
        records = inventory["records"]
        self.assertEqual(len(records), 20)
        self.assertEqual(len({r["record_key"] for r in records}), 20)
        for row in records:
            self.assertRegex(row["record_key"], r"^fid:\d+$")
            self.assertFalse(row["claim_verified"])
            self.assertIsNone(row["replacement_url"])
            source = urlparse(row["original_url"])
            self.assertEqual(source.scheme, "https")
            self.assertEqual(source.hostname, "www.apexnc.org")
            self.assertTrue(source.path.startswith("/DocumentCenter/View/"))
        hopson = next(r for r in records if r["record_key"] == "fid:710")
        self.assertEqual(hopson["review_status"], "conflicting_stage_review_required")
        self.assertEqual({e["stage"] for e in hopson["alternative_evidence"]}, {"residential_plan", "rezoning"})

if __name__ == "__main__":
    unittest.main()
