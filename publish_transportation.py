"""Convert a fully validated staging snapshot to a minimal public program directory."""
import json
from pathlib import Path
import argparse
import os
from stage_ncdot import ROOT

def public_snapshot(report, counties):
    projects=report["projects"]
    if report["publication_allowed"] is not False or report["missing_tip_count"] or report["distinct_tip_count"]!=len(projects) or len(projects)<1:
        raise ValueError("Incomplete snapshot")
    if sum(len(p["source_records"]) for p in projects)!=report["feature_count"]:
        raise ValueError("Feature count mismatch")
    seen=set()
    out=[]
    for p in projects:
        tip=p["tip"]
        if not tip or tip in seen or not p["source_records"] or any(r["TIP"]!=tip for r in p["source_records"]):
            raise ValueError("Invalid TIP group")
        seen.add(tip)
        def values(key):
            return sorted({str(r[key]).strip() for r in p["source_records"] if r.get(key) is not None and str(r[key]).strip()})
        if any(c not in counties and c!="Statewide" for c in p["counties"]):
            raise ValueError("Unrecognized county label")
        out.append({"tip":tip,"counties":p["counties"],"routes":values("Route"),"descriptions":values("Description"),"categories":values("Category"),"years":values("ConstructionYear"),"conflicts":p["conflict_fields"]})
    return {"schema_version":1,"checked_at":report["checked_at"],"projects":out}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staged",type=Path)
    args=parser.parse_args()
    report=json.loads(args.staged.read_text())
    data=public_snapshot(report,set(json.loads((ROOT/"nc-municipalities.json").read_text())["counties"]))
    target=ROOT/"docs/transportation-data.json"
    tmp=target.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding="utf-8")
    os.replace(tmp,target)
    print("Prepared public snapshot:",len(data["projects"]),"unique TIP IDs")

if __name__=="__main__":
    main()
