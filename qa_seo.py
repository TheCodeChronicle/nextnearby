"""Check the shipped owner UI at phone widths with synthetic data only."""
import os
import shutil
import ssl
import tempfile
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
key = secrets.token_hex(32)
host = f"https://127.0.0.1:{port}"
fixture_password = secrets.token_hex(20)
# Exercise secure cookies on the browser network stack. Only the temporary
# copy knows the synthetic identity, local TLS certificate and fake upstream.
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)
subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
    "-subj","/CN=localhost","-addext","subjectAltName=IP:127.0.0.1",
    "-keyout","key.pem","-out","cert.pem"],cwd=root,check=True,stderr=subprocess.DEVNULL)
shutil.copytree("traffic",root/"traffic",ignore=shutil.ignore_patterns(".*","*.pem"))
module = root/"hosting-config.mjs"
shutil.copyfile("hosting-config.mjs",module)
module.write_text(module.read_text().replace("https://nextnearby-traffic.onrender.com",host))
app = root/"traffic"/"server.mjs"
fixture = """
const hash=x=>createHash('sha256').update(x).digest('hex');
const email='example@example.invalid';
let enrolled=false;
const user=()=>({id:'fixture', email, email_confirmed_at:'confirmed', factors:enrolled?
 [{id:'factor',factor_type:'totp',status:'verified'}]:[]});
const owner=ownerAuth({
 pin:hash('fixture:'+email),emailHash:hash(email),
 env:{...process.env,NN_SUPABASE_URL:'https://examplefixture.supabase.co',
      NN_SUPABASE_SECRET:'sb_secret_'+process.env.REPORT_KEY},
 async request(url,init){
  const path=url.split('/auth/v1/')[1],body=JSON.parse(init.body||'{}');
  const ok=x=>({ok:true,json:async()=>x});
  if(path==='admin/generate_link')return ok({...user(),hashed_token:'sample'});
  if((path==='verify'&&body.token_hash==='sample')||
     (path==='token?grant_type=password'&&body.password===process.env.FIXTURE))
    return ok({access_token:'first',user:user()});
  if(path==='user')return ok(user());
  if(path==='factors')return ok({id:'factor',totp:{secret:'sample'}});
  if(path==='factors/factor/challenge')return ok({id:'challenge'});
  if(path==='factors/factor/verify'&&body.code==='123456'&&body.challenge_id==='challenge'){
   enrolled=true;
   const claims={sub:'fixture',aal:'aal2',exp:Math.floor(Date.now()/1000)+3600};
   return ok({access_token:'a.'+Buffer.from(JSON.stringify(claims)).toString('base64url')+'.b'});
  }
  if(path.startsWith('logout'))return {ok:true,status:204};
  return {ok:false};
 }
});
"""
app.write_text(app.read_text().replace("const owner=ownerAuth();",fixture)
    .replace("node:http'","node:https'").replace("0.0.0.0","127.0.0.1")
    .replace("http.createServer({","http.createServer({key:readFileSync('key.pem'),cert:readFileSync('cert.pem'),"))
server = subprocess.Popen(["node", "traffic/server.mjs"], cwd=root, env={
    "PATH": os.environ["PATH"], "PORT": str(port), "REPORT_KEY": key,"FIXTURE":fixture_password})
