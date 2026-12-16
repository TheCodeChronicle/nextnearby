"""Discover public announcement headlines through publisher-provided RSS.
Candidates are not automatically promoted to business listings.
"""
import json, re, html, urllib.request, urllib.parse, urllib.robotparser
from pathlib import Path
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
import render
from public_api import EXCLUDED

ROOT=Path(__file__).resolve().parent
SOURCES={
    "Triangle Food Blog":"https://trianglefoodblog.com/feed/",
    "JoCo Report":"https://jocoreport.com/feed/",
    "QSR Magazine":"https://www.qsrmagazine.com/feed/",

}
AGENT="WakeWatchPublicRecords/1.0"
SIGNAL=re.compile(r"\b(?:opening|opens|opened|coming soon|coming to|new location|new restaurant|new store|expansion|breaks ground|groundbreaking|new retail|new lease|grand opening|ribbon cutting|set to open|plans to open|will open|first location|second location|relocates|coming this|coming next)\b",re.I)
LOCAL=re.compile(r"\b(?:Raleigh|Durham|Cary|Fuquay[- ]Varina|Holly Springs|Morrisville|Knightdale|Wendell|Zebulon|Rolesville|Wake Forest|Garner|Chapel Hill|Carrboro|Hillsborough|Pittsboro|Smithfield|Clayton|Sanford|Lillington|Angier|Archer Lodge|Four Oaks|Apex|Coats|Dunn|Benson|Kenly|Selma|Broadway|Durham County|Chatham County|Johnston County|Harnett County|Lee County|Orange County|Wake County|Research Triangle)\b",re.I)
# National feeds require regional evidence for ambiguous place names.
REGIONAL=re.compile(r"\b(?:North Carolina|N\.?C\.?|Research Triangle|Raleigh-Durham|Fuquay[- ]Varina|Harnett County|Johnston County|Wake County)\b",re.I)
def local_headline(title,source):
    if not LOCAL.search(title): return False
    if source=="QSR Magazine" and not REGIONAL.search(title):
        return False
    return True

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
    def handle_data(self,s): self.parts.append(s)
def plain(s):
    p=Links()
    p.feed(s or "")
    return " ".join(" ".join(p.parts).split())
def fetch(url):
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or not u.hostname: raise ValueError("HTTPS required")
    req=urllib.request.Request(url,headers={"User-Agent":AGENT})
    with urllib.request.urlopen(req,timeout=15) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname != u.hostname:
            raise RuntimeError("Cross-host redirect requires review")
        data=r.read(2_000_001)
    if len(data)>2_000_000: raise RuntimeError("Feed size limit")
    return data
def permitted(url):
    u=urllib.parse.urlsplit(url)
    rp=urllib.robotparser.RobotFileParser()
    try:
        data=fetch(u.scheme+"://"+u.netloc+"/robots.txt")
        rp.parse(data.decode("utf-8","replace").splitlines())
    except urllib.error.HTTPError as e:
        if e.code==404: return True
        raise
    return rp.can_fetch(AGENT,url)
