"""Owner workstation only. No web route, production writes or plaintext files."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone, timedelta
from protected_backup import cipher, create, generate_key, safe_path, LIMIT

MAGIC = b"NextNearby-application-snapshot-v1\0"
TABLES = {"nn_community_tips", "nn_google_token", "nn_owner_vault",
          "nn_seo_monitor", "nn_traffic_hourly"}
TABLES_V2 = TABLES | {"nn_development_candidates", "nn_development_review_events", "nn_municipal_alert_review_events", "nn_municipal_change_alerts", "nn_municipal_schedule_runs", "nn_municipal_sync_runs", "nn_performance_checks"}
TABLES_V2_SEO = TABLES_V2 | {"nn_seo_daily"}
TABLES_CURRENT = TABLES_V2_SEO | {"nn_autocare", "nn_autocare_log",
                                "nn_seo_daily_domain", "nn_seo_daily_prefix"}

# A single consistent application-only export for a trusted backup workstation.
# The explicit table list excludes sessions and never expands from user input.
CURRENT_QUERY = """
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL statement_timeout = '30s';
SET LOCAL row_security = off;
SET LOCAL search_path = pg_catalog;
SELECT jsonb_build_object('captured',transaction_timestamp(),'tables',jsonb_build_object(
""" + ",\n".join(
    f"'{name}', (SELECT coalesce(jsonb_agg(to_jsonb(t)), '[]'::jsonb) FROM public.{name} t)"
    for name in sorted(TABLES_CURRENT)
) + "));\nCOMMIT;\n"
QUERY = """
BEGIN READ ONLY;
SET LOCAL statement_timeout = '30s';
SET LOCAL search_path = pg_catalog;
SELECT jsonb_build_object('captured',s.captured,'tables',
 extensions.pgp_sym_decrypt(s.ciphertext,k.decrypted_secret)::jsonb)
FROM (SELECT captured,ciphertext FROM nn_recovery.snapshots
 ORDER BY captured DESC LIMIT 1) s
CROSS JOIN vault.decrypted_secrets k WHERE k.name='nn_recovery_v1';
COMMIT;
"""

def inspect_snapshot(data, fresh=False, expanded=False, current=False):
    if not data or len(data)>LIMIT:
        raise ValueError("Invalid snapshot size")
    doc=json.loads(data)
    if expanded and current:
        raise ValueError("Select one archive scope")
    scopes = (TABLES_CURRENT,) if current else ((TABLES_V2, TABLES_V2_SEO) if expanded else (TABLES,))
    if (not isinstance(doc, dict) or set(doc)!={"captured","tables"}
            or not isinstance(doc["tables"],dict) or set(doc["tables"]) not in scopes):
        raise ValueError("Unexpected data scope")
    stamp=datetime.fromisoformat(doc["captured"])
    if stamp.tzinfo is None or (fresh and not timedelta(0)<=datetime.now(timezone.utc)-stamp<=timedelta(hours=36)):
        raise ValueError("Check snapshot schedule")
    counts={}
    for name,rows in doc["tables"].items():
        if not isinstance(rows,list) or any(not isinstance(row,dict) for row in rows):
            raise ValueError("Invalid table")
        counts[name]=len(rows)
    if not counts["nn_owner_vault"]:
        raise ValueError("Missing owner vault")
    return {"captured":stamp.isoformat(),"counts":counts}

def read_latest(expanded=False,current=False):
    if current and expanded:
        raise ValueError("Select one archive scope")
    query = CURRENT_QUERY if current else QUERY
    if expanded:
        query = QUERY.replace("nn_recovery.snapshots", "nn_recovery.snapshots_v2").replace("nn_recovery_v1", "nn_recovery_v2")
    # Dedicated libpq service, certificate-verified TLS, no interactive passwords.
    process=subprocess.run(["psql","-XqAtw","-v","ON_ERROR_STOP=1",
        "service=nextnearby_backup sslmode=verify-full connect_timeout=10"],
        input=query.encode(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=45)
    if process.returncode:
        raise RuntimeError("Snapshot read failed")
    return process.stdout

def verify(archive,key,expanded=False,current=False):
    path=safe_path(archive)
    if not path.is_file() or path.stat().st_size>LIMIT+len(MAGIC)+28:
        raise ValueError("Invalid archive")
    data=path.read_bytes()
    if not data.startswith(MAGIC):
        raise ValueError("Unknown archive format")
    offset=len(MAGIC)
    return inspect_snapshot(cipher(key).decrypt(data[offset:offset+12],data[offset+12:],MAGIC), expanded=expanded,current=current)

def private_destination(path):
    p=safe_path(path)
    if "public_html" in p.parts or "wwwroot" in p.parts or "htdocs" in p.parts:
        raise ValueError("Use private storage outside the website")
    return p

def export(archive,key,reader=None,expanded=False,current=False):
    private_destination(archive)
    private_destination(key)
    if safe_path(archive).parent==safe_path(key).parent:
        raise ValueError("Separate the archive and the key")
    aes=cipher(key)
    data=reader() if reader is not None else read_latest(expanded,current)
    expected=inspect_snapshot(data, fresh=True, expanded=expanded,current=current)
    nonce=os.urandom(12)
    create(archive,MAGIC+nonce+aes.encrypt(nonce,data,MAGIC))
    actual=verify(archive,key,expanded=expanded,current=current)
    if expected!=actual:
        raise ValueError("Archive verification failed")
    return actual

def export_saved_current(archive,key):
    # Read the latest encrypted v2 snapshot, requiring all current tables.
    return export(archive,key,reader=lambda:read_latest(expanded=True),current=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["keygen","export","verify"])
    parser.add_argument("key",type=Path)
    parser.add_argument("archive",nargs="?",type=Path)
    scope=parser.add_mutually_exclusive_group()
    scope.add_argument("--saved-current",action="store_true",help="Use a saved 17-table encrypted snapshot")
    scope.add_argument("--expanded",action="store_true",help="Use a 12- or 13-table v2 snapshot")
    scope.add_argument("--current",action="store_true",help="Use the 17-table live application scope")
    args=parser.parse_args()
    try:
        if args.action=="keygen":
            generate_key(private_destination(args.key))
        elif args.saved_current and args.action=="export":
            print(json.dumps(export_saved_current(args.archive,args.key)))
        else:
            print(json.dumps((export if args.action=="export" else verify)(args.archive,args.key,expanded=args.expanded,current=args.current or args.saved_current)))
    except Exception:
        raise SystemExit("Recovery operation failed. Check local permissions, snapshot age, database service and key.")
