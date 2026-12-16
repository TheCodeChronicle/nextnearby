import json
import unittest
from unittest.mock import Mock
from sandbox_payment import probe


class Sandbox(unittest.TestCase):
    def test_reject_before_connect(self):
        connect=Mock()
        for plan,key in [("plus","sk_live_abcdefghijkl"),("explorer","sk_test_abcdefghijkl")]:
            with self.assertRaises(ValueError):
                probe(plan,"attempt1",key,connect)
        connect.assert_not_called()

    def test_intent(self):
        connect=Mock()
        conn=connect.return_value
        response=conn.getresponse.return_value
        response.status=200
        for live in (False,True):
            response.read.return_value=json.dumps(dict(livemode=live,status="requires_payment_method",
                amount=399,currency="usd",amount_received=0))
            if live:
                with self.assertRaises(ValueError):
                    probe("plus","attempt1","sk_test_abcdefghijkl",connect)
            else:
                self.assertFalse(probe("plus","attempt1","sk_test_abcdefghijkl",connect)["billing_enabled"])
        self.assertIn("confirm=false",conn.request.call_args.args[2])
        self.assertEqual(*[c.args[3]["Idempotency-Key"] for c in conn.request.call_args_list])
