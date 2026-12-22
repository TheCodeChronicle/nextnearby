"""Read production. Owner UI rendering uses intercepted public data only."""
import json
from pathlib import Path
from subprocess import check_output, Popen
import os
import secrets
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

PUBLIC = "https://nextnearby.onrender.com"
OWNER = "https://nextnearby-traffic.onrender.com"
ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with urlopen(PUBLIC + path, timeout=45) as response:
        assert response.geturl() == PUBLIC + path
        return json.load(response)


def check_rows():
    rows = read("/search/projects.json")
    expected = json.loads((ROOT / "docs/search/projects.json").read_text())
    assert rows == expected, "Production search and checked-out publication differ"
    health = read("/source-health/status.json")
    assert health == json.loads((ROOT / "docs/source-health/status.json").read_text()), "Source report mismatch"
    print("Verified deployed source counts", health["counts"])
    months = read("/search/milestones.json")["months"]
    disputed = [r for r in rows if r.get("date_conflict")]
    for row in disputed:
        assert row["date_conflict_pairs"] and not months[row["id"]]
    for row in rows:
        if row.get("date_evidence") and row["name"] == "Ashburn":
            assert months[row["id"]]["proposed"] == "2024-06"
            assert months[row["id"]]["approved"] == "2025-10"
        if row["name"] in {"Miami Blvd Multifamily-Amendment", "Yates Store Road Subdivision Sketch Plan",
                            "The Nest Townhomes"} and row["town"] in {"Durham", "Cary", "Holly Springs"}:
            assert row["group"] == "homes", row["name"]
    print("Release match", len(rows), "projects,", len(disputed), "disputed timelines excluded")
    return disputed


