"""Check the shipped owner UI at phone widths with synthetic data only."""
import os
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
base = f"http://127.0.0.1:{port}"
server = subprocess.Popen(["node", "traffic/server.mjs"], env={
    "PATH": os.environ["PATH"], "PORT": str(port), "REPORT_KEY": key})
try:
    for _ in range(100):
        try:
            with urlopen(base + "/health", timeout=1):
                break
        except OSError:
            time.sleep(.05)
    with sync_playwright() as pw:
        browser = getattr(pw, sys.argv[1]).launch()
        page = browser.new_page()
        errors = []
        # Browser sees a secure origin. All traffic stays on loopback.
        host="https://nextnearby-traffic.onrender.com"
        def local_route(route):
            req=route.request
            if not req.url.startswith(host+"/"):
                return route.abort()
            path=req.url[len(host):]
            if path not in ["/dashboard.html","/auth/legacy","/auth/logout","/auth/touch","/report","/security-health"]:
                return route.fulfill(status=503)
            incoming=req.all_headers()
            headers={k:v for k,v in incoming.items() if k in ("content-type","authorization","cookie")}
            headers["origin"]=host
            resp=page.request.fetch(base+path,method=req.method,headers=headers,data=req.post_data_buffer,max_redirects=0)
            route.fulfill(response=resp)
        page.route("**/*",local_route)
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
        # Mock only the Supabase interaction screens. The session is created
        # through the real local recovery endpoint using a random fixture.
        fixture_password=secrets.token_hex(20)
        def screen(route):
            req=route.request
            path=req.url.split("/")[-1]
            body=req.post_data_json
            if path=="login":
                if body.get("password")!=fixture_password:
                    return route.fulfill(status=401,json={})
                return route.fulfill(json={"csrf":"sample","stage":"challenge","setup":{"secret":"EXAMPLE"}})
            if path=="recover":
                return route.fulfill(json={"csrf":"recovery","stage":"challenge"})
            if path=="reset":
                return route.fulfill(json={"stage":"changed"})
            if body.get("code")!="123456":
                return route.fulfill(status=401,json={})
            if req.headers.get("authorization")=="Bearer recovery":
                return route.fulfill(json={"stage":"reset","csrf":"reset"})
            resp=page.request.post(base+"/auth/legacy",headers={"Origin":host},data={"key":key})
            return route.fulfill(response=resp)
        for mode in ("login","recover","verify","reset"):
            page.route(host+"/auth/"+mode,screen)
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
        page.locator("#challenge button").click()
        page.get_by_text("Check your six-digit",exact=False).wait_for()
        assert page.locator("#office").is_hidden()
        page.locator("#ownerCode").fill("123456")
        page.locator("#challenge button").click()
        page.locator("#workspaceNav").wait_for(timeout=10000)
        assert not page.locator("#manualSetup").text_content()
        assert page.evaluate("!Object.keys(localStorage).some(k=>localStorage[k].includes(token))")
        page.locator("#lock").click()
        page.locator("#ownerEmail").wait_for()
        page.locator("#forgot").click()
        page.locator("#recoverEmail").fill("example@example.invalid")
        page.locator("#recoverKey").fill(key)
        page.locator("#recover button").click()
        page.locator("#ownerCode").fill("123456")
        page.locator("#challenge button").click()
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
        page.locator("#workspaceSelect").select_option("seo")
        page.locator(".searchBars button").wait_for(timeout=10000)
        page.locator("#searchRange").select_option("7")
        assert page.locator("#seoFrom").input_value() == "2026-12-13"
        page.locator("#searchMetric").select_option("impressions")
        assert "Peak 3" in page.locator("#googleTrend").inner_text()
        for width in [320,375,390,430,768,1280]:
            page.set_viewport_size({"width":width,"height":800})
            for workspace,left,right in [("seo","seoFrom","seoTo"),("traffic","from","to"),("business","begins","until")]:
                page.locator("#workspaceSelect").select_option(workspace)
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

