"""Exercise the private loopback recovery form with disposable test users."""
from http.server import HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os
import base64
from privileged_mfa import code_at

from playwright.sync_api import sync_playwright
from command_admin import Directory, Store, handler


def check(browser, url, width):
    username = f"user-{width}"
    page = browser.new_page(viewport={"width": width, "height": 820})
    page.set_default_timeout(5000)
    page.goto(url)

    def login(password):
        page.get_by_label("Test username", exact=True).first.fill(username)
        page.get_by_label("Password", exact=True).first.fill(password)
        page.get_by_role("button", name="Sign in").click()
        page.get_by_text("Account security", exact=True).wait_for()

    login("synthetic-only")
    other=browser.new_page(viewport={"width":width,"height":820})
    other.set_default_timeout(5000)
    other.goto(url)
    other.get_by_label("Test username",exact=True).first.fill(username)
    other.get_by_label("Password",exact=True).first.fill("synthetic-only")
    other.get_by_role("button",name="Sign in").click()
    other.locator("#sessions summary").click()
    assert "Active sessions (2)" in other.locator("#sessions").inner_text()
    assert other.evaluate("document.body.scrollWidth")<=width
    other.get_by_role("button",name="End all other sessions").click()
    assert "Active sessions (1)" in other.locator("#sessions summary").inner_text()
    page.goto(url)
    assert page.get_by_role("button",name="Sign in").is_visible()
    other.close()
    login("synthetic-only")
    print("Remote logout passed",width)
    page.get_by_label("Offer code").fill("mobile")
    page.get_by_role("button",name="Check eligibility").click()
    assert "Eligible preview · Plus at $0.00" in page.locator("#offer-result").inner_text()
    page.get_by_text("Compare membership plans",exact=True).click()
    assert page.evaluate("document.body.scrollWidth") <= width
    print("Member preview passed",width)
    page.get_by_text("Account security", exact=True).click()
    page.get_by_label("Current password").last.fill("synthetic-only")
    page.get_by_role("button", name="Generate recovery code").click()
    code = page.get_by_role("status").inner_text().split()[-1]
    assert len(code) == 43
    assert page.evaluate("document.body.scrollWidth") <= width
    page.get_by_role("button", name="Sign out", exact=True).click()
    page.get_by_text("Use recovery code", exact=True).click()
    page.get_by_label("Test username", exact=True).last.fill(username)
    page.get_by_label("Recovery code", exact=True).fill(code)
    page.get_by_label("New test password", exact=True).fill("replacement-only")
    page.get_by_label("Repeat new password").fill("replacement-only")
    page.get_by_role("button", name="Reset password").click()
    assert "Password reset" in page.get_by_role("status").inner_text()
    login("replacement-only")
    page.close()
    print("Portal recovery passed", width)


if __name__ == "__main__":
    sizes = (320, 390, 1280)
    with TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), None) as server:
        store = Store(Path(tmp)/"synthetic.db")
        auth = Directory(store)
        auth.add("owner", "synthetic-owner", "owner")
        keys=[]
        auth.factors.clock=lambda:300
        def confirm(encoded):
            keys.append(base64.b32decode(encoded))
            return code_at(keys[0],10)
        auth.enroll("owner",confirm)
        auth.factors.clock=lambda:330
        for size in sizes:
            auth.add(f"user-{size}", "synthetic-only", "customer")
        from accounts import assign
        from datetime import date
        store.save("offer",dict(mode="test",enabled_live=False,code="MOBILE",kind="trial",
            plan="plus",benefit_days=7,start=date.today().isoformat(),duration_days=2,state="scheduled"),0)
        auth.add("partner","synthetic-partner","partner")
        store.save("campaign",dict(id="demo",package="town",scope="town",target="cary",
            sponsor="Example",headline="Original",description="Sample",url="https://example.com",
            start="2026-12-16",duration_days=31,state="draft",mode="test",publish=False),0)
        assign(store,"partner","owner",0,"explorer","",True,"demo",date.today())
        server.RequestHandlerClass = handler(store, auth, server.server_port)
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.getenv("NN_CHROMIUM"))
                owner=browser.new_page(viewport={"width":390,"height":820})
                owner.goto(f"http://127.0.0.1:{server.server_port}/")
                def sign_in(code):
                    owner.get_by_label("Test username",exact=True).first.fill("owner")
                    owner.get_by_label("Password",exact=True).first.fill("synthetic-owner")
                    owner.get_by_label("Authenticator code",exact=False).fill(code)
                    owner.get_by_role("button",name="Sign in").click()
                sign_in("")
                assert "unavailable" in owner.get_by_role("status").inner_text()
                sign_in(code_at(keys[0],11))
                assert "Command Center" in owner.locator("h1").inner_text()
                partner=browser.new_page(viewport={"width":320,"height":820})
                partner.set_default_timeout(5000)
                owner.set_default_timeout(5000)
                def partner_login():
                    partner.goto(f"http://127.0.0.1:{server.server_port}/")
                    partner.get_by_label("Test username",exact=True).first.fill("partner")
                    partner.get_by_label("Password",exact=True).first.fill("synthetic-partner")
                    partner.get_by_role("button",name="Sign in").click()
                partner_login()
                partner.get_by_label("Headline").fill("Revised headline")
                partner.get_by_role("button",name="Submit for owner review").click()
                assert "pending" in partner.locator("main").inner_text()
                owner.goto(f"http://127.0.0.1:{server.server_port}/")
                owner.get_by_label("Feedback").fill("Looks good")
                owner.get_by_role("button",name="Apply test copy").click()
                partner.goto(f"http://127.0.0.1:{server.server_port}/")
                assert "Revised headline" in partner.locator("article").last.inner_text()
                assert "Looks good" in partner.locator("main").inner_text()
                assert partner.evaluate("document.body.scrollWidth")<=320
                assert store.list("campaign")[0]["record"]["publish"] is False
                owner.get_by_label("Username, campaign or offer").fill("partner")
                owner.get_by_role("button",name="Find accounts").click()
                owner.wait_for_selector("#members article")
                assert owner.locator("#members article").count()==1
                owner.locator("#members select[name=plan]").select_option("plus")
                owner.get_by_role("button",name="Save membership").click()
                assert "Plus" in owner.locator("#members article").inner_text()
                assert owner.locator("#members article").count()==1
                owner.locator("#members article summary").click()
                assert "plan: explorer" in owner.locator("#members article").inner_text()
                assert owner.evaluate("document.body.scrollWidth")<=390
                print("Owner directory passed")
                partner.close()
                print("Partner proposal and owner review passed")
                owner.get_by_role("button",name="View audit timeline").click()
                owner.get_by_label("Account or record ID").fill("partner")
                owner.get_by_label("Event type").select_option("proposal")
                owner.get_by_role("button",name="Filter history").click()
                assert "2 matching events" in owner.locator("#audit").inner_text()
                owner.locator("#audit summary").first.click()
                assert "approved" in owner.locator("#audit").inner_text()
                assert owner.evaluate("document.body.scrollWidth")<=390
                print("Owner timeline passed")
                owner.close()
                print("Privileged MFA passed")
                for size in sizes:
                    check(browser, f"http://127.0.0.1:{server.server_port}/", size)
                browser.close()
        finally:
            server.shutdown()
