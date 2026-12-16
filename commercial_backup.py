"""Offline backup and recovery for synthetic commercial databases.
Recovery creates a new database and never overwrites the current one.
Stop the local admin before recovery. Keep backups outside the repository.
"""
import argparse
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path
from monetization import load,validate
from promotions import normalize_offer
from sponsorships import campaign,validate_schedule

ROOT=Path(__file__).resolve().parent

def safe_path(path):
    p=Path(path).resolve()
    if p==ROOT or ROOT in p.parents:
        raise ValueError("Use a path outside the repository")
    return p

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def inspect(path):
    path=safe_path(path)
    if not path.is_file():
        raise ValueError("Database missing")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
            raise ValueError("SQLite integrity failure")
        tables={r[0]:r[1] for r in db.execute("SELECT name,type FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
        if "identities" in tables or "identity_events" in tables:
            if tables.pop("identities",None)!="table" or tables.pop("identity_events",None)!="table":
                raise ValueError("Incomplete identity schema")
            from identity_store import check_identities
            check_identities(db)
        if tables!={"records":"table","audit":"table"}:
            raise ValueError("Unexpected database schema")
        records=db.execute("SELECT kind,id,version,payload FROM records").fetchall()
        audit=db.execute("SELECT kind,id,version,before_json,after_json FROM audit ORDER BY seq").fetchall()
        config=load()
        for kind,key,version,payload in records:
            if kind=="pricing" and key=="membership":
                config=validate(json.loads(payload))
        campaigns=[]
        current={}
        for kind,key,version,payload in records:
            raw=json.loads(payload)
            if type(version) is not int or version<1:
                raise ValueError("Invalid record version")
            if kind=="campaign":
                raw.pop("duration_days",None)
                checked=campaign(raw,config)
                if checked["id"]!=key:raise ValueError("Campaign identity mismatch")
                campaigns.append(checked)
            elif kind=="offer":
                raw.pop("duration_days",None)
                if normalize_offer(raw,config)["code"]!=key:raise ValueError("Offer identity mismatch")
            elif kind=="proposal":
                from partner_review import validate as validate_proposal
                validate_proposal(key,raw)
            elif kind=="member":
                from accounts import validate_member
                validate_member(key,raw,config)
            elif (kind,key)!=("pricing","membership"):
                raise ValueError("Unknown record type")
            current[(kind,key)]=(version,payload)
        validate_schedule(campaigns)
        last={}
        for kind,key,version,before,after in audit:
            json.loads(after)
            if before is not None:json.loads(before)
            prev=last.get((kind,key))
            if version!=(prev[0]+1 if prev else 1) or (prev and before!=prev[1]):
                raise ValueError("Broken audit chain")
            last[(kind,key)]=(version,after)
        if current!=last:
            raise ValueError("Audit history does not match current records")
        return {"records":len(records),"audit_events":len(audit)}

def copy_new(source,destination):
    source=safe_path(source)
    destination=safe_path(destination)
    if not source.is_file():raise ValueError("Source missing")
    # Exclusive creation prevents accidental overwrites.
    fd=os.open(destination,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as src,closing(sqlite3.connect(destination)) as dst:
            src.backup(dst)
        info=inspect(destination)
        return info
    except BaseException:
        destination.unlink(missing_ok=True)
        raise

def backup(source,destination):
    destination=safe_path(destination)
    manifest=destination.with_suffix(destination.suffix+".manifest.json")
    if manifest.exists():raise FileExistsError(manifest)
    info=copy_new(source,destination)
    metadata={"format":1,"mode":"test","created_at":datetime.now(timezone.utc).isoformat(),"sha256":digest(destination),**info}
    try:
        with manifest.open("x",encoding="utf-8") as f:json.dump(metadata,f,indent=2)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return metadata

def restore(source,destination):
    source=safe_path(source)
    manifest=source.with_suffix(source.suffix+".manifest.json")
    meta=json.loads(manifest.read_text(encoding="utf-8"))
    if meta.get("format")!=1 or meta.get("mode")!="test" or meta.get("sha256")!=digest(source):
        raise ValueError("Backup checksum or manifest mismatch")
    info=inspect(source)
    if any(info[k]!=meta.get(k) for k in info):raise ValueError("Backup count mismatch")
    return copy_new(source,destination)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("backup","verify","restore"))
    p.add_argument("source")
    p.add_argument("destination",nargs="?")
    a=p.parse_args()
    if a.action=="verify":result=inspect(a.source)
    else:
        if not a.destination:p.error("Destination required")
        result=(backup if a.action=="backup" else restore)(a.source,a.destination)
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
