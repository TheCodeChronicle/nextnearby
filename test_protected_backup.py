import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from commercial_store import Store
from identity_store import Directory
from protected_backup import archive, recover, generate_key


class ProtectedBackup(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.key=self.root/"key"
        self.source=self.root/"source.db"
        self.target=self.root/"recovered.db"
        self.sealed=self.root/"archive"
        generate_key(self.key)
        users=Directory(Store(self.source))
        users.add("owner","test-only-password","owner")
        users.add("member","customer-password","customer")
        self.info=archive(self.source,self.sealed,self.key)

    def test_roundtrip(self):
        self.assertEqual(recover(self.sealed,self.key),self.info)
        self.assertEqual(recover(self.sealed,self.key,self.target),self.info)
        restored=Directory(Store(self.target))
        self.assertTrue(restored.login("member","customer-password"))
        self.assertIsNone(restored.login("owner","test-only-password"))
        self.assertEqual(self.sealed.stat().st_mode & 0o077,0)

    def test_wrong_key_and_corruption(self):
        wrong=self.root/"other"
        generate_key(wrong)
        with self.assertRaises(ValueError):recover(self.sealed,wrong,self.target)
        data=bytearray(self.sealed.read_bytes())
        data[-1]^=1
        self.sealed.write_bytes(data)
        with self.assertRaises(ValueError):recover(self.sealed,self.key,self.target)
        self.assertFalse(self.target.exists())

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):generate_key(self.key)
        with self.assertRaises(FileExistsError):archive(self.source,self.sealed,self.key)
        with self.assertRaises(FileExistsError):recover(self.sealed,self.key,self.source)
        Path(str(self.target)+".factors").touch()
        with self.assertRaises(FileExistsError):recover(self.sealed,self.key,self.target)
        self.assertFalse(self.target.exists())

    def test_key_permissions(self):
        self.key.chmod(0o644)
        with self.assertRaises(ValueError):recover(self.sealed,self.key,self.target)
