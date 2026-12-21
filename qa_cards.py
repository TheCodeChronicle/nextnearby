"""Shared local and live, read-only business card acceptance suite."""
from pathlib import Path
import json
import os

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
    assert set(page.locator(".nn-card").evaluate_all("els=>els.map(e=>e.dataset.nnId)"))==ids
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
        if path=="/clayton/":
            assert page.locator("#town-pulse .nn-card").count()>0
            assert not page.locator("#town-pulse li a[href^='/businesses/']").count()
            assert page.locator(".business-preview .nn-card").count()>0
        if path=="/nearby/":
            page.locator("#place option[value=clayton]").wait_for(state="attached")
            page.locator("#place").select_option("clayton")
        card=page.locator(".nn-card:visible").first
        card.wait_for()
        if path=="/saved/":
            assert card.get_attribute("data-nn-id")==saved
        if path=="/business-verification/":
            assert page.locator("#directory .nn-card").count()==len(ids)
            page.locator("#opening-calendar > summary").click()
            page.locator("#opening-results .nn-card").first.wait_for()
            page.locator("#opening-calendar > summary").click()
        assert card.locator(".nn-symbol svg").count()==1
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
    assert not errors,errors
    print("NN-UI-02 PASS",base,len(ids),"businesses, 13 routes, 320/390/768/1440, saved toggle, themes, disclosure and navigation")
    page.close()

def verify_release_requested():
    # Opt in for a release commit only. Local CI remains independent of hosting.
    event=os.environ.get("GITHUB_EVENT_PATH")
    return bool(event and os.environ.get("GITHUB_REF")=="refs/heads/main" and
                "[verify-cards]" in (json.loads(Path(event).read_text()).get("head_commit") or {}).get("message",""))
