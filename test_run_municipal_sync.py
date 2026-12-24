import unittest
from unittest.mock import Mock, patch
from run_municipal_sync import run, monitored_run
from test_sync_development_candidates import fixture
from sync_development_candidates import prepare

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

    def test_snapshot_comparison(self):
        previous=prepare(list(self.profiles.values()))
        previous[0]["stage"]="planning_review"
        result=run(fetch_profile=self.fetch,writer=self.writer,snapshot_reader=lambda:previous)
        self.assertEqual(result["changes"],{"new":0,"changed":1,"unchanged":1,"not_observed":0})
        self.writer.assert_not_called()

    def test_alert_writer_only_receives_changed_records(self):
        previous=prepare(list(self.profiles.values()))
        previous[0]["stage"]="planning_review"
        alerts=Mock()
        result=run(fetch_profile=self.fetch,writer=self.writer,snapshot_reader=lambda:previous,alert_writer=alerts)
        self.assertEqual(result["changes"]["changed"],1)
        self.assertEqual(len(alerts.call_args.args[0]),1)
        self.writer.assert_not_called()

    def test_alert_failure_blocks_candidate_write(self):
        previous=prepare(list(self.profiles.values()))
        previous[0]["stage"]="planning_review"
        with self.assertRaises(OSError):
            run(write=True,fetch_profile=self.fetch,writer=self.writer,snapshot_reader=lambda:previous,alert_writer=Mock(side_effect=OSError("unavailable")))
        self.writer.assert_not_called()

    def test_snapshot_failure_blocks_write(self):
        reader=Mock(side_effect=OSError("unavailable"))
        with self.assertRaises(OSError):
            run(write=True,fetch_profile=self.fetch,writer=self.writer,snapshot_reader=reader)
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

class MonitoringTests(unittest.TestCase):
    def setUp(self):
        self.result={"mode":"write","candidates":2,"confirmed":2,
                     "conflicts":1,"duplicate_groups":3,"publication_allowed":False}
        self.runner=Mock(return_value=self.result)
        self.history=Mock()

    def test_success_history(self):
        self.assertEqual(monitored_run(True,self.runner,self.history),self.result)
        self.runner.assert_called_once_with(True)
        self.history.assert_called_once()
        row=self.history.call_args.args[0]
        self.assertEqual(row["status"],"success")
        self.assertEqual(row["confirmed"],2)
        self.assertEqual(row["conflicts"],1)
        self.assertEqual(row["duplicate_groups"],3)
        self.assertLessEqual(row["started_at"],row["finished_at"])

    def test_dry_run_history(self):
        self.result.pop("confirmed")
        monitored_run(False,self.runner,self.history)
        row=self.history.call_args.args[0]
        self.assertIsNone(row["confirmed"])
        self.assertEqual(row["mode"],"dry-run")

    def test_failure_history_no_sensitive_message(self):
        self.runner.side_effect=ValueError("private error text")
        with self.assertRaises(ValueError):
            monitored_run(True,self.runner,self.history)
        row=self.history.call_args.args[0]
        self.assertEqual(row["status"],"failed")
        self.assertEqual(row["error_type"],"ValueError")
        self.assertNotIn("private error text",str(row))

    def test_history_failure_after_success(self):
        self.history.side_effect=OSError("unavailable")
        with self.assertRaisesRegex(RuntimeError,"history write unconfirmed"):
            monitored_run(True,self.runner,self.history)
        self.runner.assert_called_once()

    def test_history_failure_preserves_original_error(self):
        self.runner.side_effect=ValueError("source error")
        self.history.side_effect=OSError("history error")
        with self.assertRaisesRegex(ValueError,"source error"):
            monitored_run(True,self.runner,self.history)

    def test_comparison_history(self):
        self.result["changes"]={"new":1,"changed":1,"unchanged":0,"not_observed":2}
        monitored_run(True,self.runner,self.history)
        row=self.history.call_args.args[0]
        self.assertEqual([row[k+"_candidates"] for k in ("new","changed","unchanged","not_observed")],[1,1,0,2])

    def test_incomplete_comparison_records_failure(self):
        self.result["changes"]={"new":1,"changed":0,"unchanged":0,"not_observed":0}
        with self.assertRaises(ValueError):
            monitored_run(True,self.runner,self.history)
        self.assertEqual(self.history.call_args.args[0]["status"],"failed")

    def test_no_history_writer(self):
        self.assertEqual(monitored_run(False,self.runner),self.result)

if __name__=="__main__":
    unittest.main()
