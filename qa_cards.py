"""Shared local and live, read-only business card acceptance suite."""
from pathlib import Path
import json
import os
from playwright.sync_api import expect

def verify_cards(browser,base):
    page=browser.new_page(viewport={"width":390,"height":844},has_touch=True)
    page.set_default_timeout(12000)
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    def intercept(route):
        req=route.request
        if req.method=="GET" and req.url.startswith(base+"/"):
            return route.continue_()
        return route.abort()
    page.route("**/*",intercept)
    def visit(path):
        response=page.goto(base+path,wait_until="load")
        assert response and response.ok,path
    visit("/business-discovery/")
    registry=page.request.get(base+"/business-verification/registry.json").json()["businesses"]
    ids={r["id"] for r in registry}
    assert len(ids)==len(registry)
    expected={r["id"]:r for r in registry}
    def check_inventory(selector,selected):
        actual=page.locator(selector).evaluate_all("""els=>els.map(e=>[
            e.dataset.nnId,e.dataset.phase,e.querySelector(".nn-mark").dataset.watchBusiness,
            e.querySelector(".nn-head a").getAttribute("href")])""")
        assert len(actual)==len(selected) and {item[0] for item in actual}==selected,selector
        for key,phase,bookmark,link in actual:
            row=expected[key]
            assert phase==row["status"] or (phase=="review_due" and row.get("review_due")),key
            assert bookmark==key and link=="/businesses/"+key+"/",key
    check_inventory(".nn-card",ids)
    assert page.locator(".nn-card .nn-facts a[href^='https://']").count()>=len(ids)
    assert not any("&#" in t for t in page.locator(".nn-head a").all_text_contents())
    mark=page.locator(".nn-card .nn-mark").first
    saved=mark.get_attribute("data-watch-business")
    mark.click()
    assert mark.get_attribute("aria-pressed")=="true"
    for path in ("/saved/","/businesses/","/businesses/reported-open/","/businesses/coming-soon/",
                 "/businesses/proposed/","/businesses/announced/","/opening-calendar/",
                 "/businesses/locations/clayton/","/clayton/","/","/nearby/","/business-verification/","/business-discovery/"):
        visit(path)
        groups={"/businesses/coming-soon/":{"coming_soon"},"/businesses/reported-open/":{"open"},
                "/businesses/proposed/":{"proposed"},"/businesses/announced/":{"announced"},
                "/opening-calendar/":{"coming_soon","announced"}}
        if path in groups:
            check_inventory(".nn-card",{r["id"] for r in registry if not r.get("review_due") and r["status"] in groups[path]}
                            if path!="/opening-calendar/" else {r["id"] for r in registry if r["status"] in groups[path]})
        if path=="/businesses/":
            check_inventory(".nn-card",ids)
        if path=="/businesses/locations/clayton/":
            check_inventory(".nn-card",{r["id"] for r in registry if r["town"]=="Clayton"})
        if path=="/clayton/":
            assert page.locator("#town-pulse .nn-card").count()>0
            assert not page.locator("#town-pulse li a[href^='/businesses/']").count()
            assert page.locator(".business-preview .nn-card").count()>0
        if path=="/nearby/":
            page.locator("#place option[value=clayton]").wait_for(state="attached")
            page.locator("#place").select_option("clayton")
        if path=="/" and page.locator("#nn-fallback").count():
            # Healthy homepages display live highlights. Exercise the saved card layout
            # on the real fallback path by simulating a temporary dataset outage.
            page.locator("#nn-list .nn-home-card").first.wait_for()
            page.route("**/home-feed.bin",lambda route:route.fulfill(status=503,body="Unavailable"))
            page.route("**/search/tracking.json",lambda route:route.fulfill(status=503,body="Unavailable"))
            page.route("**/search/projects.json",lambda route:route.fulfill(status=503,body="Unavailable"))
            visit("/")
            page.locator("#nn-fallback .nn-card").first.wait_for()
            page.unroute("**/home-feed.bin")
            page.unroute("**/search/tracking.json")
            page.unroute("**/search/projects.json")
        card=page.locator(".nn-card:visible").first
        card.wait_for()
        if path=="/saved/":
            assert card.get_attribute("data-nn-id")==saved
        if path=="/business-verification/":
            check_inventory("#directory .nn-card",ids)
            page.locator("#opening-calendar > summary").click()
            page.locator("#opening-results .nn-card").first.wait_for()
            page.locator("#opening-calendar > summary").click()
        # A filter change can replace the visible card between browser calls.
        expect(card.locator(".nn-symbol svg"), f"Missing or duplicate category icon on {path}").to_have_count(1)
        assert card.locator(".nn-facts").is_hidden(),path
        card.locator("summary").click()
        assert card.locator(".nn-facts a").first.is_visible(),path
        card.locator("summary").click()
        assert page.locator(".bottom-nav,.town-bottom,.nn-shared-nav").count(),path
        for width,n in ((320,1),(390,1),(768,2),(1440,3)):
            page.set_viewport_size({"width":width,"height":870})
            info=card.evaluate("""el=>{
              const css=getComputedStyle(el.parentNode), b=el.querySelector('.nn-mark').getBoundingClientRect(),
              h=el.querySelector('.nn-head a').getBoundingClientRect();
              return [css.gridTemplateColumns.split(' ').length,document.documentElement.scrollWidth,
                el.scrollWidth-el.clientWidth, b.left-h.right, b.width,getComputedStyle(el).backgroundColor]
            }""")
            assert info[0]==n and info[1]<=width+2 and info[2]<=2 and info[3]>=-1 and 36<=info[4]<=46,(path,width,info)
        if path=="/saved/":
            card.locator(".nn-mark").click()
            assert page.locator("#business-watchlist-results article").count()==0
        if path=="/business-discovery/":
            for theme,color in (("light","rgb(255, 255, 255)"),("dark","rgb(23, 39, 58)")):
                page.evaluate("value=>document.documentElement.dataset.nnAppearance=value",theme)
                page.wait_for_function("c=>getComputedStyle(document.querySelector('.nn-card')).backgroundColor===c",arg=color)
    if base=="https://nextnearby.onrender.com":
        # Intercept every event in this isolated context before exercising opt-in.
        # No fabricated traffic may reach the production dataset.
        events=[]
        def capture(route):
            events.append(route.request.post_data_json)
            route.fulfill(status=204,headers={"access-control-allow-origin":base})
        page.route("https://nextnearby-traffic.onrender.com/event",capture)
        assert not events
        page.get_by_role("button",name="Keep off",exact=True).click()
        visit("/opening-calendar/")
        assert not events and not page.locator(".nn-analytics-choice").count()
        visit("/privacy/#preferences")
        page.locator("#on").click()
        for path,slug in [("/business-discovery/","business-discovery"),("/opening-calendar/","opening-calendar"),("/","home")]:
            with page.expect_request("https://nextnearby-traffic.onrender.com/event",timeout=12000):
                visit(path)
            assert any(e["event"]=="view" and e["page"]==slug and e["consent"]==1 for e in events),slug
        visit("/privacy/#preferences")
        page.locator("#off").click()
        before=len(events)
        visit("/business-discovery/")
        assert len(events)==before
        print("PASS production opt-in, rejection, withdrawal and intercepted traffic")
    assert not errors,errors
    print("NN-UI-02 PASS",base,len(ids),"businesses, 13 routes, 320/390/768/1440, saved toggle, themes, disclosure and navigation")
    page.close()

def verify_release_requested():
    # Opt in for a release commit only. Local CI remains independent of hosting.
    event=os.environ.get("GITHUB_EVENT_PATH")
    return bool(event and os.environ.get("GITHUB_REF")=="refs/heads/main" and
                "[verify-cards]" in (json.loads(Path(event).read_text()).get("head_commit") or {}).get("message",""))
