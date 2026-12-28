"""Exercise generated value-expansion pages in Chromium and WebKit without live writes."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys

ROUTES = ["/", "/business-discovery/", "/opening-calendar/", "/replacements/",
          "/radar/", "/community-digest/", "/progress/", "/commercial-properties/",
          "/local-events/", "/report-update/", "/saved/", "/fuquay-varina/"]

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(Path("docs").resolve())))
    Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:" + str(server.server_port)
    try:
        with sync_playwright() as p:
            browser = getattr(p, sys.argv[1] if len(sys.argv)>1 else "chromium").launch()
            page = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True)
            errors=[]
            page.on("pageerror",lambda error: errors.append(str(error)))
            # Block real external traffic: this suite does not submit tips or analytics.
            page.route("**/*",lambda route: route.continue_() if urlparse(route.request.url).hostname=="127.0.0.1" else route.abort())
            # Let local data requests finish before leaving a document. Aborting an in-flight
            # local fetch during navigation can surface a WebKit access-control error.
            def visit(path):
                response=page.goto(base+path,wait_until="networkidle")
                assert response and response.ok,path
                return response
            for path in ROUTES:
                response=visit(path)
                assert response and response.ok,path
                assert page.locator("h1").count()>=1,path
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"),("horizontal overflow",path)
                assert page.locator('a[href="/"],a[href="./"],a[href="../"]').count()>0,("no home link",path)
            for width in (320, 430):
                page.set_viewport_size({"width":width,"height":844})
                for path in ("/","/search/","/report-update/","/commercial-properties/","/local-events/"):
                    response=visit(path)
                    assert response and response.ok,path
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"),("compact overflow",width,path)
            for width in (320, 360, 390, 430, 1440):
                page.set_viewport_size({"width":width,"height":844})
                visit("/")
                for theme in ("light","dark"):
                    page.evaluate("(theme)=>document.body.dataset.theme=theme",theme)
                    page.locator("#nn-list .nn-home-card").first.wait_for(state="visible",timeout=30000)
                    assert page.locator(".nn-home-nav a").evaluate_all("els=>els.map(e=>e.getAttribute('href'))")==["#nn-explore","business-verification/","search/","regions/","#my-towns","map/","submit-lead/"]
                    assert page.locator("#nn-intent button").count()==4
                    assert page.locator("#nn-intent button").evaluate_all("els=>els.every(e=>e.getBoundingClientRect().height>=44)")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"),(width,theme)
            page.set_viewport_size({"width":390,"height":844})
            assert page.locator("[data-nn-gps]").first.is_visible()
            assert page.locator('footer a[href="advertise/"]').count()==1
            for stage in ("coming soon","approved","under review","all"):
                control=page.locator('#nn-stages button[data-stage="'+stage+'"]')
                control.click()
                assert control.get_attribute("aria-pressed")=="true"
                cards=page.locator("#nn-list article")
                if stage!="all":
                    assert all(label.strip().lower()==stage for label in cards.locator("small").evaluate_all("els=>els.filter(e=>e===e.parentElement.firstElementChild).map(e=>e.textContent)"))
                assert cards.count()>0 or "No matching records" in page.locator("#nn-list").inner_text()
            page.locator("#nn-footer-badge").click()
            assert page.get_by_role("dialog",name="Verified Opening Badge").is_visible()
            page.get_by_role("dialog",name="Verified Opening Badge").get_by_role("button",name="Close",exact=True).click()
            page.locator("#nn-radar").get_by_role("button",name="Find towns",exact=True).click()
            assert page.locator("#town-search").is_visible()
            toggle=page.locator("#nn-town-count")
            if toggle.get_attribute("aria-expanded")=="true":
                toggle.click()
                assert page.locator("#my-towns").is_hidden()
            toggle.click()
            assert page.locator("#my-towns").is_visible()
            page.locator("#nn-starters select").select_option("clayton")
            page.get_by_role("button",name="Follow town",exact=True).click()
            assert "(1)" in page.locator("#nn-town-count").inner_text()
            visit("/")
            page.locator("#nn-starters select").wait_for()
            assert "(1)" in page.locator("#nn-town-count").inner_text()
            # NN-UI-06: isolated device-local town dashboard acceptance.
            page.evaluate("""localStorage.setItem('nextnearby-followed-towns-v1',JSON.stringify([{name:'Clayton',slug:'clayton'},{name:'Angier',slug:'angier'}]))""")
            visit("/saved/")
            assert page.locator("#nn-followed-summary").inner_text()=="2 followed towns"
            assert page.locator("#followed-list .nn-followed-town").count()==2
            page.locator("#nn-followed-query").fill("Angier")
            assert page.locator("#followed-list .nn-followed-town").count()==1
            assert page.locator("#followed-list .nn-followed-name").inner_text()=="Angier"
            page.locator("#nn-followed-query").fill("no-match-zz")
            assert "No followed towns match" in page.locator("#followed-list").inner_text()
            page.locator("#nn-followed-query").fill("")
            page.get_by_role("button",name="Unfollow Angier",exact=True).click()
            assert page.locator("#nn-followed-summary").inner_text()=="1 followed town"
            assert page.locator("#nn-followed-query").is_hidden()
            assert page.evaluate("NextNearbyTowns.read().map(t=>t.slug)")==["clayton"]
            page.get_by_role("button",name="Unfollow Clayton",exact=True).click()
            assert "No followed communities yet" in page.locator("#followed-list").inner_text()
            assert page.locator("#followed-list a").count()==1
            assert page.evaluate("NextNearbyTowns.read().length")==0
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            visit("/business-discovery/")
            town=page.locator("#business-discovery-town")
            assert town.count()==1
            if town.locator("option").count()>1:
                town.select_option(index=1)
                selected=town.input_value()
                assert all(x==selected for x in page.locator("[data-discovery-town]:visible").evaluate_all("(els)=>els.map(e=>e.dataset.discoveryTown)"))
            visit("/report-update/")
            assert page.locator("#tip-send").is_enabled()
            assert page.locator("#tip-source").get_attribute("required") is not None
            # Controlled local observations keep this independent of municipal refreshes.
            from datetime import datetime
            from zoneinfo import ZoneInfo
            today=datetime.now(ZoneInfo("America/New_York")).date().isoformat()
            sample=[dict(id=f"{i:032x}", town="Clayton", slug="clayton", name=f"Sample {i}", date=today, event="Record added", group="business") for i in range(6)]
            page.route("**/updates/events.json",lambda route:route.fulfill(json=sample))
            page.route("**/updates/opening-cards.json",lambda route:route.fulfill(json=[dict(slug="clayton",town="Clayton",name="Sample shop",status="announced",id="sample")]))
            page.evaluate("""localStorage.setItem('nextnearby-followed-towns-v1',JSON.stringify([{name:'Clayton',slug:'clayton'}]))""")
            visit("/")
            # NN-UI-03: generated town highlights, progressive enhancement and personalization.
            section=page.locator("#nn-local-highlights")
            assert section.count()==1
            assert page.locator("#nn-local-research .nn-discovery-more").count()==1
            assert page.locator("#nn-local-research .nn-discovery-more").evaluate("e=>!e.open")
            assert page.evaluate("document.querySelector('#nn-local-highlights').compareDocumentPosition(document.querySelector('#nn-local-research')) & Node.DOCUMENT_POSITION_FOLLOWING")
            cards=section.locator(".nn-town-card")
            assert cards.count()>=2
            assert cards.first.get_attribute("data-town-slug")=="clayton"
            query=section.locator("#nn-town-query")
            assert query.is_visible()
            query.fill("Clayton")
            assert section.locator(".nn-town-card:visible").count()==1
            assert section.locator(".nn-town-card:visible").first.get_attribute("data-town-slug")=="clayton"
            query.fill("zz-no-such-town-zz")
            assert section.locator(".nn-town-card:visible").count()==0
            assert "No featured towns match" in section.locator("#nn-town-results").inner_text()
            query.fill("")
            assert section.locator(".nn-town-card:visible").count()==min(3,cards.count())
            if cards.count()>3:
                section.locator(".nn-town-more").click()
                assert section.locator(".nn-town-card:visible").count()==cards.count()
                section.locator(".nn-town-more").click()
                assert section.locator(".nn-town-card:visible").count()==3
            for width,columns in ((320,1),(390,1),(768,2),(1440,3)):
                page.set_viewport_size({"width":width,"height":844})
                for theme in ("light","dark"):
                    page.evaluate("(theme)=>document.body.dataset.theme=theme",theme)
                    assert section.locator(".nn-town-grid").evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==columns
                    assert section.evaluate("e=>e.scrollWidth<=e.clientWidth+2"),(width,theme)
            page.set_viewport_size({"width":390,"height":844})
            def community_control(selector):
                # Wait for the responsive layout to finish moving the section.
                page.wait_for_function("""() => {
                    const feed=document.querySelector('#community-feed');
                    const panel=feed?.closest('details.mobile-home-panel');
                    return !matchMedia('(max-width:699px)').matches || (panel && !panel.hidden);
                }""")
                panel=page.locator("details.mobile-home-panel:has(#community-feed)")
                if panel.count() and not panel.evaluate("e=>e.open"):
                    panel.locator(":scope > summary").click()
                control=page.locator(selector)
                control.wait_for(state="visible",timeout=5000)
                return control
            community_control("#community-scope")
            page.wait_for_selector("#community-results article",state="visible")
            assert page.locator("#community-scope").input_value()=="following"
            assert page.locator("#community-results article").count()==3
            page.wait_for_selector(".community-spotlight a",state="attached")
            community_control("#community-reviewed").click()
            assert page.evaluate("JSON.parse(localStorage.getItem('nextnearby-community-reviewed-v1')).length")==3
            community_control("#community-activity").select_option("review")
            assert page.locator("#community-results article").count()==3
            community_control("#community-activity").select_option("added")
            community_control("#community-expand").click()
            assert page.locator("#community-results article").count()==6
            community_control("#community-kind").select_option("business")
            sample.append(dict(sample[0],event="Recorded status changed",stage="approved"))
            visit("/")
            community_control("#community-kind")
            page.wait_for_selector("#community-results article",state="visible")
            assert page.locator("#community-kind").input_value()=="business"
            community_control("#community-activity").select_option("visit")
            assert page.locator("#community-results article").count()==1
            assert "approved" in page.locator("#community-results").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.add_init_script("""Object.defineProperty(navigator, 'geolocation', {value:{getCurrentPosition(success){success({coords:{latitude:35.1549039,longitude:-79.4156422,accuracy:20}})}}})""")
            visit("/nearby/")
            assert page.locator("#list article").count()==0
            page.locator("#locate").click()
            page.wait_for_selector("#list article", timeout=5000)
            assert "mi" in page.locator("#list article").first.inner_text()
            page.locator("#kind").select_option("type:restaurants")
            assert page.locator("#clear").is_visible()
            assert not page.locator("#radius").is_disabled()
            page.locator("#kind").select_option("")
            assert page.locator("#list article").count()>0
            page.locator("#clear").click()
            assert page.locator("#list article").count()==0
            page.locator("#place").select_option("clayton")
            page.locator("#kind").select_option("type:restaurants")
            matches=page.locator("#list article").all_inner_texts()
            assert matches and all("Restaurants" in text for text in matches), matches
            assert any("Case " in text for text in matches)
            page.locator("#place").select_option("fuquay-varina")
            listings=page.locator("#list article").all_inner_texts()
            assert listings and all("Fuquay-Varina" in text for text in listings)
            assert page.locator("#radius").is_disabled()
            page.locator("#kind").select_option("")
            assert page.locator("#list article").count()>0
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
            assert not errors,errors
            from qa_cards import verify_cards,verify_release_requested
            verify_cards(browser,base)
            if verify_release_requested():
                verify_cards(browser,"https://nextnearby.onrender.com")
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
        server.server_close()
    print("Value-expansion mobile browser checks passed")

if __name__=="__main__":
    main()
