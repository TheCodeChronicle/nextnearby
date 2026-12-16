"""Collect recent Cumberland development reviews for reconciliation, not publication."""
import argparse
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from collections import Counter
from probe_expansion_apis import request
from expansion_classification import classify

ROOT = Path(__file__).resolve().parent
PAGE_SIZE = 100
MAX_RECORDS = 20000

def stage(source, now, days=730, fetch=request):
    if not 1 <= days <= 3650:
        raise ValueError("Invalid date window")
    layer = source["layer"]
    cutoff = (now - timedelta(days=days)).strftime("%Y-%m-%d")
    where = "DATE_ASGN >= DATE '" + cutoff + "'"
    ids = fetch(layer+"/query", {"f":"json","where":where,"returnIdsOnly":"true"})["objectIds"] or []
    if len(ids)>MAX_RECORDS or len(set(ids))!=len(ids):
        raise ValueError("Unexpected source ID list")
    rows = []
    seen = set()
    for start in range(0,len(ids),PAGE_SIZE):
        batch=ids[start:start+PAGE_SIZE]
        data=fetch(layer+"/query", {"f":"json","objectIds":",".join(map(str,batch)),
            "outFields":"OBJECTID,CASE_NO,NAME,TYPE,STATUS,JURISDICTION,DATE_ASGN,last_edited_date",
            "returnGeometry":"false"})
        if data.get("exceededTransferLimit"):
            raise ValueError("Truncated batch")
        for item in data["features"]:
            a=item["attributes"]
            oid=a["OBJECTID"]
            if oid not in batch or oid in seen:
                raise ValueError("Unexpected or repeated ID")
            seen.add(oid)
            rows.append({"source_id":source["id"]+":"+str(oid),"case_number":a.get("CASE_NO"),
                "name":a.get("NAME"),"assigned_ms":a.get("DATE_ASGN"),"edited_ms":a.get("last_edited_date"),
                "raw_jurisdiction":a.get("JURISDICTION"),"source":layer,**classify(a)})
        if not set(batch).issubset(seen):
            raise ValueError("Incomplete batch")
    counts=Counter(str(r["case_number"]).strip().casefold() for r in rows if r["case_number"])
    for r in rows:
        if not r["case_number"]:
            r["review_flags"].append("missing_case_number")
        elif counts[str(r["case_number"]).strip().casefold()]>1:
            r["review_flags"].append("repeated_case_number")
        if not r["name"]:
            r["review_flags"].append("missing_project_name")
    return {"cutoff":cutoff,"record_count":len(rows),"publication_allowed":False,
        "by_jurisdiction":dict(Counter(r["jurisdiction"] or "Unknown" for r in rows)),
        "flags":dict(Counter(f for r in rows for f in r["review_flags"])),"records":rows}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--days",type=int,default=730)
    args=p.parse_args()
    output=args.output.resolve()
    if output==ROOT or ROOT in output.parents:
        raise SystemExit("Output must be outside repository")
    source=next(s for s in json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"] if s["id"]=="cumberland-development-reviews")
    result=stage(source,datetime.now(timezone.utc),args.days)
    # Keep source record names outside public CI artifacts. Publish aggregate diagnostics only.
    summary={k:v for k,v in result.items() if k!="records"}
    output.write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":
    main()
