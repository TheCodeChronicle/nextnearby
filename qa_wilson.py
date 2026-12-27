"""Test Wilson discovery and local-only saves against a built public site."""
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip("/")
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for width in (320, 375, 390, 430, 768, 1280, 1440):
        p = browser.new_page(viewport={"width": width, "height": 880})
        p.set_default_timeout(6500)
        p.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") and r.request.method=="GET" and "/traffic.js" not in r.request.url else r.abort())
        errors = []
        p.on("pageerror",lambda err:errors.append(str(err)))
        theme = "dark" if width in (375,430,1280) else "light"
        p.add_init_script(f"localStorage.setItem('nextnearby-theme','{theme}')")
        p.goto(base+"/county-leads/wilson/")
        assert p.locator("[data-lead]:visible").count()==42
        for lang in ("en","es"):
            p.locator(f".nn-languages button[lang={lang}]").click()
            assert p.locator("html").get_attribute("lang")==lang
            assert p.locator("html").get_attribute("data-nn-appearance")==theme
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),width
            assert p.locator("[data-lead] strong:visible").count()==42
        p.locator("#lead-query").fill("bombeo")
        assert p.locator("[data-lead]:visible").count()==1
        p.locator("#place").select_option("Lucama")
        p.locator("#group").select_option("infrastructure")
        p.locator("#stage").select_option("Approved")
        p.locator("[data-lead]:visible button").click()
        p.locator(".nn-languages button[lang=en]").click()
        assert p.locator("#lead-query").input_value()=="bombeo"
        assert p.locator("#place").input_value()=="Lucama"
        assert p.locator("#stage").input_value()=="Approved"
        assert p.locator("[data-lead]:visible").count()==1
        p.goto(base+"/saved/")
        p.locator('a[href*="county-leads/wilson/?saved=1"]').first.click()
        p.wait_for_load_state()
        assert p.locator("[data-lead]:visible").count()==1
        p.goto(base+"/search/?q=Whataburger")
        p.locator("#wilson-results a").click()
        p.wait_for_load_state()
        assert p.locator("#lead-query").input_value()=="Whataburger"
        assert p.locator("[data-lead]:visible").count()==1
        p.goto(base+"/es/counties/wilson/")
        p.locator('a[href="/es/county-leads/wilson/"]').first.click()
        p.wait_for_load_state()
        assert "verificar" in p.locator("h1").inner_text()
        p.goto(base+'/es/counties/wilson/')
        p.locator('#nc-lucama a[href*="place=Lucama"]').click()
        p.wait_for_load_state()
        assert p.locator('#place').input_value()=='Lucama'
        assert p.locator('[data-lead]:visible').count()==1
        assert not errors,errors
        print(width,theme,"passed",flush=True)
        p.close()
    browser.close()
