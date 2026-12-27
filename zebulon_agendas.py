"""Read-only discovery of Town of Zebulon board agenda PDFs. Publishes nothing."""
import json,re,sys,urllib.request
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,unquote
from urllib.robotparser import RobotFileParser

PAGE="https://townofzebulonnc.sites.thrillshare.com/documents/government/agendas-and-minutes/23313799"
AGENT="NextNearby-source-check"
TOWN_HOSTS={urlsplit(PAGE).hostname,"townofzebulon.org","www.townofzebulon.org"}
FILE_HOST="files-backend.assets.thrillshare.com"
DATE=re.compile(r"(?<!\d)(\d{1,2})[.\-_ ](\d{1,2})[.\-_ ](20\d\d)(?!\d)")

class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.found=[]
    def handle_starttag(self,tag,attrs):
        href=dict(attrs).get("href")
        if tag=="a" and href:self.found.append(href)

def allowed(url):
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc not in TOWN_HOSTS|{FILE_HOST}:return False
    if u.query not in ("","disposition=inline","disposition=attachment"):return False
    if ".." in unquote(u.path) or any(ord(c)<32 for c in unquote(url)):return False
    if u.hostname in TOWN_HOSTS:return True
    return u.hostname==FILE_HOST and u.path.startswith("/documents/asset/uploaded_file/5888/")

def parse(html,base=PAGE):
    links=Links();links.feed(html);rows={}
    for href in links.found:
        try:url=urljoin(base,href);name=unquote(urlsplit(url).path.rsplit("/",1)[-1])
        except ValueError:continue
        if not re.search("agenda|packet|minutes",name,re.I):continue
        if not allowed(url) or not name.lower().endswith(".pdf"):continue
        match=DATE.search(name)
        if not match:continue
        try:day=date(int(match[3]),int(match[1]),int(match[2])).isoformat()
        except ValueError:continue
        kind="minutes" if "minutes" in name.lower() else "agenda"
        rows[url]={"town":"Zebulon","date":day,"kind":kind,"title":name[:-4],"url":url,"meeting_confirmed":False}
    return sorted(rows.values(),key=lambda r:(r["date"],r["url"]),reverse=True)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def fetch(url):
    if not allowed(url):raise ValueError("Unexpected host")
    request=urllib.request.Request(url,headers={"User-Agent":AGENT})
    with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
        data=response.read(3_000_001)
        if len(data)>3_000_000:raise ValueError("Page too large")
        return data.decode("utf-8","replace")

def permitted(get=fetch):
    robots=RobotFileParser()
    try:robots.parse(get(urljoin(PAGE,"/robots.txt")).splitlines())
    except Exception as exc:
        print("Robots policy unavailable",type(exc).__name__,getattr(exc,"code",""),file=sys.stderr)
        return False
    ok=robots.can_fetch(AGENT,PAGE)
    if not ok:print("Robots policy disallows this request",file=sys.stderr)
    return ok

def collect(previous=(),get=fetch):
    """Never drops earlier rows: a failed or empty check keeps them."""
    kept={r["url"]:r for r in previous}
    if not permitted(get):return {"status":"not_permitted","documents":list(kept.values())}
    try:found=parse(get(PAGE))
    except Exception as error:return {"status":"source_error","error":type(error).__name__,"documents":list(kept.values())}
    if not found:return {"status":"empty_source","documents":list(kept.values())}
    kept.update({r["url"]:r for r in found})
    return {"status":"available","documents":sorted(kept.values(),key=lambda r:r["date"],reverse=True)}

def rendered(url):
    if url!=PAGE:return fetch(url)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(service_workers="block",user_agent=AGENT)
        def guard(route):
            req=route.request
            host=urlsplit(req.url).hostname
            if (req.method=="GET" and req.url.startswith("https://") and
                (host==urlsplit(PAGE).hostname or host=="apptegy.net" or
                 (host or "").endswith((".apptegy.net",".thrillshare.com",".apptegy.us"))) and
                req.resource_type in ("document","script","xhr","fetch") and
                (req.resource_type!="document" or req.url==PAGE)):
                return route.continue_()
            return route.abort()
        page.route("**/*",guard)
        response=page.goto(PAGE,wait_until="domcontentloaded",timeout=30000)
        if not response or not response.ok or page.url!=PAGE:raise ValueError("Document index unavailable")
        page.wait_for_timeout(6000)
        html=page.content()
        print("Directory links",page.locator("a[href*='/documents/']").count(),"PDF links",page.locator("a[href*='.pdf']").count(),file=sys.stderr)
        browser.close()
        return html

if __name__=="__main__":
    result=collect(get=rendered if "--render" in sys.argv else fetch);json.dump(result,sys.stdout,indent=1)
    sys.exit(0 if result["status"]=="available" else 1)