def parse_feed(raw,source,now):
    # Normalize HTML-only named entities often embedded in WordPress RSS.
    # Preserve the five XML entities and never resolve external entities.
    # Remove declarations from the XML prolog only; never resolve DTD entities.
    # A declaration-like string inside CDATA is harmless and must not reject RSS.
    start=re.search(br"<(?:rss\b|feed\b|[\w-]+:feed\b)",raw,re.I)
    if start and re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b",raw[:start.start()],re.I):
        raise ValueError("DTD/entity declarations are not accepted")
    def repair_entity(m):
        name=m.group(1).decode("ascii")
        if name in {"amp","lt","gt","quot","apos"}: return m.group(0)
        decoded=html.unescape("&"+name+";")
        if decoded=="&"+name+";": return b"&amp;"+m.group(1)+b";"
        return "".join("&#"+str(ord(c))+";" for c in decoded).encode("ascii")
    raw=re.sub(br"&([A-Za-z][A-Za-z0-9]+);",repair_entity,raw)
    try:
        root=ET.fromstring(raw)
    except ET.ParseError:
        # Salvage only individually well-formed RSS items, never malformed content.
        if not re.search(br"<rss\b",raw,re.I) or re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b",raw,re.I):
            raise
        root=ET.Element("rss")
        channel=ET.SubElement(root,"channel")
        # Restrict fallback to metadata fields; discard descriptions and embedded HTML.
        for fragment in re.findall(br"<item\b[^>]*>(.*?)</item\s*>",raw,re.I|re.S):
            item=ET.Element("item")
            for tag in (b"title",b"link",b"pubDate"):
                matches=re.findall(br"<"+tag+br"(?:\s[^>]*)?>(.*?)</"+tag+br"\s*>",fragment,re.I|re.S)
                if len(matches)!=1: break
                try:
                    field=ET.fromstring(b"<"+tag+b">"+matches[0]+b"</"+tag+b">")
                except ET.ParseError: break
                item.append(field)
            if len(item)==3: channel.append(item)
        if not len(channel): raise
        print(source,"RSS recovery: metadata-only items",len(channel))
    if root.tag!="rss" and not root.tag.endswith("}feed"):
        raise ValueError("Not RSS or Atom")
    out=[]
    for item in root.findall("./channel/item")+root.findall("{*}entry"):
        title=plain(item.findtext("title") or item.findtext("{*}title"))
        link=item.findtext("link")
        if not link:
            el=item.find("{*}link")
            link=el.get("href") if el is not None else ""
        date_text=item.findtext("pubDate") or item.findtext("{*}published") or item.findtext("{*}updated")
        try:
            try: dt=parsedate_to_datetime(date_text)
            except Exception: dt=datetime.fromisoformat(date_text.replace("Z","+00:00"))
            if dt.tzinfo is None: continue
            dt=dt.astimezone(timezone.utc)
        except Exception: continue
        if not now-timedelta(days=90)<=dt<=now+timedelta(days=1): continue
        if not title or len(title)>250 or not SIGNAL.search(title) or not local_headline(title,source) or EXCLUDED.search(title): continue
        u=urllib.parse.urlsplit(link or "")
        if u.scheme!="https" or not u.hostname: continue
        out.append({"source":source,"headline":title,"url":link,"published":dt.date().isoformat(),"status":"unreviewed"})
    return out

