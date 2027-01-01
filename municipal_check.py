"""Bounded read-only check of reviewed public references. No redirects or publishing."""
import json,re,time,urllib.request
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urlsplit,urljoin,unquote
from urllib.robotparser import RobotFileParser
from pathlib import Path
from source_retry import retry_source

AGENT='NextNearby-source-check'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def raw(url,limit):
    req=urllib.request.Request(url,headers={'User-Agent':AGENT})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=10) as r:
        return r.read(limit),r.headers.get_content_type()

policies={}
last={}
def checked(url,limit=2000000):
    return retry_source(lambda target: _attempt(target, limit), url, time.sleep)[0]

def _attempt(url,limit):
    parts=urlsplit(url)
    host=parts.hostname
    if parts.scheme!='https' or parts.netloc!=host or not re.fullmatch(r'[a-z0-9.-]+\.(gov|com|net|org|us)',host or ''):raise ValueError('Invalid URL')
    if host not in policies:
        try:
            doc,mime=raw(urljoin(url,'/robots.txt'),512001)
            if len(doc)>512000 or mime=='text/html':
                policies[host]='unknown'
                raise ValueError('Unknown policy')
        except HTTPError as e:
            if e.code in (401,403,429) or (e.headers and e.headers.get('Retry-After')):policies[host]=None
            if e.code!=404:raise
            doc=b''
        policy=RobotFileParser()
        policy.parse(doc.decode('utf8','replace').splitlines())
        policies[host]=policy
    policy=policies[host]
    if policy=='unknown':raise ValueError('Unknown policy')
    if not policy or not policy.can_fetch(AGENT,url):raise PermissionError()
    delay=max(1,policy.crawl_delay(AGENT) or 0)
    if delay>10:raise PermissionError()
    time.sleep(max(0,last.get(host,0)+delay-time.monotonic()))
    last[host]=time.monotonic()
    try:return raw(url,limit)
    except HTTPError as e:
        if e.code in (401,403,429) or (e.headers and e.headers.get('Retry-After')):policies[host]=None
        raise

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.active=None
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.active=[dict(attrs).get('href') or '','']
    def handle_data(self,data):
        if self.active:self.active[1]+=data
    def handle_endtag(self,tag):
        if tag=='a' and self.active:
            self.links.append(tuple(self.active))
            self.active=None

def status(url,doc=False):
    try:
        body,mime=checked(url,8192 if doc else 2000000)
        if doc:return 'pdf-header' if body.startswith(b'%PDF-') and mime=='application/pdf' else 'not-pdf'
        parser=Links()
        parser.feed(body.decode('utf8','replace'))
        if (b'juniperMeetings' in body and b'Loading agendas and minutes' in body
                and not any('.pdf' in href.lower() for href,_ in parser.links)):
            return 'dynamic-index-review'
        matches=[]
        for href,label in parser.links:
            u=urlsplit(urljoin(url,href))
            if u.scheme!='https' or u.netloc!=urlsplit(url).netloc:continue
            if re.search(r'agenda|packet|minutes|meeting|\.pdf|planning|project|gis|zoning',u.path+' '+label,re.I):
                path=re.sub('[^a-zA-Z0-9 ./_()-]','',unquote(u.path))[:130]
                if not re.search(r'login|admin|account|token',path,re.I):matches.append(path)
        return [len(matches),list(dict.fromkeys(matches))[:6]]
    except ValueError as e:
        return 'policy-unavailable' if str(e)=='Unknown policy' else 'invalid-source'
    except PermissionError:return 'access-restricted'
    except Exception as e:return str(getattr(e,'code',type(e).__name__))

def main():
    refs=json.loads(Path('traffic/municipal-review.json').read_text())
    for i,row in enumerate(refs['rows']):
        url=row['url']
        if not url or row['area'] in ('Zebulon','Durham') or '.pdf' in url.lower():continue
        print('CHECK',i,json.dumps(status(url)),flush=True)
    for item in json.loads(Path('apex-references.json').read_text()):
        print('APEX',item['id'],status(item['target'],True),flush=True)
if __name__=='__main__':main()
