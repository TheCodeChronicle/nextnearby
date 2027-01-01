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
        for prefix in ("", "/es"):
            for width, scheme in ((320,"dark"),(874,"light"),(1440,"dark")):
                page=browser.new_page(viewport={"width":width,"height":844}, color_scheme=scheme)
                page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                page.goto(base+prefix+"/counties/")
                menu=page.locator("#county-coverage")
                menu.wait_for(timeout=4000)
                assert menu.input_value()=="active"
                total=page.locator("[data-coverage]").count()
                active=page.locator('[data-coverage="active"]').count()
                visible=page.locator("[data-coverage]:visible")
                assert 0<active<=total==100 and visible.count()==active
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (width,prefix)
                menu.select_option("all")
                assert visible.count()==total
                page.locator("#query").fill("Mecklenburg")
                assert visible.count()==1
                count=page.locator("#count").inner_text()
                assert count==("Localidades encontradas: 1" if prefix else "1 matching locations"),count
                print(prefix or "/en",width,scheme,active,total)
                page.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()
