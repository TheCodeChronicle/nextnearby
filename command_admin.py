"""Loopback-only test administration. Use synthetic records; never expose online."""
import owner_history
import partner_review
import argparse
import html
import json
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from commercial_store import Store
from command_forms import form,parse
import pricing_forms

from datetime import date
from http.cookies import SimpleCookie
from getpass import getpass
from local_auth import Auth
from identity_store import Directory
from accounts import assign, member


import member_directory
import member_portal


def account_panel(store,auth,token,state=None):
    heading,rows,hidden=member_directory.controls(store,auth,date.today(),token,state)
    parts=[heading,"<p>Trials and complimentary grants revert to Explorer. Leave offer blank for catalog pricing.</p>"]
    for name,role,v,d,features,benefits,raw in rows:
        options="".join('<option '+('selected' if p['id']==d['plan'] else '')+'>'+p['id']+'</option>' for p in store.config['plans'])
        partner='<label>Campaign ID<input name="campaign" value="'+html.escape(d["campaign"])+'"></label>' if role=="partner" else ""
        history=member_directory.history(store,name)
        parts.append(f"""<article><h3>{name} · {role}</h3>{member_directory.summary(d,features,benefits,raw)}<form method="post">{hidden}
        <input type="hidden" name="token" value="{token}"><input type="hidden" name="action" value="member">
        <input type="hidden" name="version" value="{v}"><input type="hidden" name="name" value="{name}">
        <div class="form-grid"><label>Plan<select name="plan">{options}</select></label>
        <label>Offer code<input name="code" value="{html.escape(d['offer'])}"></label>{partner}
        <label>Access<select name="active"><option>active</option><option {'selected' if not d['active'] else ''}>suspended</option></select></label></div>
        <button>Save membership</button></form>{history}</article>""")
    if isinstance(auth,Directory):
        log=html.escape(json.dumps(auth.history(),indent=2))
        parts.append(f"<details><summary>Identity history · last 100</summary><pre>{log}</pre></details>")
    return "".join(parts)+"</section>"


