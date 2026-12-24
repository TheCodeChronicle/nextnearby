"""Validated Wake review candidate adapter for the existing monitored import."""
import json
import urllib.request
from wake_review_manifest import build_manifest
from wake_recent_extraction import CONFIG
from sync_development_candidates import ENDPOINT, NoRedirect, sync

WAKE_SOURCES=set(CONFIG)
FLAGS=["planning_record_only","opening_unverified"]

def prepare_wake(sources, builder=build_manifest):
    manifest=builder(sources)
    rows=manifest["candidates"]
    if manifest["publication_allowed"] is not False or len(rows)!=manifest["candidate_count"] or not rows:
        raise ValueError("Invalid Wake manifest")
    seen=set()
    result=[]
    for row in rows:
        key=row["source_key"]
        source=row["source_id"]
        if source not in WAKE_SOURCES or not key.startswith(source+":") or not key.split(":",1)[1].strip() or len(key)>240 or key in seen:
            raise ValueError("Invalid Wake source identity")
        if row["publication_allowed"] is not False or row["opening_verified"] is not False or row["review_candidate"] is not True:
            raise ValueError("Unsafe Wake candidate")
        seen.add(key)
        result.append({**row,"provisional_city":None,"review_flags":list(FLAGS)})
    return result

def submit_wake(batch,secret):
    if not secret.startswith("sb_secret_"):
        raise ValueError("Server-side credential required")
    endpoint=ENDPOINT.rsplit("/",1)[0]+"/nn_import_wake_candidates"
    req=urllib.request.Request(endpoint,data=json.dumps({"p_rows":batch}).encode(),
        headers={"apikey":secret,"Content-Type":"application/json"},method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as response:
        count=json.loads(response.read(4096))
    if type(count) is not int or count!=len(batch):
        raise ValueError("Unconfirmed Wake batch")
    return count
