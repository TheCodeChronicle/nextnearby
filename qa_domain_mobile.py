"""Run on a production-domain build. All network responses are local fixtures."""
import json, os, sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

root=Path(sys.argv[1]).resolve()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    for width,language,theme in [(320,"es","dark"),(390,"en","light"),(412,"es","light"),(768,"en","dark"),(1440,"en","light")]:
        page=browser.new_page(viewport={"width":width,"height":844},color_scheme=theme)
        page.set_default_timeout(5000)
        events=[]
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        host="www.explorenextnearby.com" if width==390 else "explorenextnearby.com"
        def respond(route):
            req=route.request
            u=urlparse(req.url)
            if req.resource_type in ('image','font','media'):
                return route.abort()
            if u.path=="/event":
                events.append((u.hostname,json.loads(req.post_data)))
                return route.fulfill(status=204)
            file=(root/u.path.strip("/")).resolve()
            if file.is_dir():
                file=file/"index.html"
            if u.hostname==host and root in file.parents and file.is_file():
                return route.fulfill(path=file)
            route.abort()
        page.route("**/*",respond)
        if language=="es":
            page.add_init_script("localStorage.setItem('nextnearby-language','es')")
        page.goto("https://"+host+"/?q=private")
        page.locator("#nn-links a").first.wait_for()
        print(width,page.evaluate("document.documentElement.lang"),page.locator("header").first.bounding_box(),errors,flush=True)
        assert page.evaluate('document.documentElement.lang')==language
        assert not errors
        if width<=700:
            assert page.locator("header").first.bounding_box()["height"]<=112
        assert page.locator("#nn-links #nn-account-preview").count()==1
        assert page.evaluate("""()=>{const a=document.querySelector('#nn-links').getBoundingClientRect(),b=document.querySelector('#nn-lead').getBoundingClientRect();
          return (a.bottom<=b.top||a.top>=b.bottom||a.right<=b.left||a.left>=b.right)&&document.documentElement.scrollWidth<=innerWidth+1}""")
        assert page.locator(".nn-home-nav").is_hidden()
        assert not events
        page.locator(".nn-cookie-manage").click()
        page.locator(".nn-cookie-banner button").filter(has_text="Reject all" if language=="en" else "Rechazar todo").click()
        page.reload()
        assert not events and not page.locator(".nn-cookie-banner").count()
        page.evaluate("localStorage.removeItem('nn-analytics-v1')")
        page.reload()
        with page.expect_request("**/event"):
            page.locator(".nn-cookie-actions button").first.click()
        page.wait_for_function("()=>localStorage.getItem('nn-analytics-v1')>0")
        assert len([e for h,e in events if e["event"]=="view"])==1,events
        assert all(h=="early-olivedrab-koala-24.hostingersite.com" for h,e in events)
        assert "private" not in str(events)
        page.close()
    browser.close()
