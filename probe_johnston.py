"""Inspect public permit search form metadata; do not submit or retain applicant data."""
from html.parser import HTMLParser
from urllib.request import urlopen, Request
import json
class Forms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms=[]
        self.current=None
        self.select=None
        self.option=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="form":
            self.current={"action":a.get("action"),"method":a.get("method","get"),"fields":[]}
            self.forms.append(self.current)
        if self.current is not None and tag in ("input","select"):
            field={"tag":tag,"name":a.get("name"),"type":a.get("type")}
            self.current["fields"].append(field)
            if tag=="select":
                field["options"]=[]
                self.select=field
        if tag=="option" and self.select is not None:
            self.option={"value":a.get("value"),"label":""}
            self.select["options"].append(self.option)
    def handle_data(self,data):
        if self.option is not None: self.option["label"]+=data.strip()
    def handle_endtag(self,tag):
        if tag=="option": self.option=None
        if tag=="select": self.select=None; self.option=None
        if tag=="form": self.current=None; self.select=None; self.option=None
if __name__=="__main__":
    url="https://www.johnstonnc.gov/insp/Worktypelookup.cfm"
    with urlopen(Request(url,headers={"User-Agent":"WakeWatchPublicRecords/1.0"}),timeout=20) as response:
        data=response.read(1000000)
    p=Forms()
    p.feed(data.decode("utf-8","replace"))
    print("Johnston public form metadata:",json.dumps(p.forms))

    # Read-only public search, limited to one commercial category and one week.
    from datetime import date, timedelta
    from urllib.parse import urlencode
    from urllib.robotparser import RobotFileParser
    endpoint="https://www.johnstonnc.gov/insp/worktypelookupbydate.cfm"
    agent="WakeWatchPublicRecords/1.0"
    robots=RobotFileParser("https://www.johnstonnc.gov/robots.txt")
    robots.read()
    if not robots.can_fetch(agent,endpoint):
        print("Johnston result probe: automated access disallowed")
    else:
        class TableHeaders(HTMLParser):
            def __init__(self):
                super().__init__()
                self.headers=[]
                self.in_header=False
                self.parts=[]
                self.rows=0
                self.cells=[]
                self.current_cell=None
                self.header_candidates=[]
                self.row_shapes={}
                self.field_labels=set()
            def handle_starttag(self,tag,attrs):
                if tag=="th": self.in_header=True; self.parts=[]
                if tag=="tr": self.rows+=1; self.cells=[]
                if tag in ("td","th"): self.current_cell=[]
            def handle_data(self,data):
                if self.in_header: self.parts.append(data)
                if self.current_cell is not None: self.current_cell.append(data)
            def handle_endtag(self,tag):
                if tag=="th" and self.in_header:
                    self.headers.append(" ".join("".join(self.parts).split()))
                    self.in_header=False
                if tag in ("td","th") and self.current_cell is not None:
                    self.cells.append(" ".join("".join(self.current_cell).split()))
                    self.current_cell=None
                if tag=="tr":
                    known={"application number","application #","permit number","permit #","permit date","date issued","work type","worktype","construction type","address","job address","location","township","square footage","cost","status","applicant","owner","contractor","description","project","permit","date","type","application","number","name","valuation","sq ft","parcel","city"}
                    normalized=[c.lower().strip(" :") for c in self.cells]
                    shape=str(len(self.cells))
                    self.row_shapes[shape]=self.row_shapes.get(shape,0)+1
                    for cell in normalized:
                        for label in known:
                            if cell.startswith(label+":") or cell.startswith(label+" :") or cell==label:
                                self.field_labels.add(label)
                    if sum(c in known for c in normalized)>=2:
                        self.header_candidates.append([c if c in known else "[unrecognized column]" for c in normalized])
        today=date.today()
        payload=urlencode({"worktypelist":"COMMERCIAL","BeginDate":(today-timedelta(days=30)).strftime("%m/%d/%Y"),"EndDate":(today+timedelta(days=1)).strftime("%m/%d/%Y"),"PermitSearch":"Search"}).encode()
        with urlopen(Request(endpoint,data=payload,headers={"User-Agent":agent}),timeout=20) as response:
            raw=response.read(2000001)
        if len(raw)>2000000: raise RuntimeError("Response size limit")
        table=TableHeaders()
        table.feed(raw.decode("utf-8","replace"))
        print("Johnston result schema:",json.dumps({"headers":table.headers,"table_rows":table.rows,"header_candidates":table.header_candidates,"row_shapes":table.row_shapes,"field_labels":sorted(table.field_labels)}))
