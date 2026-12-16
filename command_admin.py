"""Loopback-only test administration. Use synthetic records; never expose online."""
import argparse
import html
import json
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from commercial_store import Store
from command_forms import form,parse
import pricing_forms

def page(store,token,message=""):
    esc=lambda x:html.escape(str(x),quote=True)
    sections=[pricing_forms.render(store,token)]
    for kind in ("campaign","offer"):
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
    *{{box-sizing:border-box}}body{{background:#0b1524;color:#f2f7fc;font:16px/1.5 system-ui;margin:0}}main{{max-width:1000px;margin:auto;padding:20px}}h1{{color:#40d9b0}}article,details{{background:#17273a;border:1px solid #304256;border-radius:14px;padding:16px;margin:12px 0}}textarea{{display:block;width:100%;min-height:270px;background:#0b1524;color:white;border:1px solid #587087;padding:12px;font:14px monospace;border-radius:8px}}button{{min-height:44px;padding:8px 18px;background:#40d9b0;border:0;border-radius:10px;color:#0b1524;font-weight:700;margin-top:8px}} .form-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:12px}}label{{display:grid;gap:5px;font-size:14px}}input,select{{width:100%;min-height:44px;background:#0b1524;color:white;border:1px solid #587087;border-radius:8px;padding:9px;font:inherit}} .feature-checks{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}}.feature-checks label{{display:flex;align-items:center;gap:8px}}.feature-checks input{{width:20px;min-height:20px;accent-color:#40d9b0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}summary{{cursor:pointer}}.notice{{color:#b2c1d2}}
    </style></head><body><main><h1>NextNearby. Command Admin</h1><p class="notice">Local test mode only. Synthetic data only. No real customer accounts, payments or ad publication. Do not expose this application online.</p><p role="status">{esc(message)}</p>{"".join(sections)}</main></body></html>"""

def handler(store,token,port):
    class Handler(BaseHTTPRequestHandler):
        def allowed(self):
            return self.headers.get("Host") in (f"127.0.0.1:{port}",f"localhost:{port}")
        def send_page(self,code=200,message=""):
            data=page(store,token,message).encode()
            self.send_response(code)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if not self.allowed() or self.path!="/":
                self.send_error(403)
                return
            self.send_page()
        def do_POST(self):
            if not self.allowed() or self.path!="/" or self.headers.get("Origin") not in (f"http://127.0.0.1:{port}",f"http://localhost:{port}"):
                self.send_error(403)
                return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=32768 or self.headers.get_content_type()!="application/x-www-form-urlencoded":
                    raise ValueError("Invalid request")
                fields=parse_qs(self.rfile.read(length).decode(),strict_parsing=True,max_num_fields=128,keep_blank_values=True)
                if not secrets.compare_digest(fields["token"][0],token):
                    self.send_error(403)
                    return
                kind=fields["kind"][0]
                expected=int(fields["version"][0])
                if kind=="pricing":
                    version=store.save_pricing(pricing_forms.parse(fields,store.config),expected)
                else:
                    raw=parse(kind,fields,expected)
                    version=store.save(kind,raw,expected)
                self.send_page(message=f"Test record saved, version {version}.")
            except (ValueError,KeyError,TypeError,OverflowError):
                self.send_page(400,"Record rejected. Check fields, dates, version and campaign conflicts.")
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database",required=True)
    p.add_argument("--port",type=int,default=8765)
    args=p.parse_args()
    if not 1024<=args.port<=65535:
        raise SystemExit("Invalid port")
    store=Store(args.database)
    server=HTTPServer(("127.0.0.1",args.port),handler(store,secrets.token_hex(32),args.port))
    print(f"Local test admin: http://127.0.0.1:{args.port}/",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