def page(store,token,message="",role="owner",extra=""):

    esc=lambda x:html.escape(str(x),quote=True)
    sections=[extra]
    if role=="owner":sections.append(pricing_forms.render(store,token))
    for kind in (("campaign","offer") if role in ("owner","admin") else ()):
        cards=[]
        for item in store.list(kind):
            history=store.history(kind,item["id"])
            raw=dict(item["record"])
            raw.pop("duration_days",None)
            if kind=="offer":raw["existing_member_only"]="true" if raw.get("existing_member_only") else "false"
            editor=form(kind,raw,token,item["version"])
            cards.append(f'<article><h3>{esc(item["id"])} · v{item["version"]}</h3>{editor}<details><summary>Audit history ({len(history)})</summary><pre>{esc(json.dumps(history,indent=2,ensure_ascii=False))}</pre></details></article>')
        example=({"id":"demo","package":"town","scope":"town","target":"fuquay-varina","sponsor":"Example sponsor","headline":"Sample creative","description":"Synthetic test campaign","url":"https://example.com","start":"2026-12-16","duration_days":30,"state":"draft","mode":"test","publish":False} if kind=="campaign" else {"code":"DEMO50","kind":"percent","plan":"plus","value":50,"start":"2026-12-16","duration_days":30,"state":"draft","mode":"test","enabled_live":False})
        sections.append(f'<section><h2>{kind.title()}s</h2><details><summary>Create test {kind}</summary>{form(kind,example,token,0)}</details>{"".join(cards)}</section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NextNearby Command Admin</title><style>
    *{{box-sizing:border-box}}body{{background:#0b1524;color:#f2f7fc;font:16px/1.5 system-ui;margin:0}}main{{max-width:1000px;margin:auto;padding:20px}}h1{{color:#40d9b0}}article,details{{background:#17273a;border:1px solid #304256;border-radius:14px;padding:16px;margin:12px 0}}textarea{{display:block;width:100%;min-height:270px;background:#0b1524;color:white;border:1px solid #587087;padding:12px;font:14px monospace;border-radius:8px}}button{{min-height:44px;padding:8px 18px;background:#40d9b0;border:0;border-radius:10px;color:#0b1524;font-weight:700;margin-top:8px}} .form-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:12px}}label{{display:grid;gap:5px;font-size:14px}}input,select{{width:100%;min-height:44px;background:#0b1524;color:white;border:1px solid #587087;border-radius:8px;padding:9px;font:inherit}} .feature-checks{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}}.feature-checks label{{display:flex;align-items:center;gap:8px}}.feature-checks input{{width:20px;min-height:20px;accent-color:#40d9b0}}[role=status]{{overflow-wrap:anywhere}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}summary{{cursor:pointer}}.notice{{color:#b2c1d2}}
    </style></head><body><main><h1>NextNearby. {"Command Center" if role in ("owner","admin") else role.title()+" portal"}</h1><p class="notice">Local test mode only. Synthetic data only. No real customer accounts, payments or ad publication. Do not expose this application online.</p><p role="status">{esc(message)}</p>{"".join(sections)}</main></body></html>"""

NEW_PASSWORD = """<label>New test password<input type="password" name="new" autocomplete="new-password" minlength="12" maxlength="128" required></label>
<label>Repeat new password<input type="password" name="repeat" autocomplete="new-password" required></label>"""


def security_forms(token):
    hidden=f'<input type="hidden" name="token" value="{token}">'
    current='<label>Current password<input type="password" name="current" autocomplete="current-password" required></label>'
    return f"""<details><summary>Account security</summary>
        <form method="post">{hidden}{current}{NEW_PASSWORD}
        <button name="action" value="change">Change password and sign out everywhere</button></form>
        <p>A recovery code works once for 15 minutes while this server runs. Generating a new code replaces the old one.</p>
        <form method="post">{hidden}{current}<button name="action" value="issue">Generate recovery code</button></form>
        </details>"""


def session_panel(auth,sid,token):
    sessions=auth.active_sessions(sid)
    parts=[f'<details id="sessions"><summary>Active sessions ({len(sessions)})</summary>',
           '<p>Browser names are estimates. Times are UTC. Signing out takes effect on the next request.</p>',
           '<form method="post"><input type="hidden" name="action" value="revoke_session">',
           f'<input type="hidden" name="token" value="{html.escape(token)}">']
    for item in sessions:
        label="This session" if item["current"] else "Other session"
        parts.append(f"""<article><strong>{label} · {html.escape(item["browser"])}</strong>
            <p>Signed in {item["started"]} UTC · {item["minutes"]} min remaining</p>""")
        if not item["current"]:
            parts.append(f'<button name="reference" value="{item["reference"]}">End this session</button>')
        parts.append("</article>")
    if len(sessions)>1:
        parts.append('<button name="reference" value="others">End all other sessions</button>')
    return "".join(parts)+"</form></details>"


def handler(store,auth,port):
    if not isinstance(auth,Directory):
        raise TypeError("Portal requires persistent identity and factor checks")
    class Handler(BaseHTTPRequestHandler):
        timeout=10

        def identity(self):
            cookie=SimpleCookie()
            cookie.load(self.headers.get("Cookie",""))
            self.sid=cookie["nn"].value if "nn" in cookie else ""
            self.user=auth.session(self.sid)
            if self.user and not member(store,self.user["username"])[1]["active"]:
                auth.logout(self.sid)
                self.user=None

        def allowed(self):
            return self.path=="/" and self.headers.get_all("Host")==[f"127.0.0.1:{port}"]

        def send_page(self,code=200,message="",cookie=None):
            if not self.user:
                body=page(store,"",message,"login", """<form method="post">
                <input type="hidden" name="action" value="login">
                <label>Test username<input required name="username" autocomplete="username"></label>
                <label>Password<input required type="password" name="password" autocomplete="current-password"></label>
                <label>Authenticator code (owner and admin only)<input name="otp" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}"></label>
                <button>Sign in</button></form>""" + (f"""<details><summary>Use recovery code</summary>
                <form method="post"><label>Test username<input name="username" autocomplete="username" required></label>
                <label>Recovery code<input name="code" type="password" autocomplete="off" required></label>
                {NEW_PASSWORD}<button name="action" value="recover">Reset password</button></form></details>""" if isinstance(auth,Directory) else ""))
            else:
                name,role,token=(self.user[k] for k in ("username","role","csrf"))
                extra=f'<form method="post">{name} · <input type="hidden" name="token" value="{token}"><button name="action" value="logout">Sign out</button></form>'
                extra+=session_panel(auth,self.sid,token)
                if role=="owner":
                    extra+=owner_history.panel(store,token,getattr(self,"audit_state",None))
                    extra+=partner_review.owner_panel(store,token)+account_panel(store,auth,token,getattr(self,"directory_state",None))
                elif role in ("customer","partner"):
                    if isinstance(auth,Directory):extra+=security_forms(token)
                    extra+=member_portal.panel(store,name,token,date.today(),getattr(self,"preview_code",None))
                    if role=="partner":
                        extra+=partner_review.partner_panel(store,name,token)
                body=page(store,token,message,role,extra)
            data=body.encode()
            self.send_response(code)
            if cookie is not None:
                self.send_header("Set-Cookie","nn="+cookie+"; HttpOnly; SameSite=Strict; Path=/"+("" if cookie else "; Max-Age=0"))
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if not self.allowed():return self.send_error(403)
            self.identity()
            self.send_page()

        def do_POST(self):
            if not self.allowed() or self.headers.get_all("Origin")!=[f"http://127.0.0.1:{port}"]:
                return self.send_error(403)
            self.identity()
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=32768 or self.headers.get_content_type()!="application/x-www-form-urlencoded":
                    return self.send_error(400)
                fields=parse_qs(self.rfile.read(length).decode(),strict_parsing=True,max_num_fields=128,keep_blank_values=True)
                def one(key):
                    value,=fields[key]
                    return value
                kind=one("action")
                if kind in ("change","recover"):
                    if one("new")!=one("repeat") or not 12<=len(one("new"))<=128:
                        return self.send_page(400,"Enter matching passwords of 12–128 characters.")
                if kind=="recover":
                    if (self.user or not isinstance(auth,Directory)
                            or not member(store,one("username"))[1]["active"]
                            or not auth.recover(one("username"),one("code"),one("new"))):
                        return self.send_page(400,"Recovery unavailable. Check the code or contact the local operator.")
                    return self.send_page(message="Password reset. Sign in again.",cookie="")
                if kind=="login":
                    sid=auth.login(one("username"),one("password"),one("otp") if "otp" in fields else "",agent=self.headers.get("User-Agent",""))
                    if not sid or not member(store,one("username"))[1]["active"]:
                        if sid:auth.logout(sid)
                        return self.send_page(401,"Sign-in unavailable.")
                    auth.logout(self.sid)
                    self.sid=sid
                    self.user=auth.session(sid)
                    return self.send_page(cookie=sid)
                if not self.user or not secrets.compare_digest(one("token"),self.user["csrf"]):
                    return self.send_error(403)
                if kind in ("change","issue"):
                    if not isinstance(auth,Directory) or self.user["role"] not in ("partner","customer"):
                        return self.send_error(403)
                    name=self.user["username"]
                    try:
                        if kind=="issue":
                            code=auth.issue_code(name,one("current"))
                            return self.send_page(message="One-time code (15 minutes) "+code)
                        auth.change(name,one("current"),one("new"))
                    except ValueError:
                        return self.send_page(400,"Check your current password and use a different new password.")
                    self.user=None
                    return self.send_page(message="Password changed. Sign in again.",cookie="")
                if kind=="revoke_session":
                    removed=auth.revoke_other(self.sid,one("reference"))
                    if not removed:
                        return self.send_page(400,"Session unavailable. Refresh the session list.")
                    return self.send_page(message=f"Other sessions ended: {removed}.")
                if kind=="logout":
                    auth.logout(self.sid)
                    self.user=None
                    return self.send_page(cookie="")
                if kind in ("propose","decide"):
                    try:
                        partner_review.apply(store,self.user,kind,one)
                    except PermissionError:
                        return self.send_error(403)
                    return self.send_page(message="Partner request saved. Nothing published.")
                if kind=="preview_offer":
                    if self.user["role"] not in ("customer","partner"):
                        return self.send_error(403)
                    self.preview_code=one("code")
                    return self.send_page()
                if kind=="history":
                    if self.user["role"]!="owner":return self.send_error(403)
                    try:
                        self.audit_state=owner_history.parse(lambda k:one("audit_"+k) if "audit_"+k in fields else "")
                    except ValueError:
                        return self.send_page(400,"Check audit filters and date range.")
                    return self.send_page()
                if kind=="directory":
                    if self.user["role"]!="owner":return self.send_error(403)
                    self.directory_state=member_directory.parse(one)
                    return self.send_page()
                if kind=="member":
                    if self.user["role"]!="owner":return self.send_error(403)
                    if "query" in fields:self.directory_state=member_directory.parse(one)
                    name=one("name")
                    role=auth.accounts[name][0]
                    if role not in ("customer","partner") or one("active") not in ("active","suspended"):
                        return self.send_error(403)
                    assign(store,name,self.user["username"],int(one("version")),one("plan"),one("code"),
                           one("active")=="active",one("campaign") if role=="partner" else "",date.today())
                    if one("active")=="suspended":
                        if isinstance(auth,Directory):auth.recovery.pop(name,None)
                        auth.revoke_user(name)
                    return self.send_page(message="Test membership saved.")
                if not auth.permits(self.sid,kind+"_write"):return self.send_error(403)
                expected=int(one("version"))
                if kind=="pricing":
                    version=store.save_pricing(pricing_forms.parse(fields,store.config),expected,actor=self.user["username"])
                else:
                    raw=parse(kind,fields,expected)
                    version=store.save(kind,raw,expected,actor=self.user["username"])
                self.send_page(message=f"Test record saved, version {version}.")
            except (ValueError,KeyError,TypeError,OverflowError):
                self.send_page(400,"Record rejected. Check fields, dates, version and campaign conflicts.")
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database",required=True)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--account",action="append",default=[],metavar="ROLE:USERNAME")
    p.add_argument("--reset",metavar="USERNAME",help="Offline credential replacement")
    p.add_argument("--link-existing",action="append",default=[],metavar="ROLE:USERNAME")
    p.add_argument("--rotate-factor",metavar="USERNAME",help="Replace a privileged authenticator offline")
    args=p.parse_args()
    import os
    os.umask(0o077)
    if not 1024<=args.port<=65535:
        raise SystemExit("Invalid port")
    store=Store(args.database)
    auth=Directory(store)
    def password(name):
        first=getpass(f"Synthetic password for {name} (12–128 characters): ")
        if first!=getpass("Repeat password: "):
            raise SystemExit("Password mismatch")
        return first
    def enroll(name):
        import sys
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise SystemExit("Use a private interactive terminal for authenticator setup")
        def confirm(secret):
            print(f"Add NextNearby test / {name} in your authenticator (TOTP, SHA1, 6 digits, 30 seconds).")
            print("Manual setup key:",secret)
            return getpass("Confirm current six-digit code: ").strip()
        auth.enroll(name,confirm)
        print("Enrolled. Use the next code when signing in.")
    if args.rotate_factor:
        if args.reset or args.account or args.link_existing:
            raise SystemExit("Rotate one factor at a time")
        enroll(args.rotate_factor)
        return
    if args.reset:
        if args.account or args.link_existing or args.reset not in auth.accounts:
            raise SystemExit("Reset one existing identity at a time")
        auth.reset(args.reset,password(args.reset))
        return
    if not auth.accounts:
        auth.add("owner",password("owner"),"owner")
    for link,pairs in ((False,args.account),(True,args.link_existing)):
        for pair in pairs:
            role,name=pair.split(":",1)
            auth.add(name,password(name),role,link=link)
    for name,(role,*_) in auth.accounts.items():
        if role in ("owner","admin") and not auth.factors.enrolled(name):
            enroll(name)
    server=HTTPServer(("127.0.0.1",args.port),handler(store,auth,args.port))
    print(f"Local test admin: http://127.0.0.1:{args.port}/",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
