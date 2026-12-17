"""Separate business and development evidence directory; municipal counts unchanged."""
import json
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit
from html import escape
from verified_tenants import tenants
ROOT=Path(__file__).resolve().parent

def collect(root=ROOT,today=None):
    today=today or date.today()
    registry=json.loads((root/"verified_tenants.json").read_text())
    rows=[]
    seen=set()
    def add(b):
        if b["id"] in seen:raise ValueError("Duplicate business ID")
        seen.add(b["id"])
        rows.append(b)
    for town,applications in registry.items():
        for key in applications:
            project={"id":int(key[4:])} if key.startswith("oid:") else {"number":key}
            for b in tenants(town,project,today,root):
                add({**b,"town":town,"application":key,"match":"Municipal application"})
    for b in json.loads((root/"independent_businesses.json").read_text()):
        url=urlsplit(b["source"])
        age=(today-date.fromisoformat(b["verified"])).days
        if b["status"]!="open" or url.scheme!="https" or not url.hostname or url.username is not None:raise ValueError("Invalid evidence")
        if age<0:continue
        add({**b,"review_due":age>90,"label":"Last reported open (review due)" if age>90 else "Verified open","match":"Shopping center only; application unconfirmed" if b.get("center") else "Independent opening evidence"})
    return sorted(rows,key=lambda b:(b["town"],b["name"]))

def developments(root=ROOT,today=None):
    today=today or date.today()
    rows=[]
    seen=set()
    for r in json.loads((root/"development_evidence.json").read_text()):
        url=urlsplit(r["source"])
        if r["id"] in seen or url.scheme!="https" or not url.hostname or url.username is not None:raise ValueError("Invalid development evidence")
        seen.add(r["id"])
        age=(today-date.fromisoformat(r["checked"])).days
        if age>=0:rows.append({**r,"review_due":age>90})
    return rows

def generate(root=ROOT):
    rows=collect(root)
    dev=developments(root)
    out=root/"docs"/"business-verification"
    out.mkdir(parents=True,exist_ok=True)
    (out/"registry.json").write_text(json.dumps({"businesses":rows,"developments":dev},ensure_ascii=False,indent=2),encoding="utf-8")
    e=lambda value:escape(str(value),quote=True)
    cards=[]
    for b in rows:
        cards.append(f'<article><h2>{e(b["name"])}</h2><strong>{e(b["label"])}</strong><p>{e(b["town"])} · {e(b["location"])}</p><p>{e(b["match"])} · Source checked {e(b["verified"])}</p><a href="{e(b["source"])}" rel="noopener">Evidence source</a></article>')
    for d in dev:
        cards.append(f'<article><h2>{e(d["name"])}</h2><p>{e(d["town"])} · {e(d["status"])} {"(review due)" if d["review_due"] else ""}</p><p>Not confirmation of every phase or tenant. Checked {e(d["checked"])}</p><a href="{e(d["source"])}" rel="noopener">Evidence source</a></article>')
    from publish_regions import page
    (out/"index.html").write_text(page("Business verification",'<p>Independently sourced observations. Not a complete directory. Municipal counts are unchanged.</p>'+"".join(cards),"../"),encoding="utf-8")
if __name__=="__main__":generate()
