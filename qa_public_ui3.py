"""Public UI acceptance against the generated site, without live tracking."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sys, threading
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(Path(__file__).resolve().parent/"docs")))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
try:
    with sync_playwright() as p:
        browser=getattr(p,sys.argv[1]).launch()
        for width in (320,390,430,874,1440):
            for path in ("/","/fuquay-varina/","/businesses/","/map/","/saved/"):
                page=browser.new_page(viewport={"width":width,"height":844})
                page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                page.goto(base+path)
                nav=page.locator("body > nav[data-mobile-ready]")
                nav.wait_for()
                buttons=nav.locator(":scope > a:visible,:scope > button:visible")
                assert [s.strip() for s in buttons.all_inner_texts()]==(["Home","Explore","Map","My Towns","More"] if path=="/" else ["Home","Explore","Map","Saved","More"]),(width,path,buttons.all_inner_texts())
                assert buttons.locator("svg.nn-nav-icon").count()==5
                assert nav.get_by_role("link",name="Map",exact=True).get_attribute("href").endswith("map/")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),(width,path)
                if width>=1100:
                    box=nav.bounding_box()
                    assert box["x"]==0 and 180<=box["width"]<=190 and box["height"]>=800,(path,box)
                more=nav.get_by_role("button",name="More")
                more.click()
                dialog=page.get_by_role("dialog",name="More NextNearby tools")
                assert dialog.is_visible()
                assert dialog.locator('.nn-more-group').count()==4
                assert dialog.get_by_role("heading",name="Discover your community",exact=True).is_visible()
                assert dialog.get_by_role("heading",name="Stay informed",exact=True).is_visible()
                assert dialog.evaluate("(el)=>el.scrollWidth<=el.clientWidth+1"),(width,path)

                assert dialog.get_by_role("link",name="My Towns",exact=True).is_visible()
                assert dialog.get_by_role("link",name="Opening calendar",exact=True).is_visible()
                dialog.get_by_role("button",name="Close",exact=True).click()
                assert not dialog.is_visible()
                if path=="/":
                    assert page.locator("#nn-local-research .nn-discovery-grid a").count()>=6
                if path=="/fuquay-varina/":
                    assert page.locator("#nn-town-research .nn-discovery-stats").count()==1
                page.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()
