"""Run a fresh, review-only municipal synchronization on a trusted server."""
import argparse
import json
import os
from collections import Counter
from profile_expansion_apis import ROOT, profile
from sync_development_candidates import SOURCES, prepare, sync, submit

def run(write=False, fetch_profile=profile, writer=None):
    sources=[s for s in json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"] if s["id"] in SOURCES]
    if len(sources)!=len(SOURCES) or {s["id"] for s in sources}!=SOURCES:
        raise ValueError("Source registry incomplete")
    profiles=[fetch_profile(s) for s in sources]
    rows=prepare(profiles)
    if not rows:
        raise ValueError("Empty candidate set requires manual investigation")
    result={"mode":"write" if write else "dry-run","candidates":len(rows),
        "by_source":dict(Counter(r["source_id"] for r in rows)),
        "publication_allowed":False}
    if write:
        if writer is None:
            secret=os.environ.get("NN_SUPABASE_SECRET","")
            if not secret.startswith("sb_secret_"):
                raise ValueError("Server-side credential required")
            writer=lambda batch:submit(batch,secret)
        result["confirmed"]=sync(rows,writer)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    try:
        print(json.dumps(run(args.write)))
        return 0
    except Exception as exc:
        # Never log response bodies, credentials or candidate details.
        print(json.dumps({"status":"failed","error_type":type(exc).__name__}))
        return 1

if __name__=="__main__":
    raise SystemExit(main())
