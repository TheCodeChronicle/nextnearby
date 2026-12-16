"""Inspect public permit search form metadata; do not submit or retain applicant data."""
from html.parser import HTMLParser
from urllib.request import urlopen, Request
import json
class Forms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms=[]
        self.current=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="form":
            self.current={"action":a.get("action"),"method":a.get("method","get"),"fields":[]}
            self.forms.append(self.current)
        if self.current is not None and tag in ("input","select"):
            self.current["fields"].append({"tag":tag,"name":a.get("name"),"type":a.get("type")})
    def handle_endtag(self,tag):
        if tag=="form": self.current=None
if __name__=="__main__":
    url="https://www.johnstonnc.gov/insp/Worktypelookup.cfm"
    with urlopen(Request(url,headers={"User-Agent":"WakeWatchPublicRecords/1.0"}),timeout=20) as response:
        data=response.read(1000000)
    p=Forms()
    p.feed(data.decode("utf-8","replace"))
    print("Johnston public form metadata:",json.dumps(p.forms))