def check_browser(browser, width, disputed, health, local, key):
    ctx = browser.new_context(viewport={"width":width,"height":850}, service_workers="block")
    page = ctx.new_page()
    page.set_default_timeout(15000)
    page.set_default_navigation_timeout(45000)
    # Playwright routing disables the browser HTTP cache. Reuse static resources
    # within this viewport only. Always fetch documents and JSON from production.
    assets = {}
    blocked_events = []
    def allow_reads(route):
        r = route.request
        if r.method=="POST" and r.url==OWNER+"/event":
            blocked_events.append(r.post_data_json)
            return route.abort()
        if r.method == "GET" and r.url.startswith(PUBLIC+"/"):
            if r.resource_type in ("script", "stylesheet", "font", "image"):
                if r.url not in assets:
                    response = route.fetch(max_redirects=0, timeout=30000)
                    if response.status != 200:
                        return route.fulfill(response=response)
                    assets[r.url] = response
                return route.fulfill(response=assets[r.url])
            return route.continue_()
        if r.method == "GET" and r.url == OWNER+"/dashboard.html":
            return route.continue_()
        if r.method=="POST" and r.url in [OWNER+p for p in ("/auth/legacy","/auth/logout","/auth/touch","/report","/security-health")]:
            headers={k:v for k,v in r.all_headers().items() if k in ("content-type","authorization","cookie")}
            headers["origin"]=OWNER
            result=ctx.request.post(local+r.url[len(OWNER):],headers=headers,data=r.post_data_buffer,max_redirects=0)
            return route.fulfill(response=result)
        if r.method == "POST" and r.url == OWNER+"/data-health":
            return route.fulfill(json=health)
        return route.abort()
    page.route("**/*",allow_reads)
    assert page.goto(PUBLIC+"/",wait_until="domcontentloaded").ok
    # The homepage has a complete crawlable directory, but only populated counties appear in its browsing grid.
    sections=page.locator(".region-county[data-has-results]")
    assert sections.count()>0
    hidden=page.locator('.region-county[data-has-results="0"]')
    active=page.locator('.region-county[data-has-results="1"]')
    assert active.count()>0 and hidden.count()>0
    assert page.locator('.region-county[data-has-results="0"]:visible').count()==0
    page.locator("#town-search").fill("Madison County")
    assert page.locator(".region-county:visible").count()==0
    page.locator("#town-search").fill("")
    expand=page.locator(".area-show-counties")
    if expand.is_visible():
        expand.click()
    assert page.locator(".region-county:visible").count()==active.count()
    assert page.locator('.region-county[data-has-results="0"]:visible').count()==0
    page.locator("#town-search").fill("Wake County")
    assert page.locator(".region-county:visible").count()==1
    assert "Wake County" in page.locator(".region-county:visible h2").inner_text()
    page.locator("#town-search").fill("")
    print("Verified county navigation",active.count(),"eligible;",hidden.count(),"hidden at",width)
    page.locator("#community-activity").wait_for(state="attached")
    page.wait_for_function("document.querySelector('#community-status').textContent.includes('recorded updates')")
    if not page.locator("#community-activity").is_visible():
        page.locator("details.mobile-home-panel:has(#community-feed) > summary").click()
    page.locator("#community-activity").select_option("stage")
    page.evaluate("localStorage.setItem('nn-analytics-v1','0')")
    blocked_events.clear()
    assert page.goto(PUBLIC+"/radar/",wait_until="load").ok
    assert page.evaluate("window.nnTrafficActive === true")
    assert not blocked_events, "Opted-out radar visit attempted to send data"
    page.evaluate("localStorage.removeItem('nn-analytics-v1')")
    with page.expect_request(lambda req: req.url==OWNER+"/event" and req.method=="POST") as attempted:
        assert page.reload(wait_until="load").ok
    assert attempted.value.post_data_json=={"event":"view","page":"radar","aggregate":1}
    assert page.locator("article[data-group]").count()==len(set(page.locator("article[data-group] h2 a").evaluate_all("nodes=>nodes.map(n=>n.href)")))
    banner=page.locator(".nn-cookie-banner")
    assert banner.is_visible()
    assert banner.evaluate("el=>getComputedStyle(el).position")== "fixed"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator(".nn-analytics-choice").count()==0
    with page.expect_request(lambda req: req.url==OWNER+"/event" and req.method=="POST" and req.post_data_json.get("event")=="view" and req.post_data_json.get("consent")==1) as accepted:
        banner.get_by_role("button",name="Accept all").click()
    assert accepted.value.post_data_json.get("afterBasic")==1
    assert banner.count()==0
    assert page.reload(wait_until="load").ok
    assert banner.count()==0
    page.evaluate("localStorage.removeItem('nn-analytics-v1')")
    assert page.reload(wait_until="load").ok
    banner.get_by_role("button",name="Manage preferences").click()
    assert banner.get_by_role("heading",name="Privacy preferences").is_visible()
    assert page.url==PUBLIC+"/radar/"
    assert not banner.get_by_role("checkbox").is_checked()
    banner.get_by_role("button",name="Save preferences").click()
    assert banner.count()==0
    blocked_events.clear()
    assert page.reload(wait_until="load").ok
    assert not blocked_events
    assert banner.count()==0
    preferences = page.locator('a[href$="/privacy/#preferences"],a[href$="privacy/#preferences"]').first
    assert preferences.count(), "Persistent privacy preferences link missing"
    preferences.click()
    assert page.url==PUBLIC+"/radar/"
    assert banner.get_by_role("heading",name="Privacy preferences").is_visible()
    banner.get_by_role("button",name="Back").click()
    banner.get_by_role("button",name="Essential only").click()
    assert banner.count()==0
    sample=read("/discovery-sample.json")
    assert "radar" in sample["hubs"] and "centers" in sample["hubs"]
    assert sample["center"] and all(s.startswith("centers/") for s in sample["center"])
    print("Verified first opt-in view and public inspection rotation inputs",width)
    print("Verified deployed radar opt-out and intercepted minimal request at",width)
    page.locator("#radar-type").select_option("business")
    assert page.locator("article[data-place]:visible:not([data-group='business'])").count()==0
    assert page.locator("link[rel=canonical]").get_attribute("href")==PUBLIC+"/radar/"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.goto(PUBLIC+"/centers/",wait_until="domcontentloaded").ok
    links = page.locator("main li a[href^='/centers/']").evaluate_all("nodes=>nodes.map(n=>n.href)")
    assert links and len(set(links))==len(links)
    registry = read("/business-verification/registry.json")["businesses"]
    expected = sorted(r["id"] for r in registry if r.get("center"))
    seen = []
    for url in links:
        assert url.startswith(PUBLIC+"/centers/") and page.goto(url,wait_until="domcontentloaded").ok
        assert page.locator('link[rel="canonical"]').get_attribute('href') == url
        cards = page.locator(".nn-card[data-nn-id]")
        seen.extend(cards.evaluate_all("nodes=>nodes.map(n=>n.dataset.nnId)"))
        cards.first.locator("summary").click()
        assert cards.first.locator(".nn-facts").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), url
    assert sorted(seen)==expected, "Center memberships differ from public evidence"
    print("Verified center layouts and details", len(links), len(seen), width)
    for item in health["quality"]["findings"]:
        if item["kind"] != "tenant_evidence_checked":
            continue
        assert page.goto(PUBLIC+"/businesses/"+item["ids"][0]+"/",wait_until="domcontentloaded").ok
        panel = page.locator(".nn-evidence").first
        assert "Business confirmed" in panel.inner_text()
        if len(item["sources"]) == 3:
            assert panel.locator("a").get_attribute("href") == item["sources"][1]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for r in disputed:
        page.goto(PUBLIC+"/search/#project="+r["id"])
        panel = page.locator("#project-panel[open]")
        page.wait_for_function("name => document.querySelector('#project-panel[open] #project-heading')?.textContent === name", arg=r["name"])
        detail = panel.inner_text()
        for pair in r["date_conflict_pairs"]:
            assert pair["earlier_date"] in detail and pair["later_date"] in detail
        assert panel.evaluate("e=>e.scrollWidth<=e.clientWidth")
    # Use a public project point as a simulated fix, never a visitor's location.
    ctx.set_geolocation({"latitude":35.626735, "longitude":-78.506819, "accuracy":20})
    ctx.grant_permissions(["geolocation"],origin=PUBLIC)
    page.goto(PUBLIC+"/nearby/",wait_until="domcontentloaded")
    kind = page.locator("#kind")
    page.locator("#kind option[value='type:restaurants']").wait_for(state="attached")
    assert not page.locator("#list article").count() and page.locator("#radius").is_disabled()
    assert kind.locator("optgroup option").count() == 12
    page.locator("#place").select_option("clayton")
    kind.select_option("type:restaurants")
    cards = page.locator("#list article")
    assert cards.count() and all("Restaurants" in s for s in cards.all_inner_texts())
    assert page.locator("#radius").is_disabled()
    calls = []
    page.on("request", lambda req: calls.append(req.url + (req.post_data or "")))
    page.locator("#locate").click()
    page.locator("#radius").select_option(label="1 mile")
    page.locator("#list article").first.wait_for()
    assert cards.count() and all("Restaurants" in s and " mi" in s for s in cards.all_inner_texts())
    assert "Case " in cards.first.inner_text() or "Case " in page.locator("#list").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#clear").click()
    assert not cards.count() and page.locator("#radius").is_disabled()
    assert not any("35.626735" in url or "78.506819" in url for url in calls)
    print("Verified nearby category selector, town, simulated position and clear at", width)
    # Deployment may still be switching revisions when CI starts. Require the new HTML.
    response = page.goto(OWNER+"/dashboard.html")
    for _ in range(12):
        if page.locator("#trafficWrites").count():break
        page.wait_for_timeout(5000)
        response=page.reload() 
    assert page.locator("#workspaceNav").count()==1,"Expected workspace release is not yet deployed"
    assert response.ok and response.headers.get("x-frame-options") == "DENY"
    assert "no-store" in response.headers.get("cache-control","")
    assert page.locator("#ownerEmail").is_visible() and not page.locator("#dataHealthPanel").is_visible()
    # The deployed HTML and CSP run with a fresh profile and isolated backend.
    assert page.locator("#ownerPassword").get_attribute("autocomplete")=="current-password"
    assert page.locator("#ownerEmail").get_attribute("autocomplete")=="username"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#legacyLogin summary").click()
    page.locator("#secret").fill(key)
    page.locator("#legacyForm button").click()
    page.locator("#workspaceNav").wait_for()
    assert "Basic page counts are off" in page.locator("#trafficPolicy").text_content()
    page.locator("#workspaceSelect").select_option("business")
    page.locator("#office").wait_for()
    page.locator("#workspaceSelect").select_option("quality")
    page.locator("#qualityReview select").wait_for()
    assert not page.locator("#secret").input_value()
    assert "confirmed writes" in page.locator("#trafficWrites").text_content()
    if health["counts"]["source_error"]:
        assert str(health["counts"]["source_error"])+" failed" in page.locator("#sourceWarning").text_content()
    page.locator("#releaseLedger summary").click()
    assert "NN-STABILITY-07" in page.locator("#releaseLedger").inner_text()
    page.locator("#releaseLedger summary").click()
    page.locator("#sourceAudit summary").click()
    assert sum(len(item["names"]) for item in health["audit"]) == sum(health["counts"][k] for k in ("source_error","not_connected"))
    for item in health["audit"]:
        assert ", ".join(item["names"]) in page.locator("#sourceAudit").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if health["quality"]["counts"].get("tenant_evidence_checked"):
        page.locator("#qualityReview select").select_option("tenant_evidence_checked")
        for entry in health["quality"]["findings"]:
            if entry["kind"]=="tenant_evidence_checked":
                assert entry["detail"] in page.locator("#qualityReview").text_content()
    if health["quality"]["counts"].get("linked_status_review"):
        page.locator("#qualityReview select").select_option("linked_status_review")
    for entry in health["quality"]["findings"]:
        if entry["kind"]=="linked_status_review":
            assert entry["detail"] in page.locator("#qualityReview").text_content()
    if disputed:
        page.locator("#qualityReview select").select_option("project_date_conflict")
        cards = page.locator("#qualityReview article")
        assert cards.count() == len(disputed)
        for r in disputed:
            article = cards.filter(has_text=r["name"]).first.inner_text()
            for pair in r["date_conflict_pairs"]:
                assert pair["earlier_date"] in article and pair["later_date"] in article
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("Verified public dialogs and intercepted dashboard rendering at", width)
    page.locator("#lock").click()
    page.locator("#ownerEmail").wait_for()
    assert not page.locator("#office").is_visible()
    ctx.close()


