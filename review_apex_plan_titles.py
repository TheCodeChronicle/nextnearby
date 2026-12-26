"""Bounded Apex plan title review. Matching text is evidence, not publication approval."""
import argparse
import hashlib
import json
import re
import ssl
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler, HTTPSHandler
from urllib.error import HTTPError, URLError
from verify_apex_recovery import INVENTORY, identity
from research_source_monitor import NoRedirect

MAX_BYTES = 12 * 1024 * 1024
# Explicit phrases only. Phase and scope distinctions remain separately visible.
PHRASES = {
 "fid:574": ["ashburn"],
 "fid:707": ["perry road", "yard waste"],
 "fid:709": ["2320", "ten ten"],
 "fid:710": ["hopson gateway"],
 "fid:711": ["childrens health", "grading"],
 "fid:712": ["childrens health", "infrastructure"],
 "fid:713": ["reserve at westford"],
 "fid:714": ["new hill commons"],
 "fid:716": ["welch homestead"],
 "fid:717": ["apex gateway", "2c", "grading"],
 "fid:718": ["public safety campus"],
 "fid:719": ["jordan lutheran", "grading"],
 "fid:720": ["reserve at westford", "grading"],
 "fid:721": ["atlantic union"],
 "fid:722": ["smith road"],
 "fid:724": ["sheetz", "humie olive"],
 "fid:725": ["ivy gate"],
 "fid:726": ["veridea south", "industrial", "2"],
 "fid:733": ["apex gateway", "2b2"],
}

def normalize(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower().replace("’", "").replace("'", "")))

def match_title(text, phrases):
    normalized = " " + normalize(text) + " "
    return [p for p in phrases if " " + normalize(p) + " " in normalized]

def review(row, opener, max_bytes=MAX_BYTES):
    if not isinstance(max_bytes, int) or not 1 <= max_bytes <= 64 * 1024 * 1024:
        raise ValueError("Invalid document byte budget")
    key = row["record_key"]
    original = row["original_url"]
    candidate = row.get("document_availability_evidence", {}).get("candidate_url")
    phrases = PHRASES.get(key, [])
    result = {"record_key": key, "candidate_url": candidate, "claim_verified": False,
              "content_verified": False, "publication_allowed": False}
    if not identity(original) or identity(original) != identity(candidate) or not phrases:
        return {**result, "status": "identity_review"}
    try:
        request = Request(candidate, headers={"User-Agent": "TriangleResearchMonitor/1.0 (public plan review)"})
        with opener.open(request, timeout=10) as response:
            if response.status != 200:
                return {**result, "status": "http_review", "http_status": response.status}
            # Stream into bounded memory in chunks, with a total elapsed-time cap.
            declared = response.headers.get("Content-Length")
            if declared and declared.isdecimal() and int(declared) > max_bytes:
                return {**result, "status": "size_limit", "declared_bytes": int(declared)}
            chunks, total, started = [], 0, time.monotonic()
            while True:
                if time.monotonic() - started > 45:
                    return {**result, "status": "download_time_limit"}
                chunk = response.read(min(65536, max_bytes + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > max_bytes:
                    return {**result, "status": "size_limit"}
            data = b"".join(chunks)
        if not data.startswith(b"%PDF-"):
            return {**result, "status": "non_pdf"}
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "source.pdf"
            output = Path(tmp) / "title.txt"
            pdf.write_bytes(data)
            subprocess.run(["pdftotext", "-f", "1", "-l", "2", "-layout", str(pdf), str(output)],
                           check=True, timeout=15, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with output.open("r", encoding="utf-8", errors="replace") as stream:
                text = stream.read(200000)
        matched = match_title(text, phrases)
        return {**result, "status": "title_match_candidate" if len(matched) == len(phrases) else "manual_title_review",
                "sha256": hashlib.sha256(data).hexdigest(), "matched_phrases": matched,
                "expected_phrases": phrases, "pages_checked": "1-2", "text_present": bool(text.strip())}
    except HTTPError as exc:
        code = exc.code
        exc.close()
        return {**result, "status": "http_review", "http_status": code}
    except (URLError, OSError, ValueError, subprocess.SubprocessError):
        return {**result, "status": "manual_review"}

def run(max_bytes=MAX_BYTES):
    inventory = json.loads(INVENTORY.read_text())
    if inventory.get("publication_allowed") is not False:
        raise ValueError("Missing review hold")
    rows = [r for r in inventory["records"] if r.get("document_availability_evidence", {}).get("candidate_url")]
    if len(rows) > 20:
        raise ValueError("Request budget exceeded")
    opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    results = []
    for row in rows:
        results.append(review(row, opener, max_bytes=max_bytes))
        time.sleep(1)
    return {"publication_allowed": False, "records": results}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large-document-review", action="store_true", help="Allow up to 64 MiB per official candidate document")
    args = parser.parse_args()
    print(json.dumps(run(max_bytes=64 * 1024 * 1024 if args.large_document_review else MAX_BYTES), indent=2))
