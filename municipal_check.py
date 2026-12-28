"""Bounded read-only check of reviewed public references. No redirects or publishing."""
import json,re,time,urllib.request
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urlsplit,urljoin,unquote
from urllib.robotparser import RobotFileParser
from pathlib import Path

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
    parts=urlsplit(url)
    host=parts.hostname
    if parts.scheme!='https' or parts.netloc!=host or not re.fullmatch(r'[a-z0-9.-]+\.(gov|com|net|org|us)',host or ''):raise ValueError('Invalid URL')
    if host not in policies:
        policies[host]=None
        try:
            doc,mime=raw(urljoin(url,'/robots.txt'),512001)
            if len(doc)>512000 or mime=='text/html':raise ValueError('Unknown policy')
        except HTTPError as e:
            if e.code!=404:raise
            doc=b''
        policy=RobotFileParser()
        policy.parse(doc.decode('utf8','replace').splitlines())
        policies[host]=policy
    policy=policies[host]
    if not policy or not policy.can_fetch(AGENT,url):raise PermissionError()
    delay=max(1,policy.crawl_delay(AGENT) or 0)
    if delay>10:raise PermissionError()
    time.sleep(max(0,last.get(host,0)+delay-time.monotonic()))
    last[host]=time.monotonic()
    try:return raw(url,limit)
    except HTTPError as e:
        if e.code in (401,403,429):policies[host]=None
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
        matches=[]
        for href,label in parser.links:
            u=urlsplit(urljoin(url,href))
            if u.scheme!='https' or u.netloc!=urlsplit(url).netloc:continue
            if re.search(r'agenda|packet|minutes|meeting|\.pdf|planning|project|gis|zoning',u.path+' '+label,re.I):
                path=re.sub('[^a-zA-Z0-9 ./_()-]','',unquote(u.path))[:130]
                if not re.search(r'login|admin|account|token',path,re.I):matches.append(path)
        return [len(matches),list(dict.fromkeys(matches))[:6]]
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

def inspect_formats():
    """Report only public link structure and date formats. Do not print raw HTML."""
    from town_agenda_links import Index,BASE,BOARDS
    for slug in ('red-springs','aberdeen','whispering-pines'):
        base=BASE[slug]
        try:
            page=base+('/Agendas-Minutes' if slug=='red-springs' else BOARDS[slug][0])
            text=checked(page)[0].decode('utf8','replace')
            parser=Index()
            parser.feed(text)
            matched=0
            for href,label in parser.links:
                if not re.search(r'agendadoc|agenda.*minutes|2026 agendas|agenda.pdf',href+' '+label,re.I):continue
                if matched>=4:break
                u=urlsplit(urljoin(base,href))
                if u.netloc!=urlsplit(base).netloc:continue
                from urllib.parse import parse_qsl
                shape=[(k[:12],len(v),v=='agendaDoc') for k,v in parse_qsl(u.query) if k.lower() in ('de','sec','docid','doctype','id')]
                print(slug,re.sub(r'[^a-zA-Z./-]','',u.path)[:45],shape,
                      ' '.join(re.findall(r'(?i)\b(?:agenda|minutes|meeting|work|session|january|february|march|april|may|june|july|august|september|october|november|december|[0-9/,]+)\b',label))[:90])
                matched+=1
            print(slug,'doc markers',text.lower().count('agendadoc'),'links',len(parser.links))
        except Exception as e:print(slug,type(e).__name__)
