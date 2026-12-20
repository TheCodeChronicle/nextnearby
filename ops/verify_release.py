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
    def allow_reads(route):
        r = route.request
        if r.method == "GET" and r.url.startswith(PUBLIC+"/"):
            return route.continue_()
        if r.method == "GET" and r.url == OWNER+"/dashboard.html":
            return route.continue_()
        if r.method == "POST" and r.url == OWNER+"/report":
            # Forward only the generated test key to the isolated server.
            assert r.headers.get("authorization") == "Bearer " + key
            report = ctx.request.post(local+"/report",headers={"Authorization":"Bearer "+key})
            assert report.ok
            return route.fulfill(json=report.json())
        if r.method == "POST" and r.url == OWNER+"/security-health":
            result = ctx.request.post(local+"/security-health",headers={"Authorization":"Bearer "+key})
            return route.fulfill(json=result.json())
        if r.method == "POST" and r.url == OWNER+"/data-health":
            return route.fulfill(json=health)
        return route.abort()
    page.route("**/*",allow_reads)
    for r in disputed:
        page.goto(PUBLIC+"/search/#project="+r["id"])
        panel = page.locator("#project-panel[open]")
        page.wait_for_function("name => document.querySelector('#project-panel[open] #project-heading')?.textContent === name", arg=r["name"])
        detail = panel.inner_text()
        for pair in r["date_conflict_pairs"]:
            assert pair["earlier_date"] in detail and pair["later_date"] in detail
        assert panel.evaluate("e=>e.scrollWidth<=e.clientWidth")
    response = page.goto(OWNER+"/dashboard.html")
    assert response.ok and response.headers.get("x-frame-options") == "DENY"
    assert "no-store" in response.headers.get("cache-control","")
    assert page.locator("#secret").is_visible() and not page.locator("#dataHealthPanel").is_visible()
    # The deployed HTML and CSP run with a fresh profile and isolated backend.
    page.locator("#secret").fill(key)
    page.locator("#login button").click()
    page.locator("#office").wait_for()
    page.locator("#qualityReview select").wait_for()
    assert not page.locator("#secret").input_value()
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
    page.locator("#secret").wait_for()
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
            for width in (390, 1440):
                check_browser(browser, width, disputed, health, local, key)
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=10)
