"""Bounded Clayton active-project extraction, classification and review-only staging."""
import json
from collections import Counter
from pathlib import Path
from clayton_layer_validation import SOURCE,LAYER
from probe_expansion_apis import request
from wake_classification import stage_rows

CATEGORIES={"Residential":"residential_review","Commercial":"commercial_review","Industrial":"industrial_review","Institutional":"development_review","Mixed Use":"mixed_use_review","Annexation":"annexation_review"}
STAGES={"Proposed":"planning_submitted","Approved":"planning_approved"}
FIELDS=["OBJECTID","Development_Name","Permit_ID","Status","Development_Type","Location","Description","Application_Type","Submittal_Date","Approved_Date","GlobalID","Last_Revised"]

def clean(value,limit):
    return value.strip()[:limit] if isinstance(value,str) and value.strip() else None

def classify(row):
    permit=clean(row.get("Permit_ID"),180)
    gid=clean(row.get("GlobalID"),80)
    if not permit and not gid:
        return None
    key=SOURCE+":"+("permit:"+permit.casefold() if permit else "global:"+gid.casefold())
    category=CATEGORIES.get(row.get("Development_Type"))
    stage=STAGES.get(row.get("Status"),"unverified")
    name=clean(row.get("Development_Name"),300)
    return {"source_key":key,"source_id":SOURCE,"jurisdiction":"Clayton","provisional_city":None,
            "category":category,"stage":stage,"source_status":row.get("Status"),
            "source_category":row.get("Development_Type"),"development_name":name,
            "location":clean(row.get("Location"),300),"description":clean(row.get("Description"),2000),
            "application_type":clean(row.get("Application_Type"),150),
            "submitted_date":row.get("Submittal_Date"),"approved_date":row.get("Approved_Date"),
            "last_revised":row.get("Last_Revised"),"evidence_url":LAYER,
            "review_candidate":bool(name and category and stage!="unverified"),
            "opening_verified":False,"publication_allowed":False}

def extract(source,fetch=request,include_candidates=False):
    if source["id"]!=SOURCE or source["layer"]!=LAYER or source["publication_allowed"] is not False:
        raise ValueError("Unapproved source")
    meta=fetch(LAYER,{"f":"json"})
    if not set(FIELDS).issubset({f["name"] for f in meta["fields"]}):
        raise ValueError("Required project fields missing")
    url=LAYER+"/query"
    count=fetch(url,{"f":"json","where":"1=1","returnCountOnly":"true"})["count"]
    ids=fetch(url,{"f":"json","where":"1=1","returnIdsOnly":"true"})["objectIds"] or []
    if type(count) is not int or not 1<=count<=5000 or count!=len(ids) or len(set(ids))!=len(ids):
        raise ValueError("Unconfirmed record count")
    seen=set()
    raw=[]
    for start in range(0,len(ids),100):
        batch=ids[start:start+100]
        data=fetch(url,{"f":"json","objectIds":",".join(map(str,batch)),"outFields":",".join(FIELDS),"returnGeometry":"false"})
        if data.get("exceededTransferLimit"):
            raise ValueError("Truncated batch")
        for feature in data["features"]:
            row=feature["attributes"]
            oid=row["OBJECTID"]
            if oid not in batch or oid in seen:
                raise ValueError("Unexpected record")
            seen.add(oid)
            raw.append(row)
        if not set(batch).issubset(seen):
            raise ValueError("Incomplete batch")
    staged=stage_rows([classify(r) for r in raw])
    candidates=staged["candidates"]
    result={"source":SOURCE,"rows":len(seen),"status_counts":dict(Counter(str(r.get("Status")) for r in raw)),
            "category_counts":dict(Counter(str(r.get("Development_Type")) for r in raw)),
            "candidate_count":len(candidates),"candidate_categories":dict(Counter(r["category"] for r in candidates)),
            **{k:v for k,v in staged.items() if k!="candidates"}}
    if include_candidates:
        result["candidates"]=candidates
    return result

if __name__=="__main__":
    sources=json.loads(Path("expansion_api_sources.json").read_text())["sources"]
    print(json.dumps(extract(next(s for s in sources if s["id"]==SOURCE)),sort_keys=True))
