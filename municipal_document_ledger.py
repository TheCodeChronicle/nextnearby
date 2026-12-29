"""Local review-only document ledger. Not an owner-facing or production database."""
import sqlite3
import json
import re
from pathlib import Path

def store_review(path, report):
    if report.get("publication_allowed") is not False or report.get("claim_verified") is not False or report.get("manual_review") is not True:
        raise ValueError("Review boundary violated")
    digest = report.get("document_sha256", "")
    if not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest):
        raise ValueError("Invalid fingerprint")
    if report.get("document_kind") not in ("html","pdf"):
        raise ValueError("Invalid document kind")
    records=report.get("records")
    if not isinstance(records,list) or any(not isinstance(r,dict) or r.get("claim_verified") is not False or r.get("manual_review") is not True for r in records):
        raise ValueError("Invalid review records")
    if report.get("status") != "review_required" or not records:
        raise ValueError("Only successful nonempty reviews can be retained")
    payload=json.dumps(report,sort_keys=True,ensure_ascii=True,allow_nan=False)
    if len(payload.encode("utf-8"))>2_000_000:
        raise ValueError("Review payload too large")
    # The calling application must provide a private, trusted local storage path.
    root=Path(__file__).resolve().parent
    target=Path(path).resolve()
    if target==root or root in target.parents:
        raise ValueError("Ledger must be outside repository")
    with sqlite3.connect(target,timeout=5) as db:
        db.execute("CREATE TABLE IF NOT EXISTS document_reviews (digest TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        result=db.execute("INSERT OR IGNORE INTO document_reviews(digest,payload) VALUES (?,?)",(digest,payload))
        status="stored" if result.rowcount==1 else "duplicate"
        if status=="duplicate":
            prior=db.execute("SELECT payload FROM document_reviews WHERE digest=?",(digest,)).fetchone()[0]
            if prior!=payload:
                status="metadata_conflict"
        return {"status":status,"document_sha256":digest,"publication_allowed":False}
