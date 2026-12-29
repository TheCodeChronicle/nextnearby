"""Unified offline evidence review; no network or publication."""
import argparse
import json
from pathlib import Path
from municipal_snapshot_import import review_snapshot, SOURCES, MAX_BYTES as HTML_LIMIT
from municipal_pdf_import import review_pdf, HOSTS, MAX_BYTES as PDF_LIMIT
from municipal_document_ledger import store_review

def review_document(raw, *, kind, source=None, town=None, url=None, issued=None):
    if kind == "html":
        if town is not None:
            raise ValueError("HTML town is determined by source")
        result = review_snapshot(source, raw, url, issued)
        digest = result["snapshot_sha256"]
    elif kind == "pdf":
        if source is not None or issued is not None:
            raise ValueError("Unexpected PDF metadata")
        result = review_pdf(town, url, raw)
        digest = result["sha256"]
    else:
        raise ValueError("Unsupported document format")
    if result["publication_allowed"] is not False:
        raise ValueError("Review boundary violated")
    return dict(result, document_kind=kind, document_sha256=digest,
                manual_review=True, claim_verified=False)

def import_to_ledger(raw, *, ledger_path, **metadata):
    report = review_document(raw, **metadata)
    if report.get("status") != "review_required" or not report.get("records"):
        return {"report": report, "ledger": {"status": "not_stored", "publication_allowed": False}}
    return {"report": report, "ledger": store_review(ledger_path, report)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=["html","pdf"], required=True)
    parser.add_argument("--source", choices=[*SOURCES,"durham-notice"])
    parser.add_argument("--town", choices=sorted(HOSTS))
    parser.add_argument("--url")
    parser.add_argument("--issued")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, help="Optional private local review ledger")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if output == root or root in output.parents:
        parser.error("Review output must remain outside repository")
    limit = HTML_LIMIT if args.kind == "html" else PDF_LIMIT
    with args.input.open("rb") as f:
        raw = f.read(limit + 1)
    report = review_document(raw, kind=args.kind, source=args.source,
                             town=args.town, url=args.url, issued=args.issued)
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(report["status"], len(report["records"]))
    if args.ledger is not None and report.get("status") == "review_required" and report.get("records"):
        print("Ledger:", store_review(args.ledger, report)["status"])

if __name__ == "__main__":
    main()
