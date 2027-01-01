"""Repeatable synthetic browser measurements against a local public build."""
import os
import functools
import json
import statistics
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    parser.add_argument("--production",action="store_true",help="Measure fixed public production origin")
    args=parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(ROOT/"docs")))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base = "https://www.explorenextnearby.com" if args.production else "http://127.0.0.1:"+str(server.server_port)
    samples=[]
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv("NN_CHROMIUM"))
            for width in (390,1440):
                for route,selector in (("/","h1"),("/search/","#results article")):
                    runs=[]
                    repeat_runs=[]
                    for _ in range(3):
                        context=browser.new_context(viewport={"width":width,"height":820}, is_mobile=width==390, has_touch=width==390, device_scale_factor=2 if width==390 else 1, service_workers="block", extra_http_headers={"DNT":"1","Sec-GPC":"1"})
                        try:
                            context.add_init_script("""()=>{
                              const metrics=window.nnSyntheticVitals={lcpMs:null,cls:null};
                              let first=null,last=null,sum=0;
                              if(PerformanceObserver.supportedEntryTypes.includes('largest-contentful-paint')){
                                new PerformanceObserver(list=>{for(const e of list.getEntries())metrics.lcpMs=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});
                              }
                              if(PerformanceObserver.supportedEntryTypes.includes('layout-shift')){
                                metrics.cls=0;
                                new PerformanceObserver(list=>{for(const e of list.getEntries()){
                                  if(e.hadRecentInput)continue;
                                  if(first===null||e.startTime-last>=1000||e.startTime-first>=5000){first=e.startTime;sum=0}
                                  last=e.startTime;sum+=e.value;metrics.cls=Math.max(metrics.cls,sum);
                                }}).observe({type:'layout-shift',buffered:true});
                              }
                            }""")
                            page=context.new_page()
                            # Playwright routing disables HTTP caching; block analytics via CDP instead.
                            session=context.new_cdp_session(page)
                            session.send("Network.enable")
                            session.send("Network.setBlockedURLs",{"urls":["https://nextnearby-traffic.onrender.com/*","https://owner.explorenextnearby.com/*"]})
                            response=page.goto(base+route,wait_until="domcontentloaded",timeout=60000)
                            if response is None or not response.ok:
                                raise AssertionError("Benchmark URL unavailable: "+route)
                            if args.production and not page.url.startswith(base+"/"):
                                raise AssertionError("Unexpected production redirect")
                            page.locator(selector).first.wait_for(timeout=15000)
                            timing=page.evaluate("""()=>({readyMs:performance.now(),domContentLoadedMs:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,resourceBytes:performance.getEntriesByType('resource').reduce((n,r)=>n+r.transferSize,0),projectsRequested:performance.getEntriesByType('resource').some(r=>r.name.endsWith('/search/projects.json'))})""")
                            if route=="/" and timing["projectsRequested"]:
                                raise AssertionError("Homepage eagerly loaded search dataset")
                            if route=="/search/":
                                query=page.locator("#project-query")
                                query.fill("")
                                elapsed=page.evaluate("""()=>{const q=document.querySelector('#project-query');const start=performance.now();q.value='zebulon';q.dispatchEvent(new Event('input',{bubbles:true}));return performance.now()-start;}""")
                                timing["queryHandlerMs"]=elapsed
                                page.locator("#results article").first.wait_for()
                            timing["navigationResponseMs"]=page.evaluate("()=>performance.getEntriesByType('navigation')[0].responseStart")
                            timing["horizontalOverflow"]=page.evaluate("()=>document.documentElement.scrollWidth>window.innerWidth+2")
                            # Observe a fixed post-load interval; these are synthetic snapshots, not field CWV.
                            page.wait_for_load_state("load",timeout=60000)
                            page.wait_for_timeout(1000)
                            timing["syntheticVitals"]=page.evaluate("()=>window.nnSyntheticVitals")
                            runs.append(timing)
                            response=page.goto(base+route,wait_until="domcontentloaded",timeout=60000)
                            if response is None or not response.ok:
                                raise AssertionError("Repeat benchmark URL unavailable: "+route)
                            page.locator(selector).first.wait_for(timeout=15000)
                            page.wait_for_load_state("load",timeout=60000)
                            page.wait_for_timeout(1000)
                            repeat_runs.append(page.evaluate("""()=>({readyMs:performance.now(),resourceBytes:performance.getEntriesByType('resource').reduce((n,r)=>n+r.transferSize,0),syntheticVitals:window.nnSyntheticVitals,cachedResources:performance.getEntriesByType('resource').filter(r=>r.transferSize===0&&r.decodedBodySize>0).length,navigationResponseMs:performance.getEntriesByType('navigation')[0].responseStart})"""))

                        finally:
                            context.close()
                    samples.append({"width":width,"route":route,"runs":runs,"repeatRuns":repeat_runs,"medianRepeatReadyMs":round(statistics.median(r["readyMs"] for r in repeat_runs),2),"medianRepeatResourceBytes":round(statistics.median(r["resourceBytes"] for r in repeat_runs),2),"medianReadyMs":round(statistics.median(r["readyMs"] for r in runs),2),"medianQueryHandlerMs":round(statistics.median(r["queryHandlerMs"] for r in runs),2) if route=="/search/" else None})
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    # Advisory thresholds, deliberately above the initial measured baseline.
    # Data growth and shared CI variability need investigation, not automatic rollback.
    budgets={"/":{"resourceBytes":350000,"readyMs":500},"/search/":{"resourceBytes":2300000,"readyMs":750,"queryHandlerMs":25}}
    warnings=[]
    for sample in samples:
        for metric,limit in budgets[sample["route"]].items():
            actual=statistics.median(r[metric] for r in sample["runs"])
            if actual>limit:
                warnings.append({"route":sample["route"],"width":sample["width"],"metric":metric,"median":round(actual,2),"budget":limit})
    report={"scope":("Production Chromium synthetic measurements from a CI runner; not real-user Core Web Vitals" if args.production else "Local Chromium synthetic measurements; not production network speeds or real-user Core Web Vitals"),"samples":samples,"advisoryBudgets":budgets,"warnings":warnings}
    for sample in samples:
        if any(r["horizontalOverflow"] for r in sample["runs"]):
            warnings.append({"route":sample["route"],"width":sample["width"],"metric":"horizontalOverflow","median":1,"budget":0})
    for warning in warnings:
        print("::warning::Performance budget exceeded: "+json.dumps(warning))
    print(json.dumps(report,indent=2))
    Path(args.output).write_text(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