try:
    for _ in range(100):
        try:
            with urlopen(host + "/health", timeout=1,context=ssl.create_default_context(cafile=str(root/"cert.pem"))):
                break
        except OSError:
            time.sleep(.05)
    with sync_playwright() as pw:
        browser = getattr(pw, sys.argv[1]).launch(executable_path=os.getenv("CHROMIUM_PATH") if sys.argv[1]=="chromium" else None)
        page = browser.new_page(ignore_https_errors=True)
        errors = []
        page.on("response",lambda r: print(r.url.split("?")[0].split("/")[-1],r.status) if "/auth/" in r.url or r.url.endswith("/report") else None)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.route("**/seo-health", lambda route: route.fulfill(json={
            "built":"2026-12-19T00:00:00Z","total":0,"generated":0,
            "issues":[],"duplicateTitles":[]}))
        page.route("**/google/status", lambda route: route.fulfill(json={
            "configured":True, "connected":True, "property":"synthetic"}))
        page.route("**/google/report", lambda route: route.fulfill(json={"report":{
            "start":"2026-06-23","end":"2026-12-19","updated":"2026-12-20T00:00:00Z",
            "dates":[{"name":"2026-12-18","clicks":0,"impressions":3,"position":2}],
            "pages":[],"queries":[],"failures":{}}}))
        page.goto(host + "/dashboard.html")
        for width in (320,390,1440):
            page.set_viewport_size({"width":width,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.set_viewport_size({"width":390,"height":844})
        page.locator("#ownerEmail").fill("example@example.invalid")
        page.locator("#ownerPassword").fill("wrong")
        page.locator("#login button[type=submit]").click()
        page.get_by_text("Unable to sign in",exact=False).wait_for(timeout=5000)
        assert page.locator("#office").is_hidden()
        page.locator("#ownerPassword").fill(fixture_password)
        page.locator("#login button[type=submit]").click()
        page.locator("#enroll").wait_for()
        assert not page.locator("#ownerPassword").input_value()
        page.locator("#ownerCode").fill("111111")
        page.get_by_text("Code not accepted",exact=False).wait_for(timeout=5000)
        assert page.locator("#ownerCode").input_value()==""
        assert page.locator("#challenge button").first.is_enabled()
        assert page.locator("#office").is_hidden()
        page.locator("#ownerCode").fill("123456")
        page.locator("#workspaceNav").wait_for(timeout=10000)
        def open_workspace(name):
            tab=page.locator(f'[data-owner-tab="{name}"]')
            if not tab.is_visible():
                page.locator("#ownerMoreToggle").click()
            tab.click()
            assert tab.get_attribute("aria-current")=="page"
        def open_task(name):
            page.locator("#ownerTaskList button").filter(has=page.get_by_text(name, exact=True)).click()
            assert page.locator("#ownerTaskHeading").inner_text()==name
            assert page.locator("#ownerTaskList").is_hidden()
            assert page.locator("#ownerTaskHeading svg.owner-menu-icon").count()==1
            assert page.locator("#ownerReportNav").is_visible()
        open_workspace("traffic")
        open_task("Daily visitor activity")
        assert page.locator("#range").input_value()=="1"
        assert "No views recorded" in page.locator("#trafficDay").inner_text()
        # Simulated report only, including UTC midnight before the Eastern day ends.
        page.evaluate("""()=>show([['2026-12-20T04','view','home','entry',28,'unknown','','unknown']],
            'Example',{}, {checkedAt:'2026-12-21T00:38:00Z',persistence:'durable'})""")
        assert page.locator("#from").input_value()=="2026-12-20"
        assert page.locator("#cards article").count()==0
        assert "2026-12-19" in page.locator("#trafficLatest").inner_text()
        page.locator("#viewYesterday").click()
        assert page.locator("#cards article").filter(has=page.get_by_text("Page views",exact=True)).locator("strong").inner_text()=="28"
        for width in (320,390,1440):
            page.set_viewport_size({"width":width,"height":844})
            assert page.evaluate("""()=>Array.from(document.querySelectorAll('#charts .row')).every(r=>
                r.querySelector('i').getBoundingClientRect().top>=r.querySelector('span').getBoundingClientRect().bottom
                && r.scrollWidth<=r.clientWidth+1)""")
        page.locator("#ownerTaskBack").click()
        open_task("Daily visitor activity")
        page.locator("#viewToday").click()
        page.evaluate("""()=>show([['2026-12-20T05','view','home','entry',2,'small','','unknown'],
            ['2026-12-21T00','view','home','entry',1,'small','','unknown']],
            'Example',{}, {checkedAt:'2026-12-21T00:38:00Z',persistence:'durable'})""")
        assert page.locator("#cards article").filter(has=page.get_by_text("Page views",exact=True)).locator("strong").inner_text()=="3"
        page.set_viewport_size({"width":390,"height":844})
        print("PASS Eastern today, yesterday, missing data and chart contrast layout")
        assert not page.locator("#manualSetup").text_content()
        assert page.evaluate("!Object.keys(localStorage).some(k=>localStorage[k].includes(token))")
        assert page.locator("#lock").is_hidden()
        page.locator("#ownerActionsMenu > summary").click()
        assert page.locator("#lock").is_visible()
        page.locator("#lock").click()
        page.locator("#ownerEmail").wait_for()
        page.locator("#forgot").click()
        page.locator("#recoverEmail").fill("example@example.invalid")
        page.locator("#recoverKey").fill(key)
        page.locator("#recover button").click()
        page.locator("#ownerCode").fill("123456")
        page.locator("#newPassword").fill(fixture_password)
        page.locator("#repeatPassword").fill(fixture_password)
        page.locator("#resetPassword button").click()
        page.get_by_text("Password changed",exact=False).wait_for()
        assert page.locator("#workspaceNav").is_hidden()
        print("PASS synthetic login, verification, reset and lock screens")
        page.locator("#legacyLogin summary").click()
        page.locator("#secret").fill(key)
        page.locator("#legacyForm button").click()
        page.locator("#workspaceNav").wait_for(timeout=15000)
        open_workspace("seo")
        open_task("Google search performance")
        page.locator(".searchBars button").wait_for(timeout=10000)
        page.locator("#searchRange").select_option("7")
        assert page.locator("#seoFrom").input_value() == "2026-12-13"
        page.locator("#searchMetric").select_option("impressions")
        assert "Peak 3" in page.locator("#googleTrend").inner_text()
        for width in [320,375,390,430,768,874,900,901,1280]:
            page.set_viewport_size({"width":width,"height":800})
            open_workspace("seo")
            open_task("Ways to attract more visitors")
            daily=page.locator('#seoTables .googleTable[data-kind="dates"]')
            assert daily.locator("th").first.inner_text()=="Date"
            assert daily.locator("td").first.evaluate("e=>getComputedStyle(e).whiteSpace==='nowrap'")
            if width<=900:
                assert daily.is_hidden()
                mobile=page.locator("#seoTables .seoMobileCards").first
                assert mobile.is_visible()
                assert mobile.locator(".seoMobileMetrics").first.locator("b").count()==4
                assert mobile.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
            else:
                assert daily.is_visible()
                assert daily.locator("td").first.evaluate("e=>e.clientWidth>=e.scrollWidth")
            assert daily.evaluate("e=>e.getBoundingClientRect().right<=innerWidth+1")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            for workspace,left,right in [("seo","seoFrom","seoTo"),("traffic","from","to"),("business","begins","until")]:
                open_workspace(workspace)
                open_task({"seo":"Google search performance","traffic":"Daily visitor activity","business":"Sponsors"}[workspace])
                a,b = [page.locator("#"+i).bounding_box() for i in [left,right]]
                assert a and b
                assert all(v["x"] >= -1 and v["x"]+v["width"]<=width+1 for v in [a,b]), (width,left,a,b)
                assert a["x"]+a["width"]<=b["x"]+1 or a["y"]+a["height"]<=b["y"]+1, (width,left,a,b)
        assert not errors, errors
        browser.close()
        print("PASS SEO chart controls and phone date fields")
finally:
    server.terminate()
    server.wait(timeout=5)
    tmp.cleanup()


