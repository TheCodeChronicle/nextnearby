"""Check generated municipal detail layout and retained source links."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent/"docs"
files=sorted((root/"project").glob("*/index.html"))
assert files,"No generated detail pages"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        browser=getattr(p,sys.argv[1]).launch()
        for width in (320,390,430,1100,1440):
            for theme in ("light","dark"):
                page=browser.new_page(viewport={"width":width,"height":900},color_scheme=theme)
                for file in (files[0],files[len(files)//2],files[-1]):
                    page.goto(f"http://127.0.0.1:{server.server_port}/"+file.relative_to(root).as_posix())
                    a,b=[page.locator(s).bounding_box() for s in (".nn-project-main",".nn-project-sidebar")]
                    assert a and b
                    assert (a["x"]+a["width"]<=b["x"]+1 if width>=1100 else b["y"]+b["height"]<=a["y"]+1),(width,a,b)
                    assert page.locator('.nn-project-sidebar a:text("Original record source")').count()==1
                    assert page.evaluate("document.documentElement.scrollWidth")<=width+1
                page.close()
        index=root/"project-index"/"fuquay-varina"/"index.html"
        assert index.exists()
        page=browser.new_page(viewport={"width":390,"height":844})
        page.goto(f"http://127.0.0.1:{server.server_port}/project-index/fuquay-varina/")
        cards=page.locator(".nn-development-card")
        assert cards.count()>0
        card=cards.first
        assert card.locator(".nn-development-status").inner_text().strip()
        assert card.locator(".nn-development-evidence").evaluate("e=>!e.open")
        card.locator("summary").click()
        assert card.get_by_role("link",name="Original record source",exact=True).is_visible()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
        page.close()
        browser.close()
    print("PASS generated project detail layouts and original source links")
finally:
    server.shutdown()
