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
        page.goto(base + "/dashboard.html")
        page.locator("#secret").fill(key)
        page.locator("#login button").click()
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
