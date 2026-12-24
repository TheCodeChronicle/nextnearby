"""Import review-only EnerGov staging output. Dry run unless --write."""
import argparse
import json
import os
import urllib.request
from pathlib import Path
from collections import Counter

SOURCES = {"cumberland-energov-plans", "cumberland-energov-permits"}
CATEGORIES = {"development_review","rezoning","subdivision","commercial_building","commercial_zoning"}
STAGES = {"planning_approved","planning_review","planning_submitted","permit_issued","permit_complete","occupancy_release_reported","permit_review","permit_submitted","permit_approved"}
BATCH = 200
MAX_ROWS = 20000
ENDPOINT = "https://hbncvigbbjtjtpuhfzyp.supabase.co/rest/v1/rpc/nn_import_development_candidates"

def prepare(profiles):
    if not isinstance(profiles, list):
        raise ValueError("Expected profile list")
    rows, seen, sources = [], set(), set()
    for p in profiles:
        source = p.get("id")
        if source not in SOURCES:
            continue
        if source in sources or p.get("error") or p.get("publication_allowed") is not False:
            raise ValueError("Invalid or repeated source profile")
        sources.add(source)
        stage = p["staging"]
        if stage.get("publication_allowed") is not False:
            raise ValueError("Unexpected publication permission")
        if p["profiled"] != p["source_count"]:
            raise ValueError("Incomplete profile")
        candidates = stage["candidates"]
        if len(candidates) != p["staging_summary"]["candidates"]:
            raise ValueError("Candidate count mismatch")
        conflicts = {c["source_key"] for c in stage["conflicts"]}
        for c in candidates:
            k = c.get("source_key")
            if (not isinstance(k,str) or not k.startswith(source+":") or
                not k.split(":",1)[1].strip() or len(k)>240 or k in seen or k in conflicts):
                raise ValueError("Invalid, duplicate or conflicting source identifier")
            if (c.get("publication_allowed") is not False or c.get("opening_verified") is not False
                or c.get("review_candidate") is not True or c.get("category") not in CATEGORIES
                or c.get("stage") not in STAGES):
                raise ValueError("Invalid review candidate")
            for field in ("jurisdiction","provisional_city"):
                v=c.get(field)
                if v is not None and (not isinstance(v,str) or len(v)>120):
                    raise ValueError("Invalid location")
            flags=c.get("review_flags")
            if not isinstance(flags,list) or any(not isinstance(f,str) or len(f)>120 for f in flags):
                raise ValueError("Invalid review flags")
            seen.add(k)
            rows.append({"source_key":k,"source_id":source,**{f:c.get(f) for f in
                ("jurisdiction","provisional_city","category","stage","review_flags")}})
    if sources != SOURCES or len(rows)>MAX_ROWS:
        raise ValueError("Missing source or record limit exceeded")
    return rows

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Unexpected redirect")

def submit(batch, secret):
    req=urllib.request.Request(ENDPOINT, data=json.dumps({"p_rows":batch}).encode(),
        headers={"apikey":secret,"Content-Type":"application/json"},method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as response:
        result=json.loads(response.read(4096))
    if type(result) is not int or result!=len(batch):
        raise ValueError("Unconfirmed batch result")
    return result

def sync(rows, writer):
    done=0
    for start in range(0,len(rows),BATCH):
        batch=rows[start:start+BATCH]
        try:
            if writer(batch)!=len(batch):
                raise ValueError("Unexpected batch count")
        except Exception:
            raise RuntimeError(f"Batch {start//BATCH+1} unconfirmed; {done} earlier rows confirmed. Re-run is idempotent.") from None
        done+=len(batch)
    return done

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile",type=Path)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    if args.profile.stat().st_size>20_000_000:
        raise SystemExit("Profile exceeds size limit")
    rows=prepare(json.loads(args.profile.read_text(encoding="utf-8")))
    print(json.dumps({"mode":"write" if args.write else "dry-run","candidates":len(rows),
        "by_source":dict(Counter(r["source_id"] for r in rows)),"publication_allowed":False}))
    if args.write:
        secret=os.environ.get("NN_SUPABASE_SECRET","")
        if not secret.startswith("sb_secret_"):
            raise SystemExit("Server-side Supabase secret required")
        print(json.dumps({"confirmed":sync(rows,lambda batch:submit(batch,secret))}))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
