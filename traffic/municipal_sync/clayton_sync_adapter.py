"""Prepare verified Clayton review records for a dedicated server-only import."""
import json
import urllib.request
from clayton_recent_extraction import extract,CATEGORIES,STAGES
from clayton_layer_validation import SOURCE,LAYER
from sync_development_candidates import ENDPOINT,NoRedirect

FLAGS=["planning_record_only","opening_unverified"]

def prepare_clayton(sources,extractor=extract):
    selected=[s for s in sources if s["id"]==SOURCE]
    if len(selected)!=1 or selected[0]["layer"]!=LAYER or selected[0]["publication_allowed"] is not False:
        raise ValueError("Invalid Clayton source configuration")
    result=extractor(selected[0],include_candidates=True)
    rows=result["candidates"]
    if result["publication_allowed"] is not False or not rows or len(rows)!=result["candidate_count"] or len(rows)>5000:
        raise ValueError("Invalid Clayton extraction")
    output=[]
    seen=set()
    for row in rows:
        key=row["source_key"]
        if not isinstance(key,str) or not key.startswith(SOURCE+":") or not key.split(":",1)[1].strip() or len(key)>240 or key in seen or row["source_id"]!=SOURCE:
            raise ValueError("Invalid Clayton candidate identity")
        if row["category"] not in CATEGORIES.values() or row["stage"] not in STAGES.values() or row["review_candidate"] is not True or row["publication_allowed"] is not False or row["opening_verified"] is not False or row["evidence_url"]!=LAYER:
            raise ValueError("Unsafe Clayton candidate")
        if not isinstance(row.get("development_name"),str) or not row["development_name"].strip():
            raise ValueError("Missing development name")
        seen.add(key)
        output.append(dict(row,jurisdiction="Clayton",provisional_city=None,review_flags=list(FLAGS)))
    return sorted(output,key=lambda r:r["source_key"])

def submit_clayton(batch,secret):
    if not secret.startswith("sb_secret_") or not 1<=len(batch)<=200:
        raise ValueError("Invalid server import configuration")
    endpoint=ENDPOINT.rsplit("/",1)[0]+"/nn_import_clayton_candidates"
    req=urllib.request.Request(endpoint,data=json.dumps({"p_rows":batch}).encode(),headers={"apikey":secret,"Content-Type":"application/json"},method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as response:
        count=json.loads(response.read(4096))
    if type(count) is not int or count!=len(batch):
        raise ValueError("Unconfirmed Clayton batch")
    return count
