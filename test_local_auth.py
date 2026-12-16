import unittest
from local_auth import Auth

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.auth=Auth(clock=lambda:self.now,ttl=60)
        self.auth.add("demo-owner","synthetic-password-123","owner")
        self.auth.add("demo-admin","synthetic-password-456","admin")
        self.auth.add("demo-customer","synthetic-password-789","customer")
    def test_owner(self):
        token=self.auth.login("demo-owner","synthetic-password-123")
        self.assertTrue(self.auth.permits(token,"pricing_write"))
        self.assertNotEqual(token,self.auth.session(token)["csrf"])
    def test_admin(self):
        token=self.auth.login("demo-admin","synthetic-password-456")
        self.assertTrue(self.auth.permits(token,"campaign_write"))
        self.assertFalse(self.auth.permits(token,"pricing_write"))
    def test_customer(self):
        token=self.auth.login("demo-customer","synthetic-password-789")
        self.assertFalse(self.auth.permits(token,"admin_read"))
    def test_expiration(self):
        token=self.auth.login("demo-owner","synthetic-password-123")
        self.now=60
        self.assertIsNone(self.auth.session(token))
    def test_logout(self):
        token=self.auth.login("demo-owner","synthetic-password-123")
        self.auth.logout(token)
        self.assertIsNone(self.auth.session(token))
    def test_rate_limit(self):
        for _ in range(5):self.assertIsNone(self.auth.login("demo-owner","incorrect"))
        self.assertIsNone(self.auth.login("demo-owner","synthetic-password-123"))
        self.now=61
        self.assertIsNotNone(self.auth.login("demo-owner","synthetic-password-123"))
    def test_no_plaintext_storage(self):
        self.assertNotIn("synthetic-password-123",repr(self.auth.accounts))
    def test_duplicate(self):
        with self.assertRaises(ValueError):self.auth.add("demo-owner","another-password","admin")
if __name__=="__main__":unittest.main()
