"""Johnston public commercial permit search, with conservative field allowlisting."""
from html.parser import HTMLParser
from datetime import datetime,timedelta
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.robotparser import RobotFileParser
import re

ENDPOINT="https://www.johnstonnc.gov/insp/worktypelookupbydate.cfm"
AGENT="WakeWatchPublicRecords/1.0"
CATEGORIES=("COMMERCIAL","CHANGE OF TENANT","CHANGE OF OCCUPANCY","FIT UP FOR EXISTING COMMERCIAL")
class PermitRows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.row=None
        self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr": self.row=[]
        if tag in ("td","th") and self.row is not None: self.cell=[]
    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell=None
        if tag=="tr" and self.row is not None:
            self.rows.append(self.row)
            self.row=None

def parse_permits(raw,category,today):
    if category not in CATEGORIES: raise ValueError("Unsupported work type")
    parser=PermitRows()
    parser.feed(raw)
    # Repeated labels delimit individual permits. Unknown fields are discarded.
    blocks=[]
    current={}
    for row in parser.rows:
        if len(row)!=2: continue
        label=row[0].lower().strip(" :")
        if label not in ("permit number","permit date","township"): continue
        if label in current:
            blocks.append(current)
            current={}
        current[label]=row[1]
    if current: blocks.append(current)
    records=[]
    for b in blocks:
        ref=b.get("permit number","")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 /-]{1,40}",ref): continue
        try:
            issued=datetime.strptime(b.get("permit date",""),"%m/%d/%Y").date()
        except ValueError: continue
        if not today-timedelta(days=30)<=issued<=today: continue
        township=b.get("township","")
        if not re.fullmatch(r"[A-Za-z .-]{1,60}",township): township=""
        records.append({"key":"johnston:"+ref.lower(),"name":"Commercial permit "+ref,
            "number":ref,"source_id":ref,"source_adapter":"johnston_permits",
            "status":"Status unknown","group":"other","type":"Commercial permit",
            "kind":"Commercial permit lead","description":category.title()+". Permit date: "+issued.isoformat()+". "+("Reported township: "+township+". " if township else "")+"Tenant, municipal jurisdiction and opening not verified.",
            "link":ENDPOINT.replace("worktypelookupbydate","Worktypelookup"),
            "link_label":"Official county permit search",
            "dates":dict.fromkeys(("proposed","approved","construction_start","completed"))})
    if not records: raise RuntimeError("No validated permit rows; response requires review")
    return records

def fetch_johnston(today):
    robots=RobotFileParser("https://www.johnstonnc.gov/robots.txt")
    robots.read()
    if not robots.can_fetch(AGENT,ENDPOINT): raise RuntimeError("Automated access disallowed")
    # Start with the one category whose live result layout has been diagnosed.
    category="COMMERCIAL"
    payload=urlencode({"worktypelist":category,"BeginDate":(today-timedelta(days=30)).strftime("%m/%d/%Y"),"EndDate":(today+timedelta(days=1)).strftime("%m/%d/%Y"),"PermitSearch":"Search"}).encode()
    with urlopen(Request(ENDPOINT,data=payload,headers={"User-Agent":AGENT}),timeout=20) as response:
        raw=response.read(2000001)
    if len(raw)>2000000: raise RuntimeError("Response size limit")
    return parse_permits(raw.decode("utf-8","replace"),category,today)
