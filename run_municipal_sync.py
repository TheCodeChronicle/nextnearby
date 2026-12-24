"""Run a fresh, review-only municipal synchronization on a trusted server."""
import argparse
import json
import os
import urllib.request
from datetime import datetime, timezone
from collections import Counter
from profile_expansion_apis import ROOT, profile
from sync_development_candidates import SOURCES, prepare, sync, submit, NoRedirect, ENDPOINT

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
        "publication_allowed":False,
        "conflicts":sum(p["staging_summary"].get("conflicts",0) for p in profiles),
        "duplicate_groups":sum(p["staging_summary"].get("duplicates",0) for p in profiles)}
    if write:
        if writer is None:
            secret=os.environ.get("NN_SUPABASE_SECRET","")
            if not secret.startswith("sb_secret_"):
                raise ValueError("Server-side credential required")
            writer=lambda batch:submit(batch,secret)
        result["confirmed"]=sync(rows,writer)
    return result

def record_history(row, secret):
    if not secret.startswith("sb_secret_"):
        raise ValueError("Server-side credential required for history")
    url=ENDPOINT.rsplit("/rpc/",1)[0]+"/nn_municipal_sync_runs"
    request=urllib.request.Request(url,data=json.dumps(row).encode("utf-8"),
        headers={"apikey":secret,"Content-Type":"application/json","Prefer":"return=minimal"},method="POST")
    with urllib.request.build_opener(NoRedirect()).open(request,timeout=15) as response:
        if response.status not in (200,201,204):
            raise RuntimeError("History write unconfirmed")

def monitored_run(write=False, runner=run, history_writer=None):
    started=datetime.now(timezone.utc).isoformat()
    row={"started_at":started,"mode":"write" if write else "dry-run"}
    try:
        result=runner(write)
    except Exception as exc:
        row.update(status="failed",error_type=type(exc).__name__)
        if history_writer is not None:
            try:
                history_writer({**row,"finished_at":datetime.now(timezone.utc).isoformat()})
            except Exception:
                print(json.dumps({"history_status":"unconfirmed"}))
        raise
    row.update(status="success",candidates=result["candidates"],
        confirmed=result.get("confirmed"),conflicts=result["conflicts"],
        duplicate_groups=result["duplicate_groups"])
    if history_writer is not None:
        try:
            history_writer({**row,"finished_at":datetime.now(timezone.utc).isoformat()})
        except Exception:
            raise RuntimeError("Sync completed but history write unconfirmed") from None
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--record-history",action="store_true")
    args=parser.parse_args()
    try:
        # Production writes always require persistent monitoring.
        history_writer=None
        if args.write or args.record_history:
            secret=os.environ.get("NN_SUPABASE_SECRET","")
            if not secret.startswith("sb_secret_"):
                raise ValueError("Server-side credential required")
            history_writer=lambda row:record_history(row,secret)
        print(json.dumps(monitored_run(args.write,history_writer=history_writer)))
        return 0
    except Exception as exc:
        print(json.dumps({"status":"failed","error_type":type(exc).__name__}))
        return 1

if __name__=="__main__":
    raise SystemExit(main())
