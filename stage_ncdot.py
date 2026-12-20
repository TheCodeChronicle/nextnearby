"""Stage verified STIP line and multipoint attributes. Never write into public project caches."""
import json
from collections import Counter
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from probe_ncdot import probe, ROOT
from devmap import fetch_json

FIELDS=("OBJECTID","TIP","SPOTID","Route","Description","Category","Mode","RightOfWayYear","ConstructionYear","ProjectCost","Counties","COMMENT")
def county_names(value):
    """Split only explicit source delimiters; preserve unknown labels for review."""
    if not isinstance(value,str):
        return []
    return sorted(set(part.strip() for part in re.split(r"[,;|]",value) if part.strip()),key=str.casefold)

def county_summary(rows):
    counts=Counter()
    for row in rows:
        for county in county_names(row.get("Counties")):
            counts[county]+=1
    return dict(sorted(counts.items(),key=lambda x:x[0].casefold()))

def extract(source, fetch=fetch_json):
    meta=probe(source,fetch)
    if source["geometry"] not in ("line","multipoint") or not set(FIELDS).issubset({f["name"] for f in meta["fields"]}):
        raise ValueError("Required transportation schema missing")
    url=source["layer"]+"/query?"
    def query(**kw):
        response=fetch(url+urlencode({"f":"json",**kw}))
        if not isinstance(response,dict) or response.get("error") or response.get("exceededTransferLimit"):
            raise ValueError("Incomplete corridor query")
        return response
    ids=query(where="1=1",returnIdsOnly="true").get("objectIds")
    if not isinstance(ids,list) or any(type(i) is not int for i in ids) or len(set(ids))!=len(ids) or len(ids)!=meta["count"] or len(ids)>20000:
        raise ValueError("Incomplete or excessive object IDs")
    rows=[]
    for offset in range(0,len(ids),100):
        batch=sorted(ids)[offset:offset+100]
        features=query(objectIds=",".join(map(str,batch)),outFields=",".join(FIELDS),returnGeometry="false").get("features")
        if not isinstance(features,list):
            raise ValueError("Missing features")
        attributes=[f["attributes"] for f in features]
        if sorted(a.get("OBJECTID",-1) for a in attributes)!=batch:
            raise ValueError("Incomplete or repeated batch")
        for a in attributes:
            # Keep each segment independently; do not sum cost or infer status from scheduled years.
            row={k:a.get(k) for k in FIELDS}
            row["TIP"]=str(row["TIP"] or "").strip().upper()
            row["SPOTID"]=str(row["SPOTID"] or "").strip()
            row["source_layer"]=source["layer"]
            row["status"]="STIP program listing; actual construction status unverified"
            rows.append(row)
    return {"checked_at":datetime.now(timezone.utc).isoformat(),"publication_allowed":False,"source":source["layer"],"feature_count":len(rows),"distinct_tip_count":len({r["TIP"] for r in rows if r["TIP"]}),"missing_tip_count":sum(not r["TIP"] for r in rows),"county_labels":county_summary(rows),"missing_county_count":sum(not county_names(r.get("Counties")) for r in rows),"rows":rows}

def combine(reports):
    groups={}
    unidentified=[]
    for report in reports:
        if report.get("publication_allowed") is not False:
            raise ValueError("Expected staged data")
        for row in report["rows"]:
            if not row["TIP"]:
                unidentified.append(row)
                continue
            groups.setdefault(row["TIP"],[]).append(row)
    projects=[]
    comparable=("Route","Description","Category","Mode","RightOfWayYear","ConstructionYear","ProjectCost","SPOTID")
    for tip,rows in sorted(groups.items()):
        counties=sorted({c for row in rows for c in county_names(row.get("Counties"))})
        conflicts=[key for key in comparable if len({json.dumps(row.get(key),sort_keys=True) for row in rows if row.get(key) not in (None,"")})>1]
        projects.append({"tip":tip,"counties":counties,"source_records":rows,"conflict_fields":conflicts,"status":"STIP program listing; actual construction status unverified"})
    return {"checked_at":datetime.now(timezone.utc).isoformat(),"publication_allowed":False,"feature_count":sum(len(r["rows"]) for r in reports),"distinct_tip_count":len(projects),"missing_tip_count":len(unidentified),"cross_feed_tip_count":sum(len({r["source_layer"] for r in p["source_records"]})>1 for p in projects),"conflicting_tip_count":sum(bool(p["conflict_fields"]) for p in projects),"county_labels":county_summary([{"Counties":",".join(p["counties"])} for p in projects]),"projects":projects,"unidentified":unidentified}

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    path=args.output.resolve()
    if path==ROOT or ROOT in path.parents:
        raise SystemExit("Staging output must be outside repository")
    sources=[s for s in json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"] if s["id"] in ("ncdot-stip-2026-2035-lines","ncdot-stip-2026-2035-points")]
    if len(sources)!=2 or {s["geometry"] for s in sources}!={"line","multipoint"}:
        raise ValueError("Both distinct source layers required")
    report=combine([extract(s) for s in sources])
    path.write_text(json.dumps(report,ensure_ascii=False,allow_nan=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","projects","unidentified")},indent=2))
if __name__=="__main__":
    main()
