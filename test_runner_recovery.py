from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from ops.hostinger.job_lock import job_lock


class Recovery(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'test.lock'

    def test_legacy(self):
        self.path.touch()
        with self.assertRaisesRegex(SystemExit, 'Legacy'), job_lock(self.path):
            self.fail()
        self.assertEqual(self.path.read_bytes(), b'')

    def test_worker_keeps_lock(self):
        with job_lock(self.path) as fd:
            worker = subprocess.Popen([sys.executable, '-c', 'input()'],
                                      stdin=subprocess.PIPE, pass_fds=(fd,))
        try:
            with self.assertRaisesRegex(SystemExit, 'already running'), job_lock(self.path):
                self.fail()
        finally:
            worker.communicate(b'finish\n', timeout=10)
        with job_lock(self.path):
            self.assertEqual(worker.returncode, 0)

    def test_crash_releases_lock(self):
        code = """from ops.hostinger.job_lock import job_lock
from pathlib import Path
import os,sys
with job_lock(Path(sys.argv[1])):
    os._exit(17)
"""
        result = subprocess.run([sys.executable, '-c', code, self.path], timeout=10)
        self.assertEqual(result.returncode, 17)
        with job_lock(self.path), self.assertRaises(SystemExit), job_lock(self.path):
            self.fail()
