import re
import base64
from privileged_mfa import code_at
import unittest
from pathlib import Path
from datetime import date, timedelta
from threading import Thread
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from http.client import HTTPConnection
from command_admin import HTTPServer, handler, Store, Directory
from accounts import effective, assign
from commercial_backup import backup, restore


class Portal(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.store=Store(self.root/"test.db")
        self.auth=Directory(self.store)
        for role in ("owner","customer","admin","partner"):
            self.auth.add(role,"test-password",role)
        self.keys={}
        self.auth.factors.clock=lambda:300
        for name in ("owner","admin"):
            def confirm(encoded):
                self.keys[name]=base64.b32decode(encoded)
                return code_at(self.keys[name],10)
            self.auth.enroll(name,confirm)
        self.auth.factors.clock=lambda:330
        server=HTTPServer(("127.0.0.1",0),None)
        self.port=server.server_port
        server.RequestHandlerClass=handler(self.store,self.auth,self.port)
        server.RequestHandlerClass.log_message=lambda *args:None
        Thread(target=server.serve_forever,args=(.02,),daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.cookie=""

    def request(self,status=200,**fields):
        conn=HTTPConnection("127.0.0.1",self.port,timeout=3)
        headers={"Cookie":self.cookie,"Origin":f"http://127.0.0.1:{self.port}",
                 "Content-Type":"application/x-www-form-urlencoded"}
        conn.request("POST" if fields else "GET","/",urlencode(fields),headers)
        r=conn.getresponse()
        body=r.read().decode()
        conn.close()
        self.assertEqual(r.status,status)
        if r.getheader("Set-Cookie"):
            self.cookie=r.getheader("Set-Cookie").split(";")[0]
        return body

    def login(self,role):
        otp=code_at(self.keys[role],11) if role in self.keys else ""
        body=self.request(action="login",username=role,password="test-password",otp=otp)
        self.token=re.search('name="token" value="([^"]+)"',body)[1]
        return body

    def test_boundaries(self):
        self.assertNotIn("Membership pricing",self.request())
        for role in ["admin","customer","partner"]:
            self.assertNotIn("Membership pricing",self.login(role))
            for action in ["pricing","member"]:
                self.request(403,action=action,token=self.token)
        self.request(403,action="campaign",token=self.token)
        self.assertIn("Membership pricing",self.login("owner"))
        self.request(403,action="logout",token="incorrect")
        old=self.cookie
        self.request(action="logout",token=self.token)
        self.cookie=old
        self.assertNotIn("Membership pricing",self.request())

    def test_grants(self):
        today=date.today()
        self.login("customer")
        customer=self.cookie
        self.login("owner")
        self.request(action="offer",token=self.token,kind="trial",version=0,code="FREE",
                     plan="plus",state="scheduled",start=today,duration_days=10,benefit_days=2)
        grant=dict(action="member",token=self.token,version=0,name="customer",code="FREE",
                   plan="plus",active="active")
        self.request(**grant)
        self.request(400,**grant)
        self.assertIn("alerts",effective(self.store,"customer",today)[2])
        self.assertNotIn("alerts",effective(self.store,"customer",today+timedelta(days=2))[2])
        grant.update(active="suspended",version=1)
        self.request(**grant)
        self.cookie=customer
        self.assertIn("Sign in",self.request())
        backup(self.store.path,self.root/"copy")
        restore(self.root/"copy",self.root/"recovered")
        self.assertEqual(len(Store(self.root/"recovered").history("member","customer")),2)

    def test_locked_rate(self):
        today=date.today()
        self.store.save("offer",dict(mode="test",enabled_live=False,code="LOCK",kind="grandfathered",
            plan="plus",value=200,start=today.isoformat(),duration_days=3,state="scheduled",existing_member_only=True),0)
        def save(v,code):
            assign(self.store,"customer","owner",v,"plus",code,True,"",today)
        with self.assertRaises(ValueError):save(0,"LOCK")
        save(0,"")
        save(1,"LOCK")
        plans=self.store.pricing()[1]["plans"]
        plans[1]["monthly_cents"]=599
        self.store.save_pricing(plans,0)
        self.assertEqual(effective(self.store,"customer",today+timedelta(days=90))[1]["cents"],200)

    def test_partner_isolation(self):
        for name in ("assigned","unrelated"):
            self.store.save("campaign",dict(id=name,package="town",scope="town",target="fuquay-varina",
                sponsor="Demo",headline=name+" headline",description="Sample creative",
                url="https://example.com",start="2026-12-01",duration_days=31,state="draft",
                mode="test",publish=False),0)
        self.login("owner")
        self.request(action="member",token=self.token,name="partner",campaign="assigned",
                     plan="explorer",code="",active="active",version=0)
        body=self.login("partner")
        self.assertIn("assigned headline",body)
        self.assertNotIn("unrelated headline",body)
        self.request(403,action="campaign",token=self.token)
        self.assertNotIn("assigned headline",self.login("customer"))

    def test_self_recovery(self):
        self.login("customer")
        old=self.cookie
        body=self.request(action="issue",token=self.token,current="test-password")
        code=re.search(r"15 minutes\) ([a-zA-Z0-9_-]{43})",body)[1]
        self.cookie=""
        reset=dict(action="recover",username="customer",code=code,new="changed-password",repeat="changed-password")
        self.request(400,**dict(reset,username="partner"))
        self.request(**reset)
        self.request(400,**reset)
        self.cookie=old
        self.assertIn("Sign in",self.request())
        self.request(401,action="login",username="customer",password="test-password")
        self.assertIn("Account security",self.request(action="login",username="customer",password="changed-password"))
        self.assertNotIn(code,str(self.auth.history()))

    def test_change(self):
        self.login("owner")
        self.request(403,action="issue",token=self.token,current="test-password")
        self.login("partner")
        data=dict(action="change",token=self.token,current="test-password",new="changed-password",repeat="changed-password")
        self.request(400,**dict(data,current="incorrect"))
        self.request(403,**dict(data,token="invalid"))
        self.assertIn("Sign in",self.request(**data))
        self.assertIn("Account security",self.request(action="login",username="partner",password="changed-password"))
        backup(self.store.path,self.root/"after-change")

    def test_factor_required_and_not_reusable(self):
        for name in ("owner","admin"):
            login=dict(action="login",username=name,password="test-password")
            self.request(401,**login)
            self.request(401,**login,otp=code_at(self.keys[name],10))
            self.login(name)
            self.request(action="logout",token=self.token)
            self.request(401,**login,otp=code_at(self.keys[name],11))
            self.auth.failures.clear()

    def test_factor_restart_and_rotation(self):
        self.login("owner")
        restored=Directory(self.store)
        restored.factors.clock=lambda:330
        self.assertIsNone(restored.login("owner","test-password",code_at(self.keys["owner"],11)))
        with self.assertRaises(ValueError):self.auth.enroll("owner",lambda k:"incorrect")
        self.assertIn("Membership pricing",self.request())
        self.auth.enroll("owner",lambda k:code_at(base64.b32decode(k),11))
        self.assertNotIn("Membership pricing",self.request())

    def test_totp_reference(self):
        # Six low digits of the RFC 6238 SHA-1 examples.
        key=b"12345678901234567890"
        self.assertEqual(code_at(key,59//30),"287082")
        self.assertEqual(code_at(key,1111111109//30),"081804")
