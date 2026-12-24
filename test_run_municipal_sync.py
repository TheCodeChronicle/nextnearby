import unittest
from unittest.mock import Mock, patch
from run_municipal_sync import run
from test_sync_development_candidates import fixture

class MunicipalRunnerTests(unittest.TestCase):
    def setUp(self):
        self.profiles={p["id"]:p for p in fixture()}
        self.fetch=Mock(side_effect=lambda source:self.profiles[source["id"]])
        self.writer=Mock(side_effect=lambda rows:len(rows))

    def test_default_dry_run_never_writes(self):
        result=run(fetch_profile=self.fetch,writer=self.writer)
        self.assertEqual(result["mode"],"dry-run")
        self.assertEqual(result["candidates"],2)
        self.assertFalse(result["publication_allowed"])
        self.assertEqual(self.fetch.call_count,2)
        self.writer.assert_not_called()

    def test_explicit_write(self):
        result=run(write=True,fetch_profile=self.fetch,writer=self.writer)
        self.assertEqual(result["confirmed"],2)
        self.writer.assert_called_once()
        for row in self.writer.call_args.args[0]:
            self.assertNotIn("review_status",row)

    def test_source_failure_never_writes(self):
        self.fetch.side_effect=OSError("source unavailable")
        with self.assertRaises(OSError):
            run(write=True,fetch_profile=self.fetch,writer=self.writer)
        self.writer.assert_not_called()

    def test_empty_candidates_never_write(self):
        for p in self.profiles.values():
            p["staging"]["candidates"]=[]
            p["staging_summary"]["candidates"]=0
        with self.assertRaises(ValueError):
            run(write=True,fetch_profile=self.fetch,writer=self.writer)
        self.writer.assert_not_called()

    def test_missing_credential(self):
        with patch.dict("os.environ",{},clear=True):
            with self.assertRaises(ValueError):
                run(write=True,fetch_profile=self.fetch)

    def test_write_failure(self):
        self.writer.return_value=0
        self.writer.side_effect=None
        with self.assertRaises(RuntimeError):
            run(write=True,fetch_profile=self.fetch,writer=self.writer)

if __name__=="__main__":
    unittest.main()
