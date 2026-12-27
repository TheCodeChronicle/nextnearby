"""Read-only discovery of Town of Zebulon board agenda PDFs. Publishes nothing."""
import json,re,sys,urllib.request
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,unquote
from urllib.robotparser import RobotFileParser

PAGE="https://www.townofzebulon.org/agendas-minutes"
AGENT="NextNearby-source-check"
TOWN_HOSTS={"townofzebulon.org","www.townofzebulon.org"}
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
    try:robots.parse(get("https://www.townofzebulon.org/robots.txt").splitlines())
    except Exception:return False
    return robots.can_fetch(AGENT,PAGE)

def collect(previous=(),get=fetch):
    """Never drops earlier rows: a failed or empty check keeps them."""
    kept={r["url"]:r for r in previous}
    if not permitted(get):return {"status":"not_permitted","documents":list(kept.values())}
    try:found=parse(get(PAGE))
    except Exception as error:return {"status":"source_error","error":type(error).__name__,"documents":list(kept.values())}
    if not found:return {"status":"empty_source","documents":list(kept.values())}
    kept.update({r["url"]:r for r in found})
    return {"status":"available","documents":sorted(kept.values(),key=lambda r:r["date"],reverse=True)}

if __name__=="__main__":
    result=collect();json.dump(result,sys.stdout,indent=1)
    sys.exit(0 if result["status"]=="available" else 1)
