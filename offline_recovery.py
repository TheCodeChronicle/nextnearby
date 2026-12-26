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

def inspect_snapshot(data, fresh=False, expanded=False):
    if not data or len(data)>LIMIT:
        raise ValueError("Invalid snapshot size")
    doc=json.loads(data)
    if set(doc)!={"captured","tables"} or set(doc["tables"])!=(TABLES_V2 if expanded else TABLES):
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

def read_latest(expanded=False):
    # Dedicated libpq service, certificate-verified TLS, no interactive passwords.
    process=subprocess.run(["psql","-XqAtw","-v","ON_ERROR_STOP=1",
        "service=nextnearby_backup sslmode=verify-full connect_timeout=10"],
        input=(QUERY.replace("nn_recovery.snapshots", "nn_recovery.snapshots_v2").replace("nn_recovery_v1", "nn_recovery_v2") if expanded else QUERY).encode(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=45)
    if process.returncode:
        raise RuntimeError("Snapshot read failed")
    return process.stdout

def verify(archive,key,expanded=False):
    path=safe_path(archive)
    if not path.is_file() or path.stat().st_size>LIMIT+len(MAGIC)+28:
        raise ValueError("Invalid archive")
    data=path.read_bytes()
    if not data.startswith(MAGIC):
        raise ValueError("Unknown archive format")
    offset=len(MAGIC)
    return inspect_snapshot(cipher(key).decrypt(data[offset:offset+12],data[offset+12:],MAGIC), expanded=expanded)

def export(archive,key,reader=None,expanded=False):
    if safe_path(archive).parent==safe_path(key).parent:
        raise ValueError("Separate the archive and the key")
    aes=cipher(key)
    data=reader() if reader is not None else read_latest(expanded)
    expected=inspect_snapshot(data, fresh=True, expanded=expanded)
    nonce=os.urandom(12)
    create(archive,MAGIC+nonce+aes.encrypt(nonce,data,MAGIC))
    actual=verify(archive,key,expanded=expanded)
    if expected!=actual:
        raise ValueError("Archive verification failed")
    return actual

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["keygen","export","verify"])
    parser.add_argument("key",type=Path)
    parser.add_argument("archive",nargs="?",type=Path)
    parser.add_argument("--expanded",action="store_true",help="Require all twelve v2 application tables")
    args=parser.parse_args()
    try:
        if args.action=="keygen":
            generate_key(args.key)
        else:
            print(json.dumps((export if args.action=="export" else verify)(args.archive,args.key,expanded=args.expanded)))
    except Exception:
        raise SystemExit("Recovery operation failed. Check local permissions, snapshot age, database service and key.")
