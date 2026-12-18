"""Create a review queue for every indexed municipal business record.
A queue entry is not independent verification. No personal contact data exported.
"""
import json
import re
from collections import Counter
from pathlib import Path
from datetime import date
from verified_tenants import tenants
from publish_business_registry import project_listings
from business_names import title_mentions
ROOT=Path(__file__).resolve().parent
MULTI=re.compile(r"multi[- ]tenant|shopping cent(?:er|re)|mixed[- ]use|outparcel|multiple tenants",re.I)
ALTER=re.compile(r"\b(remodel|renovation|expansion|addition|revision|generator|parking|stormwater|infrastructure|grading|utility|sewer|annexation)\b",re.I)
def collect(root=ROOT,today=None):
    today=today or date.today()
    linked=project_listings(root,today)
    rows=[]
    for config in sorted((root/"towns").glob("*.json")):
        t=json.loads(config.read_text())
        path=root/"data"/t["slug"]/"projects.json"
        if not path.exists():continue
        if not (root/"docs"/t["slug"]/"index.html").exists():continue
        from render import project_group,effective_status
        for key,p in json.loads(path.read_text()).items():
            if not p.get("name") or project_group(p)!="business":continue
            name=p["name"]
            brands=title_mentions(p)
            text=name+" "+(p.get("description") or "")
            stage=effective_status(p)
            known=tenants(t["name"],p,today,root)
            if (t['name'],key) in linked:
                known.append(linked[t['name'],key])
            flags=[]
            if len(brands)>1 or MULTI.search(text):flags.append("multi_business_review")
            if ALTER.search(name):flags.append("existing_site_work_review")
            if stage=="under construction":flags.append("construction_status_review")
            if stage=="completed":flags.append("completion_not_opening")
            if any(b["review_due"] for b in known):flags.append("evidence_review_due")
            rows.append(dict(town=t["name"],slug=t["slug"],key=key,name=name,stage=stage,brands=brands,flags=flags,tenant_evidence=known,review_state="partial_evidence" if known else "unreviewed",priority=0 if "multi_business_review" in flags else 1 if brands and stage=="under construction" else 2 if brands else 3))
    return sorted(rows,key=lambda r:(r["priority"],r["town"],r["name"],r["key"]))
def main():
    rows=collect()
    print(json.dumps({"records":len(rows),"states":dict(Counter(r["review_state"] for r in rows)),"flags":dict(Counter(f for r in rows for f in r["flags"]))},indent=2))
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    out=p.parse_args().output.resolve()
    if out==ROOT or ROOT in out.parents:raise SystemExit("Output must be outside repository")
    out.write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding="utf-8")
if __name__=="__main__":main()
