"""Collect Cumberland planning document candidates into a separate review report."""
import argparse
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from cumberland_planning_documents import discover, discover_inline, HOST
from municipal_source_priorities import candidates, shared_sources, ROOT

MAX_BYTES = 12_000_000  # County public notice index exceeded the original 2 MB cap.

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch(url):
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc != HOST:
        raise ValueError("Unapproved source origin")
    with build_opener(NoRedirect()).open(Request(url, headers={"User-Agent": "NextNearby municipal research"}), timeout=20) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Expected HTML index")
        payload = response.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise ValueError("Index exceeds size limit")
        return payload.decode("utf-8", errors="replace")

def collect(root=ROOT, loader=fetch):
    documents, outcomes = {}, []
    for source in shared_sources(candidates(root)):
        url = source["url"]
        try:
            page = loader(url)
            rows = discover(page, url) + discover_inline(page, url)
            outcomes.append({"url": url, "status": "candidates_found" if rows else "no_matching_links", "count": len(rows)})
            for row in rows:
                key = row.get("candidate_key", "pdf:" + row["url"])
                item = documents.setdefault(key, dict(row, index_urls=[], potential_service_areas=[]))
                item["index_urls"] = sorted(set(item["index_urls"] + [url]))
                item["potential_service_areas"] = sorted(set(item["potential_service_areas"] + source["towns"]))
                item["case_ids"] = sorted(set(item["case_ids"] + row["case_ids"]))
        except (OSError, ValueError) as exc:
            outcomes.append({"url": url, "status": "source_error", "error": str(exc)[:300]})
    rows = []
    for key, item in sorted(documents.items()):
        identity = item.get('candidate_key', item['url'])
        rows.append(dict(item, id=hashlib.sha256(identity.encode()).hexdigest()[:24],
                         jurisdiction=None, review_status="pending_manual_review"))
    return {"schema_version": 1, "collected_at": datetime.now(timezone.utc).isoformat(),
            "publication_allowed": False, "scope": "Document links and inline notice headings only; service areas are not project jurisdictions.",
            "sources": outcomes, "record_count": len(rows), "records": rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit("Choose a review output outside the repository.")
    report = collect()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"record_count": report["record_count"], "sources": report["sources"]}))
    return int(any(s["status"] == "source_error" for s in report["sources"]))

if __name__ == "__main__":
    raise SystemExit(main())
