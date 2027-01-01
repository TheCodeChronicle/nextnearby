"""Owner layout regression, with synthetic content and no private credentials."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(Path(__file__).resolve().parent/"traffic")))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
try:
    with sync_playwright() as p:
        browser=getattr(p,sys.argv[1]).launch()
        for width in (320,390,430,874,1440):
            page=browser.new_page(viewport={"width":width,"height":844},has_touch=width<900,is_mobile=width<900)
            page.route("**/*",lambda route:route.continue_() if route.request.url==base+"/dashboard.html" else route.abort())
            page.goto(base+"/dashboard.html#googleControls")
            assert page.evaluate("workspace")=="seo"
            assert page.locator("#googleConnect").is_hidden()
            assert page.locator('#workspaceNav').is_hidden()
            assert page.locator('#office').is_hidden()
            page.locator('#lockedImport summary').click()
            page.locator('#openOffline').click()
            assert page.locator('#reportImport').is_visible()
            assert page.locator('#office').is_hidden()
            assert page.locator('#dataHealthPanel').is_hidden()
            # Use an isolated synthetic UI state to exercise view switching.
            page.evaluate("""()=>{
                ownerWorkspaceReady=true;
                offlineWorkspace=false;
                el('workspaceNav').hidden=false;
                // Model successful panel loaders, which independently reveal their
                // own content after authorization. The workspace wrapper is separate.
                for(const id of ['office','tipsPanel','dataHealthPanel','securityPanel','seoPanel','filters','visitorGeography','municipalSyncPanel','developmentReviewPanel','trafficFreshness','monthlyHistory'])el(id).hidden=false;
                chooseWorkspace('overview');
            }""")
            page.evaluate("""()=>{
                chooseWorkspace('seo',true);ownerShowTask(1,true);
                const root=el('seoIssues');
                const row={name:'Linden',slug:'linden',total:1,homes:0,business:0,other:1,unclassified:0};
                for(const bad of [null,{locations:2,rows:[row]},{locations:1,rows:[{...row,slug:'../bad'}]}]){
                    townCoverageReview(root,bad);
                    if(!root.textContent.includes('unavailable')||root.querySelector('a'))throw Error('Invalid coverage');
                    root.replaceChildren();
                }
                townCoverageReview(root,{locations:1,rows:[row]});
            }""")
            panel=page.locator('#townCoverageReview')
            panel.locator('summary').nth(1).click()
            assert panel.locator('a').first.get_attribute('href').endswith('/linden/')
            assert panel.locator('button').inner_text()=='Copy towns to review (1)'
            assert panel.evaluate('n=>n.scrollWidth<=n.clientWidth+1')
            page.evaluate("chooseWorkspace('overview')")
            page.evaluate("googleControls(true,true,true)")
            page.locator("#overviewIssues button").filter(has_text="Reconnect Google in Search").click()
            reconnect=page.locator("#googleConnect")
            assert reconnect.is_visible() and reconnect.is_enabled()
            assert reconnect.inner_text()=="Reconnect Google"
            assert page.locator("#seoRefresh").is_hidden()
            assert page.locator("#ownerTaskHeading").inner_text()=="Connect Google"
            assert reconnect.bounding_box()["x"]+reconnect.bounding_box()["width"] <= width+1
            page.evaluate("googleControls(true,true,false)")
            assert not reconnect.is_enabled()
            assert page.locator("#overviewIssues button").filter(has_text="Reconnect Google in Search").count()==0
            page.evaluate("chooseWorkspace('overview')")
            for name in ('business','moderation','quality','security','seo','traffic','geography','recovery','overview'):
                if name not in ('overview','traffic','quality','seo'):
                    page.locator('#ownerMoreToggle').click()
                page.locator(f'[data-owner-tab="{name}"]').click()
                assert page.locator('#workspaceSelect').input_value()==name
                assert page.locator('#ownerMore').is_hidden()
                visible=page.locator('[data-workspace]:visible').count()
                nested=name in ('business','quality','security','seo','traffic','recovery','speed')
                assert visible==(0 if name=='overview' or nested else 1),(width,name,visible)
                if nested:
                    assert page.locator('#ownerTaskList').is_visible()
                    assert page.locator('#ownerTaskList button .owner-task-label').first.evaluate('n=>parseFloat(getComputedStyle(n).fontSize)<=16')
                    page.locator('#ownerTaskList button').first.click()
                    assert page.locator('[data-workspace]:visible').count()==1,(width,name)
                    page.locator('#ownerTaskBack').click()
                    assert page.locator('#ownerTaskList').is_visible()
            page.locator('[data-owner-tab="overview"]').click()
            assert page.locator('#commandDirectory').is_visible()
            if width<=600:
                assert page.locator('#workspaceSelectFallback').is_hidden()
                nav=page.locator('#workspaceNav')
                assert nav.evaluate("n=>getComputedStyle(n).position")=='fixed'
                assert nav.evaluate("n=>Math.abs(n.getBoundingClientRect().bottom-innerHeight)<=2")
                page.locator('#ownerMoreToggle').click()
                assert page.locator('#ownerMore').is_visible()
                assert page.evaluate("el('ownerMore').getBoundingClientRect().bottom<=el('workspaceNav').getBoundingClientRect().top")
                page.keyboard.press('Escape')
                assert page.locator('#ownerMore').is_hidden()
                page.locator('[data-owner-tab="traffic"]').click()
                assert page.locator('[data-owner-tab="traffic"]').get_attribute('aria-current')=='page'
                page.evaluate("window.scrollTo(0,document.scrollingElement.scrollHeight)")
                assert nav.evaluate("n=>Math.abs(n.getBoundingClientRect().bottom-innerHeight)<=2")
                assert page.evaluate("parseFloat(getComputedStyle(document.body).paddingBottom)>=el('workspaceNav').getBoundingClientRect().height")
                page.locator('[data-owner-tab="overview"]').click()
            else:
                page.locator('#workspaceSelectFallback summary').click()
                page.locator('#workspaceSelect').select_option('traffic')
                assert page.locator('[data-owner-tab="traffic"]').get_attribute('aria-current')=='page'
                page.locator('[data-owner-tab="overview"]').click()
            # Exercise the new overview with deterministic aggregate fixtures.
            page.evaluate("""()=>{
                checkedAt=Date.parse('2026-12-24T17:00:00Z');
                updateOverview([
                    ['2026-12-24','view','/','direct',12],
                    ['2026-12-23','view','/','direct',8],
                    ['2026-12-24','browser','/','first',3],
                    ['2026-12-24','browser','/','returning',2],
                    ['2026-12-24','leave','/','10-59s',2],
                    ['2026-12-24','leave','/','1-4m',2],
                    ['2026-12-24','entry','/','google.com',4]
                ],{persistence:'durable'});
                overviewIssue('quality','2 source errors','quality');
            }""")
            assert page.locator('#overviewMetrics strong').all_text_contents()==['12','5','2','≥ 0m 35s']
            assert '8 recorded views' in page.locator('#overviewCompare').inner_text()
            assert page.locator('#overviewTrend .trend-line').count()==7
            extra=page.locator('#overviewTraffic .owner-extra-reports')
            assert not extra.evaluate('n=>n.open')
            extra.locator(':scope > summary').click()
            extra.locator('details').first.locator(':scope > summary').click()
            assert page.locator('#overviewTrend .trend-line b').last.inner_text()=='12'
            assert 'Stored report' in page.locator('#overviewFresh').inner_text()
            details=extra.locator('details').nth(1)
            assert not details.evaluate('n=>n.open')
            details.locator('summary').click()
            assert 'Search' in page.locator('#overviewSources').inner_text()
            assert page.locator('#overviewSources b').inner_text()=='4'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
            page.locator('#overviewIssues button').first.click()
            assert page.locator('#workspaceSelect').input_value()=='quality'
            # Use the real dashboard components, with no credentials or network data.
            page.evaluate("""()=>{
              ownerShowTask(4);
              const root=el('dataHealthCards');
              const detail=document.createElement('div');
              detail.hidden=true;detail.style.gridColumn='1/-1';
              metricLink(root,{sourceQueue:[{area:'Test town',source:'Meeting agendas',priority:1,action:'Check access',review:{note:'Reference only',url:'https://example.org/agenda'}}]},'Urgent repair tasks',1,detail);
              root.append(detail);
            }""")
            metric=page.locator('#dataHealthCards [role="button"]').first
            if width<900: metric.tap()
            else: metric.click()
            opened=page.locator('#dataHealthCards [role="region"]')
            assert opened.is_visible() and opened.locator('article').count()==1
            assert opened.locator('a').get_attribute('href')=='https://example.org/agenda'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
            page.keyboard.press('Escape')
            assert opened.is_hidden() and metric.evaluate('(e)=>e===document.activeElement')
            metric.press('Enter')
            opened.get_by_role('button',name='Close list').click()
            assert opened.is_hidden()
            page.evaluate("el('dataHealthCards').replaceChildren()")
            print('Accuracy controls passed',width)
            page.locator('[data-owner-tab="overview"]').click()
            page.locator('#overviewOpenTraffic').click()
            assert page.locator('#workspaceSelect').input_value()=='traffic'
            page.locator('[data-owner-tab="overview"]').click()
            # Exercise actual page-performance rendering at every viewport.
            page.evaluate("""()=>{
                chooseWorkspace('traffic');
                ownerShowTask(2);
                performanceRows([
                    ['2026-12-24','view','/example-long-page','direct',12],
                    ['2026-12-24','entry','/example-long-page','direct',3],
                    ['2026-12-24','internal','/example-long-page','other',2],
                    ['2026-12-24','outbound','/example-long-page','other',4],
                    ['2026-12-24','leave','/example-long-page','1-4m',2]
                ]);
            }""")
            row=page.locator('#pages tr').first
            assert row.locator('td').count()==7
            assert row.locator('td span:not(.mobileMetricLabel)').all_text_contents()==['12','3','2','4','33.3','2 / 2 · 100.0%']
            assert row.locator('.mobileMetricLabel').count()==6
            if width<=900:
                assert row.locator('.mobileMetricLabel:visible').count()==6
                assert row.evaluate("n=>getComputedStyle(n).display")=="grid"
                assert page.locator('#flow .scroll').evaluate("n=>n.scrollWidth<=n.clientWidth+1"),width
            else:
                assert row.locator('.mobileMetricLabel:visible').count()==0
                assert row.evaluate("n=>getComputedStyle(n).display")=="table-row"
            page.locator('[data-owner-tab="overview"]').click()
            assert page.locator('.command-grid a[href="#speedPanel"]').is_visible()
            assert page.locator('.command-grid a').count()==9
            assert page.locator('.command-grid').evaluate('n=>getComputedStyle(n).gridTemplateColumns.split(" ").length')==(3 if width<=900 else 9)
            assert page.locator('#overviewMetrics').evaluate('n=>getComputedStyle(n).gridTemplateColumns.split(" ").length')==(2 if width<=900 else 4)
            page.locator('#ownerGlobalSearch').fill('Connect Google')
            assert page.locator('#ownerSearchResults').is_visible()
            page.locator('#ownerSearchResults button').filter(has_text='Connect Google').click()
            assert page.locator('#ownerTaskHeading').inner_text()=='Connect Google'
            page.locator('[data-owner-tab="overview"]').click()
            page.locator('#ownerGlobalSearch').fill('')
            # Render tall fixtures into actual CSS containers, without logging in
            # or requesting owner APIs. Never change authentication in the app.
            page.evaluate("""()=>{
              document.querySelectorAll('[hidden]').forEach(n=>n.hidden=false);
              const add=(root,cls,tag='div')=>{let n=document.createElement(tag);n.className=cls;root.append(n);return n};
              const chart=add(document.querySelector('#charts'),'','article');
              const trend=add(document.querySelector('#audience'),'trend');
              const quality=add(document.querySelector('#qualityReview'),'');
              const repair=add(document.querySelector('#sourceRepairQueue'),'source-repair-list');
              const table=add(document.querySelector('#seoTables'),'googleTable');
              const mobile=add(document.querySelector('#seoTables'),'seoMobileCards');
              for(const n of [chart,trend,quality,repair,table,mobile,...['#entries','#seoIssues','#dataHealthAreas','#tipsRows','#flow .scroll'].map(s=>document.querySelector(s))]){
                const inner=add(n,'');inner.style.height='1000px';inner.textContent='Synthetic layout fixture';
              }
            }""")
            result=page.evaluate("""()=>{
              const selectors=['#charts article','#entries','#audience .trend','#seoIssues','#dataHealthAreas','#qualityReview>div','#tipsRows','.source-repair-list','#flow .scroll','#seoTables .googleTable','.heat'];
              return {containers:selectors.flatMap(s=>Array.from(document.querySelectorAll(s)).filter(n=>n.getClientRects().length).map(n=>({selector:s,overflow:getComputedStyle(n).overflowY,max:getComputedStyle(n).maxHeight,scroll:n.scrollHeight-n.clientHeight}))),pageHeight:document.scrollingElement.scrollHeight,windowHeight:innerHeight}
            }""")
            if width<=900:
                assert result["pageHeight"]>result["windowHeight"],(width,result)
                for item in result["containers"]:
                    assert item["max"]=="none" and item["overflow"] not in ("auto","scroll") and item["scroll"]<=2,(width,item)
                page.evaluate("window.scrollTo(0,document.scrollingElement.scrollHeight)")
                assert page.evaluate("window.scrollY")>0,width
            else:
                assert page.locator("#entries").evaluate("n=>getComputedStyle(n).maxHeight")=="540px"
            page.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()
