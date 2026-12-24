"""Read-only Harnett project validation and recent-case profiling."""
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from probe_expansion_apis import probe, request
from harnett_classification import stage

def run(source, fetch=request, include_candidates=False):
    validation=probe(source,fetch)
    url=source["layer"]+"/query"
    cutoff=(datetime.now(timezone.utc)-timedelta(days=365)).strftime("%Y-%m-%d")
    ids=fetch(url,{"f":"json","where":"APPLIED >= DATE '"+cutoff+"'","returnIdsOnly":"true"})["objectIds"] or []
    if len(ids)>5000 or len(set(ids))!=len(ids):
        raise ValueError("Unexpected ID count")
    seen=set()
    cases=Counter()
    labels={f:Counter() for f in ("PROJECTTYPE","PROJECTSUBTYPE","STATUS")}
    missing=0
    rows=[]
    for start in range(0,len(ids),100):
        batch=ids[start:start+100]
        response=fetch(url,{"f":"json","objectIds":",".join(map(str,batch)),"outFields":"OBJECTID,PROJECT_NO,PROJECTTYPE,PROJECTSUBTYPE,STATUS","returnGeometry":"false"})
        if response.get("exceededTransferLimit"):
            raise ValueError("Truncated batch")
        for feature in response["features"]:
            row=feature["attributes"]
            rows.append(row)
            oid=row["OBJECTID"]
            if oid not in batch or oid in seen:
                raise ValueError("Unexpected object ID")
            seen.add(oid)
            case=row.get("PROJECT_NO")
            if isinstance(case,str) and case.strip():
                cases[case.strip().casefold()]+=1
            else:
                missing+=1
            for field,counter in labels.items():
                counter[str(row.get(field) or "(missing)")]+=1
        if not set(batch).issubset(seen):
            raise ValueError("Incomplete batch")
    staged=stage(rows)
    summary={k:v for k,v in staged.items() if k!="candidates"}
    summary["candidate_count"]=len(staged["candidates"])
    summary["candidate_categories"]=dict(Counter(r["category"] for r in staged["candidates"]))
    result={"staging_summary":summary,"validation":validation,"recent_rows":len(seen),"cutoff":cutoff,
        "unique_cases":len(cases),"missing_case_ids":missing,
        "repeated_rows":sum(n-1 for n in cases.values()),
        "distributions":{f:dict(c) for f,c in labels.items()},
        "publication_allowed":False}

    if include_candidates:
        result["candidates"]=staged["candidates"]
    return result

if __name__=="__main__":
    registry=json.loads(Path("expansion_api_sources.json").read_text())
    source=next(s for s in registry["sources"] if s["id"]=="harnett-planning-projects")
    print(json.dumps(run(source),sort_keys=True))
