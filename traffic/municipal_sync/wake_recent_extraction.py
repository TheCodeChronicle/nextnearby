"""Read-only, bounded Wake-area development extraction; no production writes."""
import json
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone, timedelta
from probe_expansion_apis import request
from wake_classification import classify, stage_rows

ROOT = Path(__file__).resolve().parent
CONFIG = {
    "wake-county-development": ("APPLICATIONDATE", "CASENUMBER", "PLAN_STATUS", "WORK_CLASS"),
    "raleigh-development-plans": ("submitted", "plan_number", "status", "plan_type"),
    "cary-development-plans": ("ApplicationDate", "ApplicationNumber", "Status", "UseCategory"),
}

def extract(source, fetch=request, now=None, include_candidates=False):
    date, identifier, status, category = CONFIG[source["id"]]
    cutoff = ((now or datetime.now(timezone.utc)) - timedelta(days=365)).strftime("%Y-%m-%d")
    url = source["layer"]
    meta = fetch(url, {"f":"json"})
    oid = meta.get("objectIdField") or next(f["name"] for f in meta["fields"] if f["type"] == "esriFieldTypeOID")
    fields = list(dict.fromkeys([oid, date, identifier, status, category]))
    if not set(fields).issubset({f["name"] for f in meta["fields"]}):
        raise ValueError("Required field missing")
    where = date + " >= DATE '" + cutoff + "'"
    ids = fetch(url+"/query", {"f":"json","where":where,"returnIdsOnly":"true"})["objectIds"] or []
    if len(ids)>5000 or len(set(ids))!=len(ids):
        raise ValueError("Unsafe or duplicate ID list")
    seen=set()
    labels=Counter()
    categories=Counter()
    keys=Counter()
    missing=0
    classified=[]
    for start in range(0,len(ids),100):
        batch=ids[start:start+100]
        data=fetch(url+"/query", {"f":"json","objectIds":",".join(map(str,batch)),"outFields":",".join(fields),"returnGeometry":"false"})
        if data.get("exceededTransferLimit"):
            raise ValueError("Truncated result")
        for feature in data["features"]:
            row=feature["attributes"]
            classified.append(classify(source["id"],row,identifier,status,category))
            key=row[oid]
            if key not in batch or key in seen:
                raise ValueError("Unexpected object ID")
            seen.add(key)
            labels[str(row.get(status) or "(missing)")]+=1
            categories[str(row.get(category) or "(missing)")]+=1
            value=row.get(identifier)
            if isinstance(value,str) and value.strip():
                keys[value.strip().casefold()]+=1
            else:
                missing+=1
        if not set(batch).issubset(seen):
            raise ValueError("Incomplete batch")
    staged=stage_rows(classified)
    summary={k:v for k,v in staged.items() if k!="candidates"}
    summary["candidate_count"]=len(staged["candidates"])
    summary["candidate_categories"]=dict(Counter(r["category"] for r in staged["candidates"]))
    result = {"staging_summary":summary,"source":source["id"],"cutoff":cutoff,"rows":len(seen),"unique_case_ids":len(keys),
            "repeated_case_rows":sum(n-1 for n in keys.values()),"missing_case_ids":missing,
            "status_counts":dict(labels),"category_counts":dict(categories),"publication_allowed":False}

    if include_candidates:
        result["candidates"] = staged["candidates"]
    return result

if __name__=="__main__":
    sources=json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"]
    failures=[]
    for source in sources:
        if source["id"] in CONFIG:
            try:
                print(json.dumps(extract(source),sort_keys=True))
            except Exception as exc:
                print(source["id"], type(exc).__name__, str(exc))
                failures.append(source["id"])
    if failures:
        raise SystemExit("Extraction failed: "+", ".join(failures))
