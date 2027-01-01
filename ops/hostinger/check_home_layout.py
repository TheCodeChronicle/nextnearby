"""Run with the base and www release ZIP paths. No page requests leave the test."""
from playwright.sync_api import sync_playwright
from zipfile import ZipFile
import mimetypes,sys
from urllib.parse import urlsplit
a,b=map(ZipFile,sys.argv[1:])
def route(r):
 n=urlsplit(r.request.url).path[1:]
 if not n or n.endswith('/'):n+='index.html'
 if n not in a.NameToInfo and n not in b.NameToInfo:return r.abort()
 r.fulfill(body=(b if n in b.NameToInfo else a).read(n),content_type=mimetypes.guess_type(n)[0] or 'text/plain')
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium')
 for mode in ['dark','light']:
  p=browser.new_page(viewport={'width':390,'height':844})
  p.route('**/*',route)
  p.add_init_script("localStorage.setItem('nextnearby-theme','"+mode+"')")
  p.goto('https://www.explorenextnearby.com/')
  for lang in ['en','es']:
   if lang=='es':p.locator('.nn-languages button[lang=es]').click(timeout=3000)
   for w in [320,375,390,430,768,1024,1280,1440]:
    p.set_viewport_size({'width':w,'height':844})
    p.wait_for_timeout(150)
    assert p.locator(".nn-languages button[lang="+lang+"]").get_attribute("aria-pressed")=="true"
    assert p.locator("body").get_attribute("data-theme")==mode
    errors=p.evaluate('''() => {
    const q=s=>document.querySelector(s).getBoundingClientRect(),errors=[];
    if(document.documentElement.scrollWidth>innerWidth)errors.push("overflow");
    for(const [a,b] of [['.wordmark','#nn-town-count'],['#nn-links','#nn-lead'],['.location-line a','.nn-languages button'],['#global-query','.global-search button']]){
      let x=q(a),y=q(b);if(Math.min(x.right,y.right)-Math.max(x.left,y.left)>1 && Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top)>1)errors.push(a)
    }
    if(q('.location-line').height>100)errors.push('location');
    return errors}''')
    if errors:raise AssertionError((w,lang,mode,errors))
  p.close()
 print('Passed 32 homepage layouts')