COMMERCE_INDEX="https://www.commerce.nc.gov/news/press-releases"
COMMERCE_SIGNAL=re.compile(r"\b(?:expansion|expands|new facility|new plant|manufacturing plant|new jobs|create \d+ jobs|invest|selects)\b",re.I)
COMMERCE_DATE=re.compile(r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+[A-Za-z]+\s+\d{1,2},\s+20\d{2}\b")
class CommerceIndex(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading=False
        self.current=None
        self.rows=[]
    def handle_starttag(self,tag,attrs):
        if tag=="h2":
            self.finish()
            self.heading=True
            self.current={"title":[],"body":[],"url":None}
        elif tag=="a" and self.heading and self.current:
            href=dict(attrs).get("href","")
            url=urllib.parse.urljoin(COMMERCE_INDEX,href)
            u=urllib.parse.urlsplit(url)
            if u.scheme=="https" and u.hostname=="www.commerce.nc.gov" and re.match(r"/news/press-releases/\d{4}/",u.path):
                self.current["url"]=url
    def handle_endtag(self,tag):
        if tag=="h2": self.heading=False
    def handle_data(self,data):
        if self.current:
            self.current["title" if self.heading else "body"].append(data)
    def finish(self):
        if self.current and self.current["url"]: self.rows.append(self.current)
        self.current=None

def parse_commerce_index(raw,now):
    p=CommerceIndex()
    p.feed(raw.decode("utf-8","replace"))
    p.finish()
    if not p.rows: raise RuntimeError("Commerce index structure not recognized")
    rows=[]
    for record in p.rows:
        title=" ".join(" ".join(record["title"]).split())
        body=" ".join(" ".join(record["body"]).split())
        match=COMMERCE_DATE.search(body)
        if not match: continue
        dt=datetime.strptime(match.group(),"%A, %B %d, %Y").date()
        if not (now.date()-timedelta(days=90)<=dt<=now.date()): continue
        if not LOCAL.search(title) or not COMMERCE_SIGNAL.search(title) or EXCLUDED.search(title+" "+body): continue
        rows.append({"source":"NC Commerce","headline":title,"url":record["url"],"published":dt.isoformat(),"status":"unreviewed"})
    return rows

def fetch_commerce(now):
    rows={}
    for page in range(5):
        url=COMMERCE_INDEX+("?page="+str(page) if page else "")
        if not permitted(url): raise PermissionError("Commerce robots policy")
        for row in parse_commerce_index(fetch(url),now): rows[row["url"]]=row
    return list(rows.values())


def main():
    now=datetime.now(timezone.utc)
    path=ROOT/"data"/"announcement-leads.json"
    previous=json.loads(path.read_text()) if path.exists() else {}
    items={r["url"]:r for r in previous.get("items",[]) if r.get("published","") >= (now-timedelta(days=90)).date().isoformat()}
    health={"NC Commerce":{"status":"not_connected","count":0,"note":"Official press release index verified; structured extraction pending.","manual_url":"https://www.commerce.nc.gov/news/press-releases"}}
    try:
        rows=fetch_commerce(now)
        items.update({r["url"]:r for r in rows})
        health["NC Commerce"]={"status":"available" if rows else "empty_source","count":len(rows),"manual_url":COMMERCE_INDEX}
    except PermissionError:
        health["NC Commerce"]["note"]="Automated access disallowed by robots policy."
    except Exception as e:
        health["NC Commerce"]["status"]="source_error"
        health["NC Commerce"]["note"]="Press release index extraction requires review."
        print("NC Commerce",type(e).__name__,str(e)[:150])
    for name,url in SOURCES.items():
        try:
            if not permitted(url):
                health[name]={"status":"not_connected","count":0,"note":"Publisher robots policy disallows retrieval."}
                continue
            rows=parse_feed(fetch(url),name,now)
            items.update({r["url"]:r for r in rows})
            health[name]={"status":"available" if rows else "empty_source","count":len(rows)}
        except Exception as e:
            health[name]={"status":"source_error","count":0}
            if name=="Triangle Food Blog":
                health[name]["manual_url"]="https://trianglefoodblog.com/"
                health[name]["note"]="Weekly article index accessible for manual review; RSS extraction failed."
            print(name,type(e).__name__,str(e)[:150])
    result={"generated":now.isoformat(),"sources":health,"items":sorted(items.values(),key=lambda x:x["published"],reverse=True)}
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,indent=2))
    target=ROOT/"docs"/"announcement-leads"
    target.mkdir(parents=True,exist_ok=True)
    cards="".join(f'<article class="card"><p class="sub">{render.esc(r["source"])} · {render.esc(r["published"])}</p><h3><a href="{render.esc(r["url"])}">{render.esc(r["headline"])}</a></h3><p>Unreviewed announcement; location and opening status require confirmation.</p></article>' for r in result["items"])
    (target/"index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Announcement leads</title><style>{render.CSS}</style></head><body><div class="wrap"><header><p><a href="../">All towns</a></p><h1>Announcement leads</h1><p class="lede">Recent public headlines for review. These are not verified openings or municipal records.</p></header>{cards or "<p>No qualifying headlines in the current cache.</p>"}</div></body></html>')
    print("Announcement sources:",health,"cached leads:",len(items))
if __name__=="__main__": main()
