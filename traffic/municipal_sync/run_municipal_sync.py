"""Run a fresh, review-only municipal synchronization on a trusted server."""
import argparse
import json
import os
import urllib.request
from urllib.parse import urlencode
from municipal_change_detection import compare, build_alerts, FIELDS
from datetime import datetime, timezone
from collections import Counter
from profile_expansion_apis import ROOT, profile
from sync_development_candidates import SOURCES, prepare, sync, submit, NoRedirect, ENDPOINT
from wake_sync_adapter import WAKE_SOURCES, prepare_wake, submit_wake
from harnett_sync_adapter import SOURCE as HARNETT_SOURCE, prepare_harnett, submit_harnett
from clayton_sync_adapter import SOURCE as CLAYTON_SOURCE, prepare_clayton, submit_clayton

def stored_snapshot(secret, include_wake=False, include_harnett=False, include_clayton=False):
    active_sources=SOURCES | (WAKE_SOURCES if include_wake else set()) | ({HARNETT_SOURCE} if include_harnett else set()) | ({CLAYTON_SOURCE} if include_clayton else set())
    if not secret.startswith("sb_secret_"):
        raise ValueError("Server-side credential required")
    base=ENDPOINT.rsplit("/rpc/",1)[0]+"/nn_development_candidates"
    rows=[]
    for offset in range(0,20500,500):
        query=urlencode({"select":",".join(("source_key",*FIELDS)),
            "source_id":"in.("+",".join(sorted(active_sources))+")",
            "order":"source_key.asc","limit":"500","offset":str(offset)})
        req=urllib.request.Request(base+"?"+query,headers={"apikey":secret})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=20) as response:
            raw=response.read(2_000_001)
        if len(raw)>2_000_000:
            raise ValueError("Snapshot response too large")
        page=json.loads(raw)
        if not isinstance(page,list) or len(page)>500:
            raise ValueError("Invalid snapshot response")
        rows.extend(page)
        if len(rows)>20000:
            raise ValueError("Snapshot record limit exceeded")
        if len(page)<500:
            return rows
    raise ValueError("Snapshot completeness unconfirmed")

