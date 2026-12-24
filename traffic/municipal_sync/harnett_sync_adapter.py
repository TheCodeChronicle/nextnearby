"""Harnett review-only manifest and fixed server import adapter."""
import json
import urllib.request
from harnett_recent_extraction import run
from sync_development_candidates import ENDPOINT, NoRedirect

SOURCE="harnett-planning-projects"
LAYER="https://gis.harnett.org/arcgis/rest/services/Planning/Projects/MapServer/0"
CATEGORIES={"subdivision","residential_review","commercial_review","development_review"}
STAGES={"planning_approved","planning_review"}
FLAGS=["planning_record_only","opening_unverified","municipal_boundary_unverified"]

def prepare_harnett(sources, extractor=run):
    selected=[s for s in sources if s["id"]==SOURCE]
    if len(selected)!=1 or selected[0]["layer"]!=LAYER or selected[0]["publication_allowed"] is not False:
        raise ValueError("Invalid Harnett source configuration")
    result=extractor(selected[0],include_candidates=True)
    rows=result["candidates"]
    if result["publication_allowed"] is not False or not rows or len(rows)!=result["staging_summary"]["candidate_count"] or len(rows)>5000:
        raise ValueError("Invalid Harnett extraction")
    output=[]
    seen=set()
    for row in rows:
        key=row["source_key"]
        if not isinstance(key,str) or not key.startswith(SOURCE+":") or not key.split(":",1)[1].strip() or len(key)>240 or key in seen or row["source_id"]!=SOURCE:
            raise ValueError("Invalid candidate identity")
        if row["category"] not in CATEGORIES or row["stage"] not in STAGES or row["review_candidate"] is not True or row["publication_allowed"] is not False or row["opening_verified"] is not False:
            raise ValueError("Unsafe Harnett candidate")
        seen.add(key)
        output.append(dict(row,jurisdiction="Harnett County",provisional_city=None,evidence_url=LAYER,review_flags=list(FLAGS)))
    return sorted(output,key=lambda r:r["source_key"])

def submit_harnett(batch,secret):
    if not secret.startswith("sb_secret_") or not 1<=len(batch)<=200:
        raise ValueError("Invalid server import configuration")
    endpoint=ENDPOINT.rsplit("/",1)[0]+"/nn_import_harnett_candidates"
    req=urllib.request.Request(endpoint,data=json.dumps({"p_rows":batch}).encode(),headers={"apikey":secret,"Content-Type":"application/json"},method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as response:
        count=json.loads(response.read(4096))
    if type(count) is not int or count!=len(batch):
        raise ValueError("Unconfirmed Harnett batch")
    return count
