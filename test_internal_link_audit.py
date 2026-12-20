import tempfile
import unittest
from pathlib import Path
from internal_link_audit import audit

class LinkAuditTests(unittest.TestCase):
    def test_relative_absolute_and_non_sitemap_links(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"town").mkdir()
            (root/"index.html").write_text('<a href="/town/?q=x#section">Town</a><a href="/missing/">Missing</a><a href="https://example.org/absent">External</a><a href="mailto:hello@example.org">Email</a>')
            (root/"town"/"index.html").write_text('<a href="../">Home</a><a href="../document.pdf">PDF</a><a href="#section">Same page</a><a href="/missing/">Missing</a>')
            (root/"document.pdf").write_bytes(b"fixture")
            r=audit(root)
            self.assertEqual(r["pages"],2)
            self.assertEqual(r["internal_links_checked"],5)
            self.assertEqual(r["broken_pairs"],2)
            self.assertTrue(all(x["target"]=="/missing/" for x in r["broken"]))
    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(audit(d)["pages"],0)
