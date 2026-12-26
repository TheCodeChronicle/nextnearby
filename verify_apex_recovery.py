"""Review-only Apex redirect candidate verification; never modify public records."""
import json
import re
import ssl
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPSHandler
from urllib.error import HTTPError, URLError
from research_source_monitor import NoRedirect, allowed

ROOT = Path(__file__).resolve().parent
INVENTORY = ROOT / "research/apex-document-recovery-2026-12-26.json"

def identity(url):
    try:
        p = urlsplit(url)
        if not allowed(url) or p.hostname not in {"apexnc.org", "www.apexnc.org"} or p.query or p.fragment:
            return None
        m = re.fullmatch(r"/DocumentCenter/View/([0-9]+)(?:/[A-Za-z0-9_.%-]+)?/?", p.path)
        return m.group(1) if m else None
    except (ValueError, TypeError):
        return None

def verify(row, opener):
    original = row.get("original_url")
    candidate = row.get("document_availability_evidence", {}).get("candidate_url")
    result = {"record_key": row["record_key"], "original_url": original,
              "candidate_url": candidate, "claim_verified": False,
              "content_verified": False, "publication_allowed": False}
    if not identity(original) or identity(original) != identity(candidate):
        return {**result, "status": "identity_review"}
    req = Request(candidate, headers={"Range": "bytes=0-1023",
                  "User-Agent": "TriangleResearchMonitor/1.0 (public document review)"})
    try:
        with opener.open(req, timeout=8) as response:
            code = response.status
            prefix = response.read(1024)
            mime = response.headers.get("Content-Type", "").split(";")[0].lower()
            pdf = prefix.startswith(b"%PDF-")
            return {**result, "http_status": code, "content_type": mime,
                    "pdf_signature": pdf, "status": "pdf_candidate" if code in (200,206) and pdf else "manual_content_review"}
    except HTTPError as exc:
        code = exc.code
        exc.close()
        return {**result, "http_status": code, "status": "http_review"}
    except (URLError, OSError, ValueError):
        return {**result, "status": "network_review"}

def run():
    data = json.loads(INVENTORY.read_text())
    if data.get("publication_allowed") is not False:
        raise ValueError("Review hold missing")
    rows = [r for r in data["records"] if r.get("document_availability_evidence", {}).get("candidate_url")]
    if len(rows) > 20:
        raise ValueError("Request budget exceeded")
    opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    results = []
    for row in rows:
        results.append(verify(row, opener))
        time.sleep(1)
    return {"publication_allowed": False, "records": results}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
