def search_town(page, query):
    directory = page.locator("details.nn-home-directory:not([open])").filter(has=page.locator("#town-search"))
    if directory.count():
        directory.locator(":scope > summary").click()
    page.locator("#town-search").fill(query)


def verify_record(page, name):
    # Open collapsed sections through their visible summaries, then check rendered text.
    if name not in page.locator("body").inner_text():
        for _ in range(4):
            closed = page.locator("details:not([open])").filter(has_text=name)
            if not closed.count():
                break
            closed.first.locator(":scope > summary").click(timeout=5000)
    assert name in page.locator("body").inner_text(), (page.url, name)

"""Run from a checkout with Playwright Chromium installed."""
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading, os, json, csv
from pathlib import Path
os.chdir(Path(__file__).resolve().parent/'docs')
projects=json.loads(Path('search/projects.json').read_text())
tracking=json.loads(Path('search/tracking.json').read_text())
tracking_fields={"id","name","town","county","slug","group","business_categories","stage","description", "opening_source", "record_source", "action_source", "opening"}
assert tracking==[{k:v for k,v in row.items() if k in tracking_fields} for row in projects]
assert Path('search/tracking.json').stat().st_size < Path('search/projects.json').stat().st_size

total=len(projects)
mapped={r["id"] for r in json.loads(Path("map/projects.json").read_text())["records"]}
history=json.loads(Path("search/milestones.json").read_text())
def monthly(event,span,place=None):
 year,month=map(int,history["as_of"][:7].split("-"))
 end=year*12+month-1
 series=[0]*span
 for row in projects:
  if place and row["town"]!=place:continue
  value=history["months"][row["id"]].get(event)
  if value:
   y,m=map(int,value.split("-"))
   n=y*12+m-1-end
   if -span<=n<0:series[n]+=1
 return series if any(series) else []
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
srv=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('NN_CHROMIUM'))
 for width in [320,390,1280]:
  a=b.new_page(viewport={'width':width,'height':820})
  errors=[]
  a.set_default_timeout(10000)
  a.on("pageerror",lambda e: errors.append(str(e)))
  a.goto(f'http://127.0.0.1:{srv.server_port}/')
  assert a.locator("#home-updates").is_hidden()
  a.locator("#nn-list .nn-home-card").first.wait_for(state="visible",timeout=30000)
  assert a.evaluate("performance.getEntriesByType('resource').filter(r=>new URL(r.name).pathname.endsWith('/search/projects.json')).length") == 0
  assert a.evaluate("performance.getEntriesByType('resource').some(r=>new URL(r.name).pathname.endsWith(document.documentElement.dataset.homeFeed?'/home-feed.bin':'/search/tracking.json'))")
  assert a.evaluate("document.documentElement.scrollWidth") <= width+1
  base=f"http://127.0.0.1:{srv.server_port}"
  probe=b.new_page(viewport={"width":width,"height":820})
  probe.set_default_timeout(10000)
  probe.on("pageerror",lambda e:errors.append(str(e)))
  probe.goto(base+"/business-verification/?town=Fuquay-Varina")
  probe.locator("#business-query").fill("Paris Baguette")
  assert probe.locator("#directory article:visible").count()==1
  assert probe.evaluate("document.documentElement.scrollWidth")<=width
  probe.locator("#business-clear").click()
  probe.select_option("#business-status","announced")
  assert probe.locator('#directory article:visible:not([data-status="announced"])').count()==0
  probe.goto(base+"/search/?q=Great+Clips&town=Wendell")
  probe.locator("#independent-results article").first.wait_for()
  assert "Great Clips" in probe.locator("#independent-results").inner_text()
  if width==390:
   # Inject synthetic independent businesses to exercise pagination without changing public records.
   def business_fixture(route):
    rows=[{"id":"qa-independent-"+str(i),"name":"QA Independent "+str(i),"town":"Wendell",
           "location":"Test location","label":"Announced","verified":"2026-12-01",
           "source":None} for i in range(85)]
    route.fulfill(json={"businesses":rows})
   probe.route("**/business-verification/registry.json",business_fixture)
   probe.goto(base+"/search/?q=QA+Independent")
   probe.locator("#independent-results article").first.wait_for()
   assert probe.locator("#independent-results article").count()==40
   probe.get_by_role("button",name="Show more business listings (40)").click()
   assert probe.locator("#independent-results article").count()==80
   probe.get_by_role("button",name="Show more business listings (5)").click()
   assert probe.locator("#independent-results article").count()==85
   probe.locator("#project-query").fill("QA Independent 84")
   assert probe.locator("#independent-results article").count()==1
   probe.locator("#project-query").fill("QA Independent")
   assert probe.locator("#independent-results article").count()==40
   assert probe.evaluate("document.documentElement.scrollWidth")<=width
   probe.unroute("**/business-verification/registry.json")
  probe.goto(base+"/search/?q=Paris+Baguette")
  probe.locator('#results article:has-text("Gold Leaf Crossing")').first.wait_for()
  probe.goto(base+"/map/?town=Fuquay-Varina&q=Paris+Baguette")
  probe.locator('#map-list a:text("Paris Baguette")').first.wait_for()
  assert probe.evaluate("document.documentElement.scrollWidth")<=width
  probe.goto(base+"/map/?town=Wendell&q=Great+Clips")
  probe.locator('#map-list a:text("Great Clips")').first.wait_for()
  assert probe.locator("#map-list .map-actions").count()==0
  probe.goto(base+"/business-verification/?town=Sanford&q=Dutch+Bros")
  details=probe.locator("#directory article:visible details:not([open])").filter(has=probe.locator("a:text('View map')"))
  if details.count():details.first.locator(":scope > summary").click()
  probe.locator("#directory article:visible a:text('View map')").click()
  probe.locator('#map-list a:text("Dutch Bros Coffee")').first.wait_for()
  assert "Adams Crossing" in probe.locator("#map-list").inner_text()
  probe.goto(base+"/")
  search_town(probe, "Cumberland")
  assert probe.locator('.town[data-county="Cumberland"]:visible').count()==9
  probe.locator('.town[href="hope-mills/"]').click()
  verify_record(probe,"Camden Commons")
  assert probe.evaluate("document.documentElement.scrollWidth")<=width, probe.evaluate("""()=>Array.from(document.querySelectorAll('body *')).filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>innerWidth+1&&!e.closest('.nav,.filters')}).slice(0,20).map(e=>({tag:e.tagName,id:e.id,cls:String(e.className),right:e.getBoundingClientRect().right,width:e.getBoundingClientRect().width}))""")
  probe.locator(".town-bottom a").first.click()
  assert probe.url==base+"/"
  probe.goto(base+"/map/?town=Linden")
  probe.locator("#map-count a[href='../linden/']").wait_for()
  probe.locator("#map-town").select_option(label="Hope Mills")
  probe.locator("#map-list button").first.wait_for()
  probe.goto(base+"/durham/")
  assert probe.locator("#agendas article:has-text('902 Slater Road')").count()==1
  assert probe.locator("#agendas article:has-text('Alexan Farrington') a[href*='OnBaseAgendaOnline']").count()>=2
  if probe.locator(".nn-town-section:has(#agendas)>summary").count() and not probe.locator(".nn-town-section:has(#agendas)").evaluate("e=>e.open"): probe.locator(".nn-town-section:has(#agendas)>summary").click()
  probe.locator("#published-agendas > summary").click()
  assert probe.locator("#published-agendas[open] a[href*='ViewMeeting']:visible").count()>0
  assert probe.evaluate("document.documentElement.scrollWidth")<=width
  probe.locator(".town-bottom a").first.click()
  assert probe.url==base+"/"
  probe.goto(base+"/harnett-county/")
  probe.locator("#townships summary").click()
  assert probe.locator("#townships .local-links a").count()==13
  probe.locator("#townships a:text('Anderson Creek')").first.click()
  probe.locator("#results article").first.wait_for()
  result=probe.locator("#results .nn-development-card").first
  assert result.locator(".nn-development-status").inner_text().strip()
  assert result.locator(".nn-development-town").inner_text().strip()
  if result.locator(".nn-development-evidence").count():
   assert result.locator(".nn-development-evidence").evaluate("e=>!e.open")
   result.locator(".nn-development-evidence summary").click()
   assert result.locator(".nn-development-evidence p").is_visible()
  assert "Anderson Creek Township" in probe.locator("#results").inner_text()
  probe.goto(base+"/harnett-county/")
  assert probe.evaluate("document.documentElement.scrollWidth")<=width
  probe.locator(".county-guide a[href='../erwin/']").click()
  verify_record(probe,"Matthews Property")
  probe.locator(".town-bottom a").first.click()
  search_town(probe, "Harnett")
  assert probe.locator('.town[data-county="Harnett"]:visible').count()==9
  search_town(probe, "Johnston County")
  assert probe.locator('.town[data-county="Johnston"]:visible').count()==12
  search_town(probe, "Wilsons Mills")
  probe.locator('.town[href="wilsons-mills/"]:visible').click()
  verify_record(probe,"Merus industrial warehouse")
  assert probe.evaluate("document.documentElement.scrollWidth")<=width
  if probe.locator(".nn-town-section:has(#agendas)>summary").count() and not probe.locator(".nn-town-section:has(#agendas)").evaluate("e=>e.open"): probe.locator(".nn-town-section:has(#agendas)>summary").click()
  probe.locator("#published-agendas > summary").click()
  assert probe.locator('#published-agendas[open] a[href*="other-agenda-files"]:visible').count()>0
  probe.locator(".town-bottom a").first.click()
  # Wait for deferred county filtering before checking the two county memberships.
  probe.locator(".area-county-grid").wait_for(state="attached")
  search_town(probe, "Hoke County")
  probe.locator('.town[data-county="Robeson"][href="red-springs/"]').wait_for(state="hidden")
  assert probe.locator('.town[data-county="Robeson"][href="red-springs/"]').count()==1
  assert probe.locator('.town[data-county="Hoke"]:visible').count()==2
  probe.locator('.town[href="red-springs/"]:visible').click()
  verify_record(probe,"Red Springs splash pad")
  probe.locator(".town-bottom a").first.click()
  search_town(probe, "Moore County")
  assert probe.locator('.town[data-county="Moore"]:visible').count()==12
  probe.locator('.town[data-town="Vass"]:visible').click()
  verify_record(probe,"Longleaf Commons")
  assert probe.evaluate("document.documentElement.scrollWidth")<=width
  probe.locator("a[href='../counties/moore/']").first.click()
  assert probe.locator('article a:text("View town records")').count()==12
  probe.locator("#nc-pinebluff a:text('View town records')").click()
  if probe.locator(".nn-town-section:has(#agendas)>summary").count() and not probe.locator(".nn-town-section:has(#agendas)").evaluate("e=>e.open"): probe.locator(".nn-town-section:has(#agendas)>summary").click()
  probe.locator("#published-agendas > summary").click()
  assert probe.locator('#published-agendas[open] a[href*="img1.wsimg.com"]:visible').count()>=9
  probe.locator(".town-bottom a").first.click()
  search_town(probe, "Montgomery County")
  # Counties without active results remain accessible through the statewide directory.
  candor=probe.locator('.town[data-town="Candor"]:visible')
  if candor.count():
   candor.click()
  else:
   assert probe.locator('.region-county[data-has-results="0"] .town[data-town="Candor"]').count()>0
   probe.goto(base+"/counties/montgomery/")
   probe.locator("#nc-candor a[href='../../candor/']").click()
  verify_record(probe,"Fitzgerald Park")
  probe.locator("a[href='../counties/moore/']").first.click()
  probe.locator("main a:text('All NC counties')").click()
  assert probe.locator("article[data-search]").count()==100
  assert probe.locator(".nn-county-card").count()==100
  probe.locator("#county-coverage").select_option("active")
  assert probe.locator(".nn-county-card:visible").count()>0
  assert probe.locator('.nn-county-card[data-coverage="directory"]:visible').count()==0
  probe.locator("#county-coverage").select_option("all")
  assert probe.locator(".nn-county-card:visible").count()==100
  probe.locator("#query").fill("Mebane")
  assert probe.locator("article:visible").count()==2
  probe.locator("article.nn-county-card:visible").get_by_role("link",name="Orange County",exact=True).click()
  probe.locator("#nc-mebane a[href='../../mebane/']").click()
  probe.locator(".town-bottom a").first.click()
  assert probe.url==base+"/"
  probe.close()
  def follow(slug):
   search_town(a, slug)
   assert a.locator(".follow-town:visible").count()==1
   a.locator(f'.follow-wrapper:has(a[href="{slug}/"]) button:visible').click()
  follow("cary")
  a.wait_for_function("localStorage.getItem('nextnearby-snapshot-v1')!==null")
  assert a.locator("#home-updates").is_hidden()
  a.evaluate("""()=>{const key='nextnearby-snapshot-v1',s=JSON.parse(localStorage[key]);s.stages[Object.keys(s.stages)[0]]='Earlier';localStorage[key]=JSON.stringify(s)}""")
  follow("apex")
  a.wait_for_selector("#home-updates")
  assert a.locator(".update-badge").inner_text()=="1"
  follow("apex")
  assert a.locator(".update-badge").inner_text()=="1"
  follow("cary")
  a.wait_for_selector("#home-updates",state="hidden")
  assert a.evaluate("localStorage.getItem('nextnearby-snapshot-v1')===null")
  if width==390:
   a.reload()
   a.route("**/search/tracking.json",lambda route:route.fulfill(status=503,body="unavailable"))
   follow("cary")
   a.wait_for_selector('#follow-feedback:text("Following saved")')
   assert a.evaluate("NextNearbyTowns.read().length")==1
   assert a.evaluate("localStorage.getItem('nextnearby-snapshot-v1')===null")
   a.unroute("**/search/tracking.json")
   follow("cary")
  a.goto(f'http://127.0.0.1:{srv.server_port}/search/')
  a.wait_for_selector('article',timeout=4000)
  assert not a.evaluate("performance.getEntriesByType('resource').some(r=>r.name.endsWith('milestones.json'))")
  a.locator('#intel summary').click()
  a.wait_for_selector(".trend-stats")
  for event,span in [("proposed",6),("approved",12),("construction_start",6),("completed",6)]:
   a.locator("#trend-event").select_option(event)
   a.locator("#trend-span").select_option(str(span))
   actual=a.locator(".trend-row strong").all_text_contents()
   assert [int(x.replace(",","")) for x in actual]==monthly(event,span)
  a.locator("#trend-event").select_option("proposed")
  a.locator(".trend-row:enabled").first.click()
  assert a.locator("#trend-detail a").count()>0
  a.locator("#town").select_option(label="Raleigh")
  assert not a.locator("#trend-detail a").count()
  assert [int(x) for x in a.locator(".trend-row strong").all_text_contents()]==monthly("proposed",6,"Raleigh")
  a.locator("#town").select_option("")
  assert a.evaluate("document.body.scrollWidth")<=width

  a.wait_for_selector('meter')
  print(width,a.locator('#metrics').inner_text(),a.evaluate('document.body.scrollWidth'),errors)
  a.locator("#compare-a").select_option(label="Zebulon")
  a.locator("#compare-b").select_option(label="Cary")
  expected=a.evaluate("""async()=>{const r=await (await fetch("projects.json")).json();return ["Zebulon","Cary"].map(t=>r.filter(x=>x.town===t).length.toLocaleString())}""")
  assert a.locator("#comparison tbody tr").first.locator("td").all_text_contents()==expected
  a.locator("#compare-dimension").select_option("stage")
  a.locator("#compare-measure").select_option("share")
  assert a.locator("#comparison tbody tr").first.locator("td").all_text_contents()==expected
  assert "propsoed" not in a.locator("#comparison").inner_text()
  shares=a.locator("#comparison tbody tr:not(:first-child) td:nth-child(2)").all_text_contents()
  assert abs(sum(float(x.rstrip("%")) for x in shares)-100)<0.5
  a.locator("#compare-b").select_option(label="Zebulon")
  assert a.locator("#compare-download").is_disabled()
  a.locator("#compare-b").select_option(label="Cary")
  a.locator("#project-query").fill('=1+1')
  assert "—" in a.locator("#comparison").inner_text()
  with a.expect_download() as result:
   a.locator("#compare-download").click()
  with result.value.path().open(encoding="utf-8-sig",newline="") as f:
   exported=list(csv.reader(f))
  assert ["Query","'=1+1"] in exported
  assert ["Stage","Zebulon","Cary"] in exported
  a.locator("#project-query").fill("")
  assert a.evaluate("document.body.scrollWidth")<=width
  if not a.locator("#advanced-filters").evaluate("e=>e.open"): a.locator("#advanced-filters summary").click()
  a.locator("#stage-filter").select_option(index=1)
  assert a.locator("#results article").count()>0
  if not a.locator("#advanced-filters").evaluate("e=>e.open"): a.locator("#advanced-filters summary").click()
  a.locator("#reset-filters").click()
  assert f"{total} matching" in a.locator("#result-count").inner_text()
  a.locator('#project-query').fill('zebulon')
  a.wait_for_function("document.querySelector('#result-count').textContent.includes('matching') && [...document.querySelectorAll('#results article')].every(card=>card.textContent.toLowerCase().includes('zebulon'))")
  a.locator("#watches > summary").click()
  a.locator("#save-watch").click()
  assert a.locator("#watch-list article").count()==1
  a.locator("#save-watch").click()
  assert a.locator("#watch-list article").count()==1
  a.evaluate("""()=>{let k='nextnearby-searches-v1',s=JSON.parse(localStorage[k]);s[0].seen[Object.keys(s[0].seen)[0]]='Earlier';localStorage[k]=JSON.stringify(s)}""")
  a.reload()
  a.wait_for_selector('#watch-count')
  assert a.locator('#watch-count').inner_text().strip()=='· 1'
  a.locator("#watches > summary").click()
  a.get_by_text("Review changes",exact=True).click()
  assert a.locator("#watch-list a").count()==1
  a.get_by_role('button',name='View results').click()
  assert a.locator('#project-query').input_value()=='zebulon'
  a.get_by_role('button',name='Mark seen').click()
  assert a.locator('#watch-count').text_content()==''
  a.locator('#watch-list').get_by_role('button',name='Remove').click()
  assert a.locator("#watch-list article").count()==0
  assert a.locator('#results article').count()>0
  a.evaluate('NextNearbyTowns.toggle({slug:"cary",name:"Cary"})')
  a.reload()
  a.get_by_text("My town updates",exact=False).click()
  a.locator('#snapshot').click(timeout=2000)
  a.evaluate("""()=>{let k='nextnearby-snapshot-v1',s=JSON.parse(localStorage[k]);for(const id of Object.keys(s.stages).slice(0,21))delete s.stages[id];localStorage[k]=JSON.stringify(s)}""")
  a.reload()
  a.get_by_text("My town updates",exact=False).click()
  a.wait_for_selector('#updates a',timeout=3000)
  assert a.locator('#updates a').count()==20
  a.get_by_role('button',name='Show more updates').click()
  assert a.locator('#updates a').count()==21 and not errors
  a.locator('#forget').click()
  assert a.locator('#updates a').count()==0
  assert a.evaluate('document.body.scrollWidth')<=width
  if width==390:
   a.route("**/milestones.json",lambda route:route.fulfill(status=503,body="Unavailable"))
   a.reload()
   a.locator("#intel summary").click()
   a.wait_for_selector("#trend-retry")
   assert a.locator("#results article").count()>0
   a.unroute("**/milestones.json")
   a.locator("#trend-retry").click()
   a.wait_for_selector(".trend-stats")
   assert not errors
  a.goto(f'http://127.0.0.1:{srv.server_port}/search/?openings=1')
  a.wait_for_selector('#result-count:text("matching records")')
  reports=[r for r in projects if r.get('opening_source')]
  assert a.locator('#results article').count()==min(40,len(reports))
  if reports:
   assert a.locator('#results a:text("Opening source")').first.get_attribute("href")==reports[0]["opening_source"]
   a.locator("#results .save-project").first.click()
  if not a.locator("#advanced-filters").evaluate("e=>e.open"): a.locator("#advanced-filters summary").click()
  a.locator("#reset-filters").click()
  a.evaluate("""ids=>localStorage.setItem('nextnearby-saved-v1',JSON.stringify(ids))""",
             [r['id'] for r in (reports[:1]+[x for x in projects if not x.get('opening_source')][:26])])
  a.goto(f'http://127.0.0.1:{srv.server_port}/saved/')
  a.wait_for_selector("#saved-results article")
  assert a.locator("#saved-results article.nn-development-card").count()>0
  assert a.locator("#saved-results article").count()==24
  a.locator('#saved-more').click()
  assert a.locator("#saved-results article").count()>=26
  a.evaluate("""()=>{const k='nextnearby-reviewed-v1',seen=JSON.parse(localStorage[k]);for(const v of Object.values(seen))v.stage='Earlier';localStorage[k]=JSON.stringify(seen)}""")
  a.reload()
  a.wait_for_selector(".has-updates")
  a.locator("#saved-view").select_option("changed")
  a.locator("#mark-reviewed").click()
  assert a.locator(".has-updates").count()==2+int(bool(reports))
  if reports:
   a.locator("#saved-view").select_option("opening")
   assert a.locator("#saved-results article").count()==1
   a.get_by_role("button",name="Remove",exact=True).click()
   assert a.locator("#saved-results article").count()==0
  a.locator("#saved-view").select_option("all")
  assert a.evaluate('document.body.scrollWidth')<=width and not errors
  a.evaluate("""()=>{const k='nextnearby-saved-v1';localStorage.setItem(k,JSON.stringify([...JSON.parse(localStorage[k]),'0'.repeat(32)]))}""")
  a.reload()
  a.wait_for_selector("#saved-results article")
  a.locator("#saved-view").select_option("missing")
  assert a.locator("#saved-results article").count()==1
  assert "does not confirm a closure" in a.locator("#saved-results").inner_text()
  # Keep layout checks independent of the external tile service.
  a.route("https://tile.openstreetmap.org/**", lambda route: route.fulfill(
      content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="#cde"/></svg>'))
  # Exercise actual Leaflet layout before testing its network-failure fallback.
  a.goto(f'http://127.0.0.1:{srv.server_port}/map/')
  a.wait_for_selector("#development-map .leaflet-tile-pane img.leaflet-tile",timeout=20000)
  assert a.locator("#development-map").evaluate("""m=>{const s=getComputedStyle(m);return s.overflow==='hidden'&&s.position==='relative'&&getComputedStyle(m.querySelector('.leaflet-tile-pane')).position==='absolute'}""")
  assert a.evaluate("document.body.scrollWidth")<=width
  a.locator("#map-town").select_option(label="Cary")
  assert a.locator("#map-list button").first.is_visible()
  a.locator("#map-fit").click()
  a.locator("#map-list button").first.click()
  a.wait_for_selector("#development-map .leaflet-popup")
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-reset").click()
  a.route("**/vendor/leaflet-*/leaflet.js",lambda route:route.abort())
  a.goto(f'http://127.0.0.1:{srv.server_port}/map/')
  a.wait_for_selector("#map-list button")
  assert a.locator('#map-list a:text("Project source")').first.get_attribute("href").startswith("https://")
  a.locator("#map-town").select_option(label="Wendell")
  a.locator("#map-query").fill("Culver")
  a.wait_for_timeout(250)
  if any(r["name"]=="Culver's" and r["slug"]=="wendell" for r in reports):
   assert a.locator('#map-list a:text("Opening source")').count()==1
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-reset").click()
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-reports").check()
  assert a.locator("#map-list .map-actions a").count()==min(40,len([r for r in reports if r["id"] in mapped]))
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-reset").click()
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-followed").check()
  assert "Cary" in a.locator("#map-list").inner_text()
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-saved").check()
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-reset").click()
  a.evaluate("localStorage.removeItem('nextnearby-saved-v1')")
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-reset").click()
  a.locator("#map-list .map-actions button").first.click()
  assert a.evaluate("""()=>{const id=JSON.parse(localStorage['nextnearby-saved-v1'])[0];return !!JSON.parse(localStorage['nextnearby-reviewed-v1'])[id]}""")
  if not a.locator("#map-extra-filters").evaluate("e=>e.open"): a.locator("#map-extra-filters summary").click()
  a.locator("#map-saved").check()
  assert a.locator("#map-list .map-actions a").count()==1
  a.locator("#map-list .map-actions button").first.click()
  assert a.locator("#map-list .map-actions a").count()==0
  assert a.evaluate("document.body.scrollWidth")<=width
  assert not errors
  if width==390:
   source=b.new_page(viewport={"width":390,"height":820})
   base=f"http://127.0.0.1:{srv.server_port}"
   source.goto(base+"/search/?town=Cary")
   source.locator("#results .save-project").first.click()
   source.locator("#watches > summary").click()
   source.locator("#save-watch").click()
   source.evaluate('NextNearbyTowns.toggle({slug:"cary",name:"Cary"})')
   assert source.evaluate("""()=>{const id=JSON.parse(localStorage['nextnearby-saved-v1'])[0];return !!JSON.parse(localStorage['nextnearby-reviewed-v1'])[id]}""")
   source.goto(base+"/saved/")
   source.locator("#transfer summary").click()
   with source.expect_download() as dl:
    source.locator("#export-list").click()
   backup=dl.value.path()
   shared=b.new_context(viewport={"width":320,"height":820})
   target=shared.new_page()
   target.set_default_timeout(4000)
   target.goto(base+"/saved/")
   testtab=shared.new_page()
   testtab.set_default_timeout(6000)
   testtab.goto(base+"/search/?town=Cary")
   testtab.locator("#results .save-project").first.click()
   target.wait_for_selector("#saved-results article")
   assert target.locator("#saved-results .has-updates").count()==0
   testtab.locator("#results .save-project").first.click()
   target.wait_for_selector("#saved-results article",state="detached")
   testtab.close()
   target.locator("#transfer summary").click()
   upload=target.locator("#backup-file")
   upload.set_input_files(dict(name="bad.json",mimeType="application/json",buffer=b'{}'))
   target.wait_for_selector('#transfer-status:text("Cannot merge")')
   assert target.locator("#merge-list").is_hidden()
   upload.set_input_files(backup)
   target.wait_for_selector("#merge-list")
   target.evaluate('NextNearbyTowns.toggle({slug:"apex",name:"Apex"})')
   target.locator("#merge-list").click()
   assert "changed" in target.locator("#transfer-status").inner_text()
   upload.set_input_files(backup)
   target.locator("#merge-list").click()
   target.wait_for_selector("#saved-results article")
   assert target.locator("#followed-list .followed-card").count()==2
   assert target.evaluate("document.body.scrollWidth")<=320, target.evaluate("""Array.from(document.querySelectorAll('body *')).filter(e=>e.getBoundingClientRect().right>320).slice(0,12).map(e=>[e.tagName,e.id,e.className,e.getBoundingClientRect().right])""")
   target.goto(base+"/search/#watches")
   target.wait_for_selector("#watch-list article")
   assert target.locator("#watch-list article").count()==1
   target.evaluate("""()=>{const k='nextnearby-searches-v1',w=JSON.parse(localStorage[k]),id=JSON.parse(localStorage['nextnearby-saved-v1'])[0];w[0].seen[id]='Earlier';localStorage[k]=JSON.stringify(w);localStorage['nextnearby-snapshot-v1']=JSON.stringify({towns:['cary'],stages:w[0].seen})}""")
   target.goto(base+"/")
   target.wait_for_selector("#home-updates")
   assert target.locator(".update-badge").inner_text()=="1"
   assert target.evaluate("document.body.scrollWidth")<=320, target.evaluate("""Array.from(document.querySelectorAll('body *')).filter(e=>e.getBoundingClientRect().right>320).slice(0,12).map(e=>[e.tagName,e.id,e.className,e.getBoundingClientRect().right])""")
   watcher=target.context.new_page()
   watcher.goto(base+"/")
   watcher.wait_for_selector("#home-updates")
   target.locator("#home-updates").click()
   target.wait_for_selector("#update-inbox[open]")
   target.wait_for_selector("#update-feed a")
   assert target.locator("#update-feed a").count()==1
   for choice in ("town","alert"):
    target.locator("#update-filter").select_option(choice)
    assert target.locator("#update-feed a").count()==1
   target.locator("#update-filter").select_option("saved")
   assert target.locator("#update-feed a").count()==0
   target.locator("#update-filter").select_option("town")
   target.locator("#update-feed button").click()
   assert target.locator("#update-feed a").count()==0
   target.locator("#update-filter").select_option("alert")
   assert target.locator("#update-feed a").count()==1
   target.locator("#undo-review").click()
   target.locator("#update-filter").select_option("town")
   assert target.locator("#update-feed a").count()==1
   target.locator("#update-filter").select_option("all")
   target.locator("#review-visible").click()
   assert target.locator("#update-feed a").count()==0
   watcher.wait_for_selector("#home-updates",state="hidden",timeout=4000)
   assert watcher.locator(".update-badge").is_hidden()
   watcher.close()
   target.reload()
   target.wait_for_selector("#saved-results article")
   assert target.locator("#update-total").text_content()==""
   target.goto(base+"/search/#town-updates")
   target.wait_for_selector("#town-updates[open]")
   shared.close()
   source.close()
  a.goto(f"http://127.0.0.1:{srv.server_port}/search/")
  a.wait_for_selector("#results h2 a")
  link=a.locator("#results h2 a").first
  ref=link.get_attribute("href")
  initial=a.locator("#results .save-project").first.get_attribute("aria-pressed")
  name=link.inner_text()
  link.click()
  a.wait_for_selector("#project-panel[open]")
  assert a.locator("#project-heading").inner_text()==name
  assert a.locator('#project-panel a:text("Project source")').get_attribute("href").startswith("https://")
  a.locator("#project-panel .project-actions button").first.click()
  assert a.locator("#results .save-project").first.get_attribute("aria-pressed")!=initial
  a.locator("#project-panel .project-actions button").first.click()
  assert a.locator("#results .save-project").first.get_attribute("aria-pressed")==initial
  a.locator(".project-close").click()
  a.wait_for_selector("#project-panel[open]",state="hidden")
  a.goto(f'http://127.0.0.1:{srv.server_port}/search/?q=unrelated'+ref)
  a.wait_for_selector("#project-panel[open]")
  assert a.locator("#project-heading").inner_text()==name
  assert a.locator('#project-panel a:text("Project source")').get_attribute("href").startswith("https://")
  assert a.locator("#project-panel").evaluate("e=>e.scrollWidth<=e.clientWidth")
  a.keyboard.press("Escape")
  a.wait_for_selector("#project-panel[open]",state="hidden")
  for record in projects:
   if not record.get("date_conflict"): continue
   assert not history["months"].get(record["id"])
   a.goto(f'http://127.0.0.1:{srv.server_port}/search/#project='+record["id"])
   panel=a.locator("#project-panel[open]")
   panel.get_by_text(record["name"],exact=True).first.wait_for(timeout=5000)
   detail=panel.inner_text()
   assert "out of sequence" in detail
   for pair in record["date_conflict_pairs"]:
    assert pair["earlier_date"] in detail and pair["later_date"] in detail
   assert panel.evaluate("e=>e.scrollWidth<=e.clientWidth")
  a.close()
 b.close()
srv.shutdown()
srv.server_close()
