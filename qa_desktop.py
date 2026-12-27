"""Verify desktop layout after rebuilding generated public pages."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import threading
import sys
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

root=Path(__file__).resolve().parent/"docs"
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
try:
    with sync_playwright() as p:
        browser=getattr(p,sys.argv[1]).launch()
        for width in (390,1099,1100,1440,1920):
            for theme in ("light","dark"):
                page=browser.new_page(viewport={"width":width,"height":900},color_scheme=theme)
                page.add_init_script(f"localStorage.setItem('nextnearby-theme', '{theme}')")
                # Exercise layout without relying on third-party tile/CDN availability.
                page.route("**/*",lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                for path,selector,left,right in [
                    ("/","main:has(>.business-preview)",".business-preview",".business-discovery"),
                    ("/search/",".desktop-search-workspace",".desktop-search-filters",".desktop-search-results"),
                    ("/map/",".desktop-map-workspace","#development-map",".desktop-map-results")]:
                    page.goto(base+path)
                    if path=="/map/":
                        # The no-CDN fallback hides the map; expose its layout box
                        # solely for geometry checks, without initiating network calls.
                        page.locator("#development-map").evaluate("e=>{e.hidden=false;e.style.display='block'}")
                    assert page.locator(selector).count()==1,(path,"missing generated workspace")
                    nav=page.locator(".bottom-nav").bounding_box()
                    assert nav and (nav["y"]<2 if width>=1100 else nav["y"]+nav["height"]>=899),(path,width,nav)
                    if path=="/" and width<700:
                        page.locator(".mobile-home-panel:has(.business-discovery)>summary").click()
                    a,b=[page.locator(s).bounding_box() for s in (left,right)]
                    assert a and b,(path,width)
                    if width>=1100:
                        assert a["x"]+a["width"]<=b["x"]+1,(path,width,a,b)
                    else:
                        assert a["y"]+a["height"]<=b["y"]+1,(path,width,a,b)
                    assert page.evaluate("document.documentElement.scrollWidth")<=width+1,(path,width,theme)
                for path,nav_selector,grid_selector in [
                    ("/fuquay-varina/",".town-bottom","#businesses .grid"),
                    ("/business-verification/",".bottom-nav","#directory")]:
                    page.goto(base+path)
                    nav=page.locator(nav_selector).bounding_box()
                    assert nav and (nav["y"]<2 if width>=1100 else nav["y"]+nav["height"]>=899),(path,width,nav)
                    if path=="/fuquay-varina/" and width<700:
                        assert page.locator(".nn-town-section:has(#businesses)").evaluate("e=>e.open")
                        agenda=page.locator(".nn-town-section:has(#agendas)")
                        assert not agenda.evaluate("e=>e.open")
                        page.locator('header .nav a[href="#agendas"]').click()
                        assert agenda.evaluate("e=>e.open")
                    if width>=1100:
                        cols=page.locator(grid_selector).evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")
                        assert cols==3,(path,width,cols)
                    assert page.evaluate("document.documentElement.scrollWidth")<=width+1,(path,width,theme)
                for path,selector,expected in [
                    ("/counties/","main>.grid",4),
                    ("/regions/","main>.grid",3)]:
                    page.goto(base+path)
                    if width>=1100:
                        cols=page.locator(selector).evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")
                        assert cols==expected,(path,width,cols)
                    assert page.evaluate("document.documentElement.scrollWidth")<=width+1,(path,width,theme)
                response=page.goto(base+"/advertise/",wait_until="domcontentloaded")
                assert response and response.ok and page.url==base+"/advertise/",(width,theme,page.url)
                page.locator("#partner-options .partner-plans article").first.wait_for(state="visible")
                assert page.locator("#partner-options .partner-plans article").count()==5
                assert page.locator("#town option").count()>0,"Advertising configuration did not load"
                for selector in ("#claim","#reports","#partner-options","#apply"):
                    panel=page.locator(selector)
                    assert panel.is_visible(),selector
                    assert panel.evaluate("e=>getComputedStyle(e).backgroundColor") == page.locator("#apply").evaluate("e=>getComputedStyle(e).backgroundColor"),(selector,width,theme)
                    assert panel.evaluate("e=>getComputedStyle(e).color") == page.locator("#apply").evaluate("e=>getComputedStyle(e).color"),(selector,width,theme)
                assert page.evaluate("document.documentElement.scrollWidth")<=width+1
                page.goto(base+"/search/")
                # Metrics are built on demand after the insights panel opens.
                page.locator("[data-project]").first.wait_for(state="attached")
                if width<700:
                    assert not page.locator("#advanced-filters").evaluate("e=>e.open")
                    page.locator("#advanced-filters summary").click()
                    assert page.locator("#stage-filter").is_visible()
                    page.locator("#advanced-filters summary").click()
                    assert page.locator("#search-map-link").is_visible()
                page.locator("#intel summary").click()
                page.locator("#metrics .nn-metric").first.wait_for()
                assert page.locator("#metrics .nn-metric").count()==4
                if width>=1100:
                    assert page.locator("#metrics").evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==4
                assert page.evaluate("document.documentElement.scrollWidth")<=width+1
                page.goto(base+"/saved/")
                if width<700:
                    # Current navigation deliberately keeps Map and Explore alongside Home and Saved.
                    links=page.locator(".bottom-nav>a:visible")
                    assert links.count()==4
                    assert links.all_inner_texts()==["Home","Explore","Map","Saved"]
                    assert page.locator(".bottom-nav>a[href$='map/']:visible").count()==1
                    assert page.locator(".nn-mobile-more").is_visible()
                    page.locator(".nn-mobile-more").click()
                    assert page.locator(".nn-more-dialog").is_visible()
                    assert page.locator(".nn-more-dialog a").filter(has_text="Development map").is_visible()
                    assert page.locator(".nn-more-dialog a").filter(has_text="My Towns").get_attribute("href").endswith("/saved/#followed-towns")
                    assert page.locator(".nn-more-dialog a").filter(has_text="Coming Around Me").is_visible()
                    page.locator(".nn-more-close").click()
                    assert page.locator(".nn-more-dialog").is_hidden()
                a,b=[page.locator(s).bounding_box() for s in ("#watchboard","#followed-towns")]
                assert a and b
                if width>=1100:
                    assert a["x"]+a["width"]<=b["x"]+1,(width,a,b)
                else:
                    assert a["y"]+a["height"]<=b["y"]+1,(width,a,b)
                assert page.evaluate("document.documentElement.scrollWidth")<=width+1
                page.close()
            print(f"PASS desktop/mobile geometry at {width}px (light and dark)")
        for width in (320,390,1440):
            for theme in ("light","dark"):
                page=browser.new_page(viewport={"width":width,"height":844},color_scheme=theme)
                page.add_init_script(f"localStorage.setItem('nextnearby-theme', '{theme}')")
                page.route("**/*",lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                for slug in ("privacy","advertise"):
                    response=page.goto(base+"/es/"+slug+"/")
                    assert response.ok and page.locator("html").get_attribute("lang")=="es"
                    assert page.locator("link[rel=canonical]").get_attribute("href").endswith("/es/"+slug+"/")
                    assert page.evaluate("document.documentElement.scrollWidth")<=width+1,(width,slug,theme)
                    if slug=="privacy":
                        page.locator("#off").click()
                        assert "desactivado" in page.locator("#result").inner_text()
                    else:
                        assert page.locator("#town option").count()>1
                        page.locator("#file").set_input_files({"name":"test.json","mimeType":"application/json",
                            "buffer":b'{"format":"nextnearby-partner-1","name":"Home","period":"Test","displays":4,"clicks":1}'})
                        page.wait_for_function("document.querySelector('#stats').textContent.includes('4 visualizaciones')")
                        assert page.locator("#stats").inner_text().startswith("Home")
                    page.locator(".nn-languages button[lang=en]").click()
                    page.wait_for_url(base+"/"+slug+"/")
                    assert page.evaluate("localStorage.getItem('nn-analytics-v1')")=="0"
                page.close()
            print(f"PASS Spanish privacy and sponsor tools at {width}px in both themes")
        browser.close()
finally:
    server.shutdown()
