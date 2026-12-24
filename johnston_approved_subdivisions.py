"""Extract named approvals from Johnston's official annual subdivision archives.
Review only. Ignore owner, surveyor, developer contact and parcel identifiers.
"""
import json,re,hashlib
from html.parser import HTMLParser
from urllib.request import Request,build_opener,HTTPRedirectHandler
URLS={2026:"https://www.johnstonnc.gov/planning/content.cfm?pageid=89",2025:"https://www.johnstonnc.gov/planning/content.cfm?pageid=90"}
URL=URLS[2026]
MONTHS="January February March April May June July August September October November December".split()
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def fetch(year=2026):
    url=URLS[year]
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"NextNearby public planning archive/1.0"}),timeout=25) as r:
        raw=r.read(2000001)
    if len(raw)>2000000: raise ValueError("Oversized archive")
    return raw.decode("utf-8",errors="replace")
class Archive(HTMLParser):
    def __init__(self,year=2026):
        super().__init__()
        self.year=year
        self.tag=None
        self.buf=[]
        self.active=False
        self.month=None
        self.project=None
        self.rows=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("h1","h2","h3","h4","li"):
            self.tag=tag
            self.buf=[]
    def handle_data(self,data):
        if self.tag: self.buf.append(data)
    def finish_project(self):
        if self.project:
            self.rows.append(self.project)
            self.project=None
    def handle_endtag(self,tag):
        if tag!=self.tag: return
        value=" ".join("".join(self.buf).split())
        self.tag=None
        self.buf=[]
        if tag=="h1":
            self.active=value.casefold()==f"approved subdivisions {self.year}"
        elif self.active and tag=="h2":
            self.finish_project()
            self.month=value if value in MONTHS else None
        elif self.active and tag=="h4" and self.month:
            self.finish_project()
            if value and value.casefold()!="none":
                self.project={"development_name":value,"approval_month":self.month,"approval_year":self.year}
        elif self.project and tag=="li":
            label,sep,text=value.partition(":")
            if not sep: return
            if label.strip().casefold()=="site data":
                lots=re.search(r"\b([\d,]+)\s+lots?\b",text,re.I)
                acres=re.search(r"\b([\d,.]+)\s+acres?\b",text,re.I)
                if lots: self.project["lots"]=int(lots[1].replace(",",""))
                if acres: self.project["acres"]=float(acres[1].replace(",",""))
            elif label.strip().casefold()=="locational data":
                township=re.search(r"\bin\s+(?:the\s+)?([A-Za-z’' -]{1,50})\s+Township\b",text,re.I)
                if township: self.project["township"]=township[1].strip()
def extract(html,year=2026):
    url=URLS[year]
    source=f"johnston-approved-subdivisions-{year}"
    p=Archive(year)
    p.feed(html)
    p.close()
    p.finish_project()
    if not p.active or not p.rows or len(p.rows)>500:
        raise ValueError("Unrecognized archive")
    seen=set()
    output=[]
    for row in p.rows:
        if not 1<=row.get("lots",0)<=10000 or len(row["development_name"])>300:
            raise ValueError("Incomplete project")
        key=hashlib.sha256(row["development_name"].casefold().encode()).hexdigest()
        if key in seen: raise ValueError("Duplicate project requires review")
        seen.add(key)
        output.append(dict(row,source_id=source,source_key=source+":"+key,jurisdiction="Johnston County",provisional_city=None,category="subdivision",stage="planning_approved",evidence_url=url,review_candidate=True,opening_verified=False,publication_allowed=False))
    return output
if __name__=="__main__":
    by_year={year:extract(fetch(year),year) for year in URLS}
    names={year:{r["development_name"].casefold() for r in rows} for year,rows in by_year.items()}
    print(json.dumps({"annual":{year:{"projects":len(rows),"lots":sum(r["lots"] for r in rows)} for year,rows in by_year.items()},"cross_year_name_matches":len(names[2025]&names[2026]),"publication_allowed":False}))
