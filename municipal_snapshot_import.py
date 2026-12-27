"""Offline import of owner-supplied official municipal archive snapshots.
No network access, database writes or publication."""
import argparse
import hashlib
import json
from pathlib import Path
from aberdeen_archive import extract
from durham_notifications import parse_notice

MAX_BYTES = 2_000_000
SOURCES = {
    "aberdeen-town": ("Aberdeen", "Town Board", "https://www.townofaberdeen.net/agendalist.aspx?categoryid=850&id=20824"),
    "aberdeen-planning": ("Aberdeen", "Planning Board", "https://www.townofaberdeen.net/agendalist.aspx?categoryid=913&id=20824"),
}

def review_snapshot(source, raw, notice_url=None, issued=None):
    if source not in SOURCES and source != "durham-notice":
        raise ValueError("Unsupported source")
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("Invalid snapshot size")
    page = raw.decode("utf-8-sig", errors="strict")
    if source == "durham-notice":
        if not notice_url or not issued:
            raise ValueError("Official notice URL and issue date required")
        report = parse_notice(page, notice_url, issued)
        rows = [dict(row, manual_review=True, claim_verified=False, publish=False) for row in report["records"]]
        return {"schema_version": 1, "publication_allowed": False,
                "source": source, "archive_source": notice_url,
                "snapshot_sha256": hashlib.sha256(raw).hexdigest(),
                "provenance": "owner_supplied_unverified_snapshot",
                "status": "review_required" if rows else "no_records_extracted",
                "records": rows, "warnings": report["warnings"]}
    if notice_url is not None or issued is not None:
        raise ValueError("Notice metadata applies only to Durham")
    town, board, url = SOURCES[source]
    report = extract(page, board)
    rows = [dict(r, town=town, archive_source=url, manual_review=True,
                 claim_verified=False) for r in report["records"]]
    return {"schema_version": 1, "publication_allowed": False,
            "source": source, "archive_source": url,
            "snapshot_sha256": hashlib.sha256(raw).hexdigest(),
            "provenance": "owner_supplied_unverified_snapshot",
            "status": "review_required" if rows else "no_records_extracted",
            "records": rows}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", choices=sorted([*SOURCES, "durham-notice"]), required=True)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--notice-url")
    p.add_argument("--issued")
    args = p.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if root == output or root in output.parents:
        p.error("Review output must remain outside repository")
    with args.input.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    result = review_snapshot(args.source, raw, args.notice_url, args.issued)
    with output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["status"], len(result["records"]))

if __name__ == "__main__":
    main()
