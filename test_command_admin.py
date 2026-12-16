import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from commercial_store import Store
from command_admin import page
class AdminTests(unittest.TestCase):
    def test_empty_and_forms(self):
        with TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"demo.db")
            result=page(s,"test-token")
            self.assertIn("Local test mode only",result)
            self.assertIn("Create test campaign",result)
            self.assertIn("Create test offer",result)
            self.assertIn('value="test-token"',result)
    def test_existing_record_and_audit(self):
        with TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"demo.db")
            s.save("offer",dict(mode="test",enabled_live=False,code="DEMO",kind="percent",plan="plus",value=50,start="2026-12-16",duration_days=30,state="draft"),0)
            result=page(s,"test-token")
            self.assertIn("DEMO · v1",result)
            self.assertIn("Audit history (1)",result)
if __name__=="__main__":unittest.main()