if __name__ == "__main__":
    disputed = check_rows()
    health = json.loads(check_output(["node","--input-type=module","-e",
        "import {loadDataHealth} from './traffic/data-health.mjs';console.log(JSON.stringify(await loadDataHealth()))"],cwd=ROOT))
    print("Public review counts", health["quality"]["counts"])
    local = "http://127.0.0.1:19378"
    key = secrets.token_hex(32)
    proc = Popen(["node","traffic/server.mjs"], cwd=ROOT,
                 env={"PATH":os.environ["PATH"],"PORT":"19378","REPORT_KEY":key})
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            api = p.request.new_context()
            assert proc.poll() is None
            assert api.post(local+"/report").status == 401
            # Production boundary checks run outside the intercepted browser.
            # Do not submit a login, send a recovery message or use owner data.
            for path in ("/auth/login","/auth/verify","/auth/recover","/auth/reset","/auth/legacy"):
                response=api.get(OWNER+path,max_redirects=0)
                assert response.status==403 and "no-store" in response.headers.get("cache-control",""),path
                assert "__Host-nn-owner=" not in response.headers.get("set-cookie",""),path
            for path in ("/auth/touch","/auth/logout","/report","/vault","/google/status"):
                response=api.post(OWNER+path,headers={"Origin":OWNER},data={},max_redirects=0)
                assert response.status==401 and "no-store" in response.headers.get("cache-control",""),path
                assert "__Host-nn-owner=" not in response.headers.get("set-cookie",""),path
            print("Verified public authentication boundaries and anonymous rejection on Render")
            for width in (390, 1440):
                check_browser(browser, width, disputed, health, local, key)
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=10)


