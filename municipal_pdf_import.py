"""Bounded offline PDF evidence extraction. Never publishes or verifies claims."""
import hashlib
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from wayne_document_review import classify

MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 20
HOSTS = {"Aberdeen": {"www.townofaberdeen.net"}, "Durham": {"www.durhamnc.gov", "cityordinances.durhamnc.gov"}}

def read_pages(raw):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input.pdf"
        path.write_bytes(raw)
        result = subprocess.run(
            ["pdftotext", "-f", "1", "-l", str(MAX_PAGES), "-layout", str(path), "-"],
            capture_output=True, timeout=20, check=True)
        if len(result.stdout) > 2_000_000:
            raise ValueError("Extracted text exceeds limit")
        return result.stdout.decode("utf-8", errors="replace").split("\f")[:MAX_PAGES]

def review_pdf(town, source, raw, reader=read_pages):
    u = urlsplit(source)
    if town not in HOSTS or u.scheme != "https" or u.netloc not in HOSTS[town] or u.fragment or not u.path or u.path == "/":
        raise ValueError("Unsupported municipal evidence source")
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES or not raw.startswith(b"%PDF-"):
        raise ValueError("Invalid or oversized PDF")
    report = {"schema_version": 1, "publication_allowed": False,
              "town": town, "source_url": source,
              "sha256": hashlib.sha256(raw).hexdigest(),
              "provenance": "owner_supplied_unverified_document",
              "manual_review": True, "claim_verified": False,
              "page_limit": MAX_PAGES, "records": []}
    try:
        pages = reader(raw)[:MAX_PAGES]
        if not any(page.strip() for page in pages):
            return dict(report, status="no_text_manual_review")
        rows = [dict(row, manual_review=True, claim_verified=False) for row in classify(pages)]
        return dict(report, status="review_required" if rows else "no_evidence_extracted", records=rows)
    except (OSError, ValueError, subprocess.SubprocessError):
        return dict(report, status="extraction_failed")
