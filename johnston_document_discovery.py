"""Read-only discovery of official Johnston development document indexes."""
import json
import re
from html.parser import HTMLParser
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urljoin,urlsplit

SOURCES={
 "johnston-subdivision-archives":"https://johnstonnc.com/planning/content.cfm?pageid=78",
 "johnston-permit-worktypes":"https://www.johnstonnc.gov/insp/Worktypelookup.cfm",
 "johnston-planning-board":"https://www.johnstonnc.com/hplansearch.cfm",
 "smithfield-development-tracker":"https://www.smithfield-nc.com/page/planning_project%20_development",
 "smithfield-planning-board":"https://www.smithfield-nc.com/page/planning_board_agendas_minutes"}
HOSTS={"johnstonnc.com","www.johnstonnc.com","johnstonnc.gov","www.johnstonnc.gov","www.smithfield-nc.com"}
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):
  return None
def allowed(url):
 p=urlsplit(url)
 return p.scheme=="https" and p.hostname in HOSTS and p.port in (None,443) and not p.username and not p.password and not p.fragment
def fetch(url):
 if url not in SOURCES.values() or not allowed(url):
  raise ValueError("Unapproved source")
 with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"NextNearby public development index audit/1.0"}),timeout=20) as r:
  raw=r.read(2000001)
 if len(raw)>2000000:
  raise ValueError("Oversized index")
 return raw.decode("utf-8",errors="replace")
class Index(HTMLParser):
 def __init__(self,base):
  super().__init__()
  self.base=base
  self.links=[]
  self.forms=[]
  self.anchor=None
  self.form=None
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="a" and a.get("href"):
   self.anchor=[urljoin(self.base,a["href"]),""]
  if tag=="form":
   self.form={"action":urljoin(self.base,a.get("action") or self.base),"method":a.get("method","get").lower(),"fields":[]}
  if self.form is not None and tag in ("input","select") and a.get("name") and a.get("type","").lower() not in ("password","hidden"):
   self.form["fields"].append(a["name"][:100])
 def handle_data(self,data):
  if self.anchor is not None:
   self.anchor[1]+=data
 def handle_endtag(self,tag):
  if tag=="a" and self.anchor is not None:
   url,label=self.anchor
   label=" ".join(label.split())
   if allowed(url) and re.search(r"subdivision|agenda|minutes|packet|development|permit",label,re.I):
    self.links.append({"url":url,"label":label[:220]})
   self.anchor=None
  if tag=="form" and self.form is not None:
   if allowed(self.form["action"]):
    self.forms.append(self.form)
   self.form=None
def inspect(reader=fetch):
 rows=[]
 for key,url in SOURCES.items():
  try:
   p=Index(url)
   p.feed(reader(url))
   rows.append({"id":key,"status":"ok","links":p.links[:200],"forms":p.forms[:20],"publication_allowed":False})
  except Exception as exc:
   rows.append({"id":key,"status":"failed","error_type":type(exc).__name__,"publication_allowed":False})
 return rows
if __name__=="__main__":
 rows=inspect()
 print(json.dumps(rows,indent=2))
 if any(r["status"]!="ok" for r in rows):
  raise SystemExit(1)
