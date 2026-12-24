"""Generate a review-only, evidence-linked import manifest locally; never write to a database."""
import argparse
import json
from pathlib import Path
from wake_recent_extraction import extract, CONFIG, ROOT

def build_manifest(sources, extractor=extract):
    selected=[s for s in sources if s["id"] in CONFIG]
    if len(selected)!=len(CONFIG) or {s["id"] for s in selected}!=set(CONFIG):
        raise ValueError("Incomplete or repeated Wake source configuration")
    rows=[]
    seen=set()
    for source in selected:
        result=extractor(source,include_candidates=True)
        candidates=result["candidates"]
        if not candidates or len(candidates)!=result["staging_summary"]["candidate_count"]:
            raise ValueError("Unexpected candidate count; review required")
        for row in candidates:
            key=row["source_key"]
            if key in seen or not key.startswith(source["id"]+":") or row["source_id"]!=source["id"]:
                raise ValueError("Duplicate or mismatched source identity")
            if row["publication_allowed"] is not False or row["opening_verified"] is not False or row["review_candidate"] is not True:
                raise ValueError("Unsafe candidate")
            seen.add(key)
            rows.append(dict(row,jurisdiction=source["jurisdiction"],evidence_url=source["layer"],query_cutoff=result["cutoff"]))
    return {"schema_version":1,"publication_allowed":False,"candidate_count":len(rows),"candidates":sorted(rows,key=lambda x:x["source_key"])}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    output=args.output.resolve()
    if output==ROOT or ROOT in output.parents:
        raise SystemExit("Output must be outside repository")
    sources=json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"]
    manifest=build_manifest(sources)
    output.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"candidate_count":manifest["candidate_count"],"publication_allowed":False}))
