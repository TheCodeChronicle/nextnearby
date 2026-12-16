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

    def prepare_review(self):
        self.store.save("campaign",dict(id="demo",package="town",scope="town",target="cary",
            sponsor="Demo",headline="Original",description="Original copy",url="https://example.com",
            start="2026-12-16",duration_days=31,state="draft",mode="test",publish=False),0)
        assign(self.store,"partner","owner",0,"explorer","",True,"demo",date.today())
        self.login("partner")
        self.partner_session=self.cookie
        return dict(action="propose",token=self.token,request_id="partner:demo:1",revision=0,
                    base=1,headline="New headline",description="<script>Example</script>")

    def test_review_and_restore(self):
        draft=self.prepare_review()
        self.request(403,**dict(draft,request_id="partner:other:1"))
        self.request(403,**dict(draft,action="decide"))
        self.request(400,**dict(draft,headline="x"*101))
        self.request(**dict(draft,publish="true",url="https://unrelated.example"))
        self.request(400,**draft)
        self.assertEqual(self.store.list("campaign")[0]["version"],1)
        self.login("admin")
        self.request(403,action="decide",token=self.token)
        body=self.login("owner")
        self.assertIn("Partner requests (1)",body)
        self.assertNotIn("<script>Example</script>",body)
        decision=dict(action="decide",token=self.token,request_id=draft["request_id"],
                      revision=1,decision="approved",note="Good")
        self.request(400,**dict(decision,note="x"*251))
        self.assertEqual(len(self.store.history("campaign","demo")),1)
        self.request(**decision)
        self.request(400,**decision)
        record=self.store.list("campaign")[0]["record"]
        self.assertEqual(record["headline"],draft["headline"])
        self.assertEqual(record["url"],"https://example.com")
        self.assertFalse(record["publish"])
        backup(self.store.path,self.root/"archive")
        restore(self.root/"archive",self.root/"restored")
        restored=Store(self.root/"restored")
        history=restored.history("proposal",draft["request_id"])
        self.assertEqual([e["actor"] for e in history],["partner","owner"])

    def test_return_resubmit_and_stale_campaign(self):
        draft=self.prepare_review()
        self.request(**draft)
        self.cookie=""
        self.login("owner")
        owner=self.cookie
        decision=dict(action="decide",token=self.token,request_id=draft["request_id"],
                      revision=1,decision="returned",note="Please revise")
        self.request(**decision)
        self.cookie=self.partner_session
        self.assertIn("Please revise",self.request())
        self.request(**dict(draft,revision=2))
        self.cookie=owner
        record=self.store.list("campaign")[0]["record"]
        record.pop("duration_days",None)
        self.store.save("campaign",dict(record,headline="Owner revision"),1)
        self.request(400,**dict(decision,decision="approved",revision=3))
        self.assertEqual(self.store.list("campaign")[0]["record"]["headline"],"Owner revision")

    def test_review_assignment_revocation(self):
        draft=self.prepare_review()
        self.request(**draft)
        assign(self.store,"partner","owner",1,"explorer","",True,"",date.today())
        self.request(403,**dict(draft,revision=1))
        self.login("owner")
        self.request(400,action="decide",token=self.token,request_id=draft["request_id"],
                     revision=1,decision="approved",note="")

    def test_owner_directory(self):
        fields=dict(action="directory",query="",role_filter="",plan_filter="",access_filter="",offer_filter="",offset=0)
        self.login("admin")
        self.request(403,token=self.token,**fields)
        self.login("owner")
        for i in range(14):
            self.auth.add(f"demo{i:02d}","test-password","customer")
        first=self.request(token=self.token,**fields)
        self.assertIn("16 matching",first)
        self.assertNotIn('name="name" value="demo13"',first)
        fields["offset"]=1
        second=self.request(token=self.token,**fields)
        self.assertIn('name="name" value="demo13"',second)
        fields.update(offset=0,query="DEMO13")
        body=self.request(token=self.token,**fields)
        self.assertIn("1 matching",body)
        self.assertNotIn('name="name" value="demo12"',body)
        fields["query"]="<script>bad</script>"
        self.assertNotIn(fields["query"],self.request(token=self.token,**fields))
        fields["access_filter"]="unknown"
        self.request(400,token=self.token,**fields)

    def test_directory_expiry(self):
        from member_directory import directory
        today=date.today()
        self.store.save("offer",dict(mode="test",enabled_live=False,code="WEEK",kind="trial",
            plan="plus",benefit_days=8,start=today.isoformat(),duration_days=2,state="scheduled"),0)
        assign(self.store,"customer","owner",0,"plus","WEEK",True,"",today)
        counts,rows=directory(self.store,self.auth,today,{"offer_filter":"expiring soon"})
        self.assertEqual(counts["expiring"],1)
        self.assertEqual(rows[0][0],"customer")
        counts,rows=directory(self.store,self.auth,today+timedelta(days=8),{"offer_filter":"expired"})
        self.assertEqual(rows[0][3]["plan"],"explorer")
        self.assertEqual(counts["expiring"],0)

    def test_unchanged_membership_preserves_request(self):
        draft=self.prepare_review()
        self.request(**draft)
        assign(self.store,"partner","owner",1,"explorer","",True,"demo",date.today())
        self.assertEqual(len(self.store.history("member","partner")),1)
        self.login("owner")
        self.request(action="decide",token=self.token,request_id=draft["request_id"],
                     revision=1,decision="approved",note="")

    def test_read_only_offer_preview(self):
        today=date.today()
        self.store.save("offer",dict(mode="test",enabled_live=False,code="HELLO",kind="trial",
            plan="plus",benefit_days=7,start=today.isoformat(),duration_days=2,state="scheduled"),0)
        self.login("customer")
        args=dict(action="preview_offer",token=self.token,code=" hello ")
        self.request(403,**dict(args,token="bad"))
        page=self.request(**args,plan="business",name="partner")
        self.assertIn("Eligible preview · Plus at $0.00",page)
        self.assertIn(f"From {today+timedelta(days=7)}, Explorer",page)
        self.assertEqual(self.store.history("member","customer"),[])
        self.assertNotIn("HELLO",self.request())
        assign(self.store,"customer","owner",0,"plus","HELLO",True,"",today)
        self.assertIn("Already active",self.request(**args))
        self.assertEqual(len(self.store.history("member","customer")),1)
        self.login("admin")
        self.request(403,action="preview_offer",token=self.token,code="HELLO")

    def test_locked_offer_and_discount(self):
        today=date.today()
        for code,kind,value in [("EXISTING","grandfathered",250),("HALF","percent",50)]:
            self.store.save("offer",dict(mode="test",enabled_live=False,code=code,kind=kind,
                plan="plus",value=value,start=today.isoformat(),duration_days=1,state="scheduled",
                existing_member_only=kind=="grandfathered"),0)
        self.login("partner")
        def check(code):
            return self.request(action="preview_offer",token=self.token,code=code)
        self.assertIn("unavailable for your account",check("EXISTING"))
        self.assertIn("unavailable for your account",check("UNKNOWN"))
        self.assertIn("Plus at $2.00",check("HALF"))
        self.assertIn("Ends today",check("HALF"))
        assign(self.store,"partner","owner",0,"plus","HALF",True,"",today)
        body=check("EXISTING")
        self.assertIn("Locked monthly rate",body)
        self.assertIn("Offers do not stack",body)
        from member_portal import panel
        expired=panel(self.store,"partner","test",today+timedelta(days=1))
        self.assertIn("HALF ended",expired)
        self.assertIn("Monthly preview $3.99",expired)

    def test_timeline_access(self):
        for role in ("admin","customer","partner"):
            self.assertNotIn("View audit timeline",self.login(role))
            self.request(403,action="history",token=self.token,audit_page=0)
        self.login("owner")
        self.request(403,action="history",token="bad",audit_page=0)
        args=dict(action="history",token=self.token,audit_page=0)
        self.request(400,**args,audit_start="2026-12-17",audit_end="2026-12-16")
        self.request(400,**args,audit_kind="secret")
        page=self.request(**args,audit_kind="identity",audit_record="PARTNER",audit_actor="operator")
        self.assertIn("1 matching event",page)
        self.assertIn("partner · create",page)
        self.assertNotIn("test-password",page)

    def test_timeline_pages(self):
        for i in range(22):
            assign(self.store,"customer","owner",i,"plus" if i%2 else "explorer","",True,"",date.today())
        self.login("owner")
        args=dict(action="history",token=self.token,audit_kind="member",audit_actor="OWNER")
        first=self.request(**args,audit_page=0).split('id="audit"')[1].split("</section>")[0]
        self.assertIn("22 matching events",first)
        self.assertIn("customer · v22",first)
        self.assertNotIn("customer · v2</summary>",first)
        page=self.request(**args,audit_page=1)
        self.assertIn("customer · v2</summary>",page)
        self.assertIn("0 matching events",self.request(**args,audit_page=0,audit_record="%"))

    def test_remote_logout_boundaries(self):
        self.login("partner")
        other=self.cookie
        self.cookie=""
        self.login("customer")
        first=self.cookie
        first_token=self.token
        self.cookie=""
        body=self.login("customer")
        self.assertIn("Active sessions (2)",body)
        self.assertNotIn(first_token,body)
        self.assertNotIn(first.split("=")[1],body)
        ref=re.search('name="reference" value="([a-f0-9]{32})"',body)[1]
        args=dict(action="revoke_session",reference=ref,token=self.token)
        self.request(403,**dict(args,token="wrong"))
        current=self.cookie
        self.cookie=other
        self.request(400,**dict(args,token=self.auth.session(other.split("=")[1])["csrf"]))
        self.cookie=current
        self.assertIn("Active sessions (1)",self.request(**args))
        self.request(400,**args)
        self.cookie=first
        self.assertIn("Sign in",self.request())
        self.cookie=other
        self.assertIn("Account security",self.request())

    def test_other_sessions_and_expiration(self):
        self.auth.clock=lambda:100
        sid=self.auth.login("customer","test-password",agent="Firefox/100 <script>")
        self.auth.clock=lambda:101
        second=self.auth.login("customer","test-password")
        third=self.auth.login("customer","test-password")
        self.assertEqual(len(self.auth.active_sessions(sid)),3)
        self.assertEqual(self.auth.active_sessions(sid)[0]["browser"],"Firefox")
        self.assertEqual(self.auth.revoke_other(sid,self.auth.active_sessions(sid)[0]["reference"]),0)
        self.auth.clock=lambda:1900
        self.assertEqual(self.auth.active_sessions(sid),[])
        self.assertEqual(self.auth.revoke_other(sid,"others"),0)
        self.assertEqual(self.auth.revoke_other(second,"others"),1)
        self.assertIsNone(self.auth.session(third))
        self.assertIsNotNone(self.auth.session(second))