def run(write=False, fetch_profile=profile, writer=None, snapshot_reader=None, alert_writer=None, include_wake=False, wake_loader=prepare_wake, wake_writer=None, include_harnett=False, harnett_loader=prepare_harnett, harnett_writer=None, include_clayton=False, clayton_loader=prepare_clayton, clayton_writer=None):
    sources=[s for s in json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"] if s["id"] in SOURCES]
    if len(sources)!=len(SOURCES) or {s["id"] for s in sources}!=SOURCES:
        raise ValueError("Source registry incomplete")
    profiles=[fetch_profile(s) for s in sources]
    rows=prepare(profiles)
    wake_rows=wake_loader(json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"]) if include_wake else []
    if include_wake and not wake_rows:
        raise ValueError("Empty Wake candidate set")
    harnett_rows=harnett_loader(json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"]) if include_harnett else []
    if include_harnett and not harnett_rows:
        raise ValueError("Empty Harnett candidate set")
    clayton_rows=clayton_loader(json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"]) if include_clayton else []
    if include_clayton and not clayton_rows:
        raise ValueError("Empty Clayton candidate set")
    rows=rows+wake_rows+harnett_rows+clayton_rows
    if len(rows)>20000:
        raise ValueError("Combined candidate limit exceeded")
    if not rows:
        raise ValueError("Empty candidate set requires manual investigation")
    result={"mode":"write" if write else "dry-run","candidates":len(rows),
        "by_source":dict(Counter(r["source_id"] for r in rows)),
        "publication_allowed":False,
        "conflicts":sum(p["staging_summary"].get("conflicts",0) for p in profiles),
        "duplicate_groups":sum(p["staging_summary"].get("duplicates",0) for p in profiles)}
    result["postal_review"] = sum("postal_city_conflict_manual_review" in row["review_flags"]
                                  for row in rows if row["source_id"] in SOURCES)
    # Summary only. Never return identifiers, addresses or raw source values.
    result["conflict_summary"] = [
        {"source":p["id"], "count":len(p["staging"]["conflicts"]),
         "holds":dict(Counter(reason for item in p["staging"]["conflicts"]
                              for reason in item.get("holds", []))),
         "fields":dict(Counter(field for item in p["staging"]["conflicts"]
                               for field in item.get("differences", [])))}
        for p in profiles if p["staging"]["conflicts"]]
    if snapshot_reader is not None:
        previous=snapshot_reader()
        delta=compare(rows,previous)
        if alert_writer is not None:
            alerts=build_alerts(rows,previous)
            alert_writer(alerts)
        result["changes"]={k:len(delta[k]) for k in ("new","changed","unchanged","not_observed")}
        result["changed_field_counts"]=delta["changed_field_counts"]
    elif alert_writer is not None:
        raise ValueError("Alert writer requires comparison snapshot")
    if write:
        if snapshot_reader is None and writer is None:
            raise ValueError("Production imports require a comparison snapshot")
        if writer is None:
            secret=os.environ.get("NN_SUPABASE_SECRET","")
            if not secret.startswith("sb_secret_"):
                raise ValueError("Server-side credential required")
            writer=lambda batch:submit(batch,secret)
        cumberland_rows=[r for r in rows if r["source_id"] in SOURCES]
        if include_wake and wake_writer is None:
            secret=os.environ.get("NN_SUPABASE_SECRET","")
            if not secret.startswith("sb_secret_"):
                raise ValueError("Server-side credential required")
            wake_writer=lambda batch:submit_wake(batch,secret)
        if include_harnett and harnett_writer is None:
            secret=os.environ.get("NN_SUPABASE_SECRET","")
            if not secret.startswith("sb_secret_"):
                raise ValueError("Server-side credential required")
            harnett_writer=lambda batch:submit_harnett(batch,secret)
        if include_clayton and clayton_writer is None:
            secret=os.environ.get("NN_SUPABASE_SECRET","")
            if not secret.startswith("sb_secret_"):
                raise ValueError("Server-side credential required")
            clayton_writer=lambda batch:submit_clayton(batch,secret)
        result["confirmed"]=sync(cumberland_rows,writer)
        if include_wake:
            result["confirmed"]+=sync(wake_rows,wake_writer)
        if include_harnett:
            result["confirmed"]+=sync(harnett_rows,harnett_writer)
        if include_clayton:
            result["confirmed"]+=sync(clayton_rows,clayton_writer)
    return result

def record_alerts(rows,secret):
    if not secret.startswith("sb_secret_"):
        raise ValueError("Server-side credential required for alerts")
    if len(rows)>20000:
        raise ValueError("Alert limit exceeded")
    url=ENDPOINT.rsplit("/rpc/",1)[0]+"/nn_municipal_change_alerts?on_conflict=fingerprint"
    for offset in range(0,len(rows),100):
        batch=rows[offset:offset+100]
        request=urllib.request.Request(url,data=json.dumps(batch).encode("utf-8"),
            headers={"apikey":secret,"Content-Type":"application/json","Prefer":"resolution=ignore-duplicates,return=minimal"},method="POST")
        with urllib.request.build_opener(NoRedirect()).open(request,timeout=15) as response:
            if response.status not in (200,201,204):
                raise RuntimeError("Alert batch write unconfirmed")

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
        comparison={}
        if "changes" in result:
            changes=result["changes"]
            keys=("new","changed","unchanged","not_observed")
            if not isinstance(changes,dict) or set(changes)!=set(keys) or any(type(changes[k]) is not int or not 0<=changes[k]<=20000 for k in keys) or sum(changes[k] for k in keys[:3])!=result["candidates"]:
                raise ValueError("Invalid comparison totals")
            comparison={k+"_candidates":changes[k] for k in keys}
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
        duplicate_groups=result["duplicate_groups"],**comparison)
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
        include_wake=os.environ.get("NN_MUNICIPAL_WAKE_IMPORTS")=="enabled"
        include_harnett=os.environ.get("NN_MUNICIPAL_HARNETT_IMPORTS")=="enabled"
        include_clayton=os.environ.get("NN_MUNICIPAL_CLAYTON_IMPORTS")=="enabled"
        runner=run
        if history_writer is not None:
            runner=lambda write:run(write,snapshot_reader=lambda:stored_snapshot(secret,include_wake,include_harnett,include_clayton),alert_writer=lambda rows:record_alerts(rows,secret),include_wake=include_wake,include_harnett=include_harnett,include_clayton=include_clayton)
        print(json.dumps(monitored_run(args.write,runner=runner,history_writer=history_writer)))
        return 0
    except Exception as exc:
        print(json.dumps({"status":"failed","error_type":type(exc).__name__}))
        return 1

if __name__=="__main__":
    raise SystemExit(main())
