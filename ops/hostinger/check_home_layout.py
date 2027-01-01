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
   for w in [320,360,375,390,393,414,430,540,768,999,1000,1024,1280,1366,1440]:
    p.set_viewport_size({'width':w,'height':844})
    p.wait_for_timeout(150)
    assert p.locator(".nn-languages button[lang="+lang+"]").get_attribute("aria-pressed")=="true"
    assert p.locator("body").get_attribute("data-theme")==mode
    errors=p.evaluate('''() => {
    const q=s=>document.querySelector(s).getBoundingClientRect(),errors=[];
    if(document.documentElement.scrollWidth>innerWidth)errors.push("overflow");
    for(const [a,b] of [['.wordmark','#nn-town-count'],['.location-line a','.nn-languages button'],['#global-query','.global-search button']]){
      let x=q(a),y=q(b);if(Math.min(x.right,y.right)-Math.max(x.left,y.left)>1 && Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top)>1)errors.push(a)
    }
    const controls = [...document.querySelectorAll('.premium-header :is(a,button)')].filter(e=>e.offsetWidth);
    for(const e of controls){
      const r=e.getBoundingClientRect();
      if(r.left<0 || r.right>innerWidth+1 || e.scrollWidth>e.clientWidth+2 ||
        !e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)))errors.push(e.innerText);
      for(const other of controls){
        if(e===other)continue;
        const o=other.getBoundingClientRect();
        if(Math.min(r.right,o.right)-Math.max(r.left,o.left)>1 && Math.min(r.bottom,o.bottom)-Math.max(r.top,o.top)>1)errors.push(e.innerText+' overlaps '+other.innerText);
      }
    }
    if(!q('#nn-links a[href="/regions/"]').width) errors.push('missing regions');
    if(innerWidth<1000 && document.querySelector('section#nn-explore #nn-meetings:empty') && q('section#nn-explore h3').height)errors.push('empty meetings');
    if(q('.location-line').height>100)errors.push('location');
    return errors}''')
    if errors:raise AssertionError((w,lang,mode,errors))
  p.close()
 print('Passed 60 homepage layouts')
