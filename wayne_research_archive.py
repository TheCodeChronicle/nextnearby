"""Build an immutable, bounded research archive envelope. No database credentials."""
import argparse
import hashlib
import json
from pathlib import Path

MAX_BYTES = 2_000_000

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def envelope(county, report):
    if county != "wayne":
        raise ValueError("Unsupported county")
    if report.get("publication_allowed") is not False or not isinstance(report.get("records"), list):
        raise ValueError("Expected unpublished evidence report")
    rows = report["records"]
    if any(not isinstance(r, dict) or r.get("claim_verified") is not False or r.get("manual_review") is not True for r in rows):
        raise ValueError("Unverified review records required")
    body = {"schema_version":1,"county":county,"publication_allowed":False,"report":report}
    payload = canonical(body)
    if len(payload) > MAX_BYTES:
        raise ValueError("Archive size limit exceeded")
    return {"sha256":hashlib.sha256(payload).hexdigest(),"bytes":len(payload),"payload":body}

def verify(archive):
    body = archive["payload"]
    rebuilt = envelope(body["county"],body["report"])
    if rebuilt != archive:
        raise ValueError("Archive integrity check failed")
    return rebuilt

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parent
    if args.output.resolve() == root or root in args.output.resolve().parents:
        raise SystemExit("Output must be outside repository")
    if args.report.stat().st_size > MAX_BYTES:
        raise SystemExit("Input too large")
    archive = envelope("wayne",json.loads(args.report.read_text(encoding="utf-8")))
    verify(archive)
    args.output.write_bytes(canonical(archive))
    print("Archive fingerprint:",archive["sha256"])
    print("Archive payload bytes:",archive["bytes"])

if __name__ == "__main__":
    main()
