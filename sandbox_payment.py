"""Operator-only Stripe test intent probe. No payment method, capture or confirmation."""
import argparse
import hashlib
from http.client import HTTPSConnection
import json
import os
import re
from urllib.parse import urlencode
from monetization import load, preview


def probe(plan, attempt, key, connect=HTTPSConnection):
    config=load()
    if config["billing_enabled"] is not False or config["mode"]!="test":
        raise ValueError("Test mode required")
    if not re.fullmatch("sk_test_[a-zA-Z0-9]{12,}",key):
        raise ValueError("Test credential required")
    if not re.fullmatch("[a-zA-Z0-9_-]{8,64}",attempt):
        raise ValueError("Supply a stable test attempt identifier")
    cents=preview(config,plan)["monthly_cents"]
    if cents<50:
        raise ValueError("Select a priced test plan")
    body=urlencode({"amount":cents,"currency":"usd","confirm":"false",
                    "payment_method_types[]":"card","capture_method":"manual"})
    headers={"Authorization":"Bearer "+key,"Content-Type":"application/x-www-form-urlencoded",
             "Idempotency-Key":hashlib.sha256(("nn-probe-"+attempt).encode()).hexdigest()}
    conn=connect("api.stripe.com",timeout=12)
    try:
        conn.request("POST","/v1/payment_intents",body,headers)
        response=conn.getresponse()
        if response.status!=200:
            raise ValueError("Sandbox rejected probe")
        data=json.loads(response.read(65536))
    finally:
        conn.close()
    if (data.get("livemode") is not False or data.get("status")!="requires_payment_method"
        or data.get("amount")!=cents or data.get("currency")!="usd" or data.get("amount_received")!=0):
        raise ValueError("Unexpected sandbox state")
    return dict(plan=plan,amount_cents=cents,status=data["status"],billing_enabled=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("attempt")
    args=parser.parse_args()
    print(probe(args.plan,args.attempt,os.getenv("NN_STRIPE_TEST_KEY","")))
