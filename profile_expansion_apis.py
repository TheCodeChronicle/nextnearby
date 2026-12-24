"""Profile source categories and recency before approving any development import."""
import argparse
import json
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone, timedelta
from probe_expansion_apis import request
from expansion_classification import stage_energov

ROOT = Path(__file__).resolve().parent
PAGE_SIZE = 200
MAX_RECORDS = 20000

def profile(source, fetch=request):
    url = source["layer"]
    meta = fetch(url, {"f":"json"})
    oid = meta.get("objectIdField") or next(f["name"] for f in meta["fields"] if f["type"]=="esriFieldTypeOID")
    allowed = {f["name"] for f in meta["fields"]}
    date_fields = ("DATE_ASGN", "last_edited_date", "APP_DATE", "COMP_DATE", "APPLYDATE", "ISSUEDATE", "FINALIZEDATE", "APPLICATIONDATE", "submitted", "approved", "updated", "ApplicationDate", "ActionDate")
    fields = [f for f in ("TYPE","STATUS","JURISDICTION","CITY","WORKCLASS","WORK_CLASS","Category","DevYear","PLAN_STATUS","plan_type","status","Status","UseGroup","UseCategory","UseType",*date_fields) if f in allowed]
    stage_enabled = source["id"] in {"cumberland-energov-plans", "cumberland-energov-permits"}
    stage_fields = [f for f in ("PLAN_NUM","PERMITNUMBER") if f in allowed] if stage_enabled else []
    stage_rows = []
    where = "1=1"
    if source.get("id") == "cumberland-energov-permits":
        if "APPLYDATE" not in allowed:
            raise ValueError("Required application date field missing")
        cutoff = (datetime.now(timezone.utc) - timedelta(days=180)).strftime("%Y-%m-%d")
        where = "APPLYDATE >= DATE '" + cutoff + "'"
    ids = fetch(url+"/query", {"f":"json","where":where,"returnIdsOnly":"true"})["objectIds"] or []
    if len(ids)>MAX_RECORDS or len(set(ids))!=len(ids):
        raise ValueError("Unexpected ID list; review source limits")
    counters = {f:Counter() for f in fields}
    seen=set()
    for start in range(0,len(ids),PAGE_SIZE):
        batch=ids[start:start+PAGE_SIZE]
        data=fetch(url+"/query", {"f":"json","objectIds":",".join(map(str,batch)),"outFields":",".join(dict.fromkeys([oid]+fields+stage_fields)),"returnGeometry":"false"})
        if data.get("exceededTransferLimit"):
            raise ValueError("Incomplete batch")
        for feature in data["features"]:
            a=feature["attributes"]
            key=a[oid]
            if key not in batch or key in seen:
                raise ValueError("Unexpected or repeated record")
            seen.add(key)
            if stage_enabled:
                stage_rows.append({f:a.get(f) for f in fields+stage_fields})
            for field in fields:
                value=a.get(field)
                if field in date_fields and value is not None:
                    try:
                        value=datetime.fromtimestamp(value/1000,timezone.utc).strftime("%Y-%m")
                    except (TypeError,ValueError,OverflowError,OSError):
                        value="Invalid date"
                counters[field][str(value) if value is not None else "(missing)"]+=1
        if not set(batch).issubset(seen):
            raise ValueError("Missing records in batch")
    result = {"id":source["id"],"source_count":len(ids),"query_scope":where,"profiled":len(seen),"distribution":{f:dict(c.most_common()) for f,c in counters.items()},"publication_allowed":False}
    if stage_enabled:
        staged = stage_energov(stage_rows, source["id"])
        result["staging"] = staged
        result["staging_summary"] = {"candidates":len(staged["candidates"]),
            "conflicts":len(staged["conflicts"]), "duplicates":staged["duplicate_count"],
            "rejected_groups_or_missing_ids":staged["rejected_count"]}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    output=args.output.resolve()
    if output==ROOT or ROOT in output.parents:
        raise SystemExit("Output must be outside repository")
    results=[]
    for s in json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"]:
        try:
            results.append(profile(s))
        except (OSError,ValueError,KeyError,TypeError,StopIteration) as e:
            results.append({"id":s["id"],"error":str(e),"publication_allowed":False})
    output.write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    for r in results:
        print(json.dumps({"id":r["id"],"profiled":r.get("profiled"),"error":r.get("error")}))
        if "staging_summary" in r:
            print("Review-only staging:", json.dumps(r["staging_summary"]))
        for f in ("TYPE","STATUS","JURISDICTION","CITY","WORKCLASS","WORK_CLASS","Category","DevYear"):
            if f in r.get("distribution",{}):
                print(f,json.dumps(r["distribution"][f]))
    return int(any("error" in r for r in results))
if __name__=="__main__":
    raise SystemExit(main())
