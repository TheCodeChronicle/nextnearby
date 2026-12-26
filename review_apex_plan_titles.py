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

def alternate_evidence(key, text):
    """Conservative evidence groups for unresolved plans; not proof of identity."""
    groups = {
        "fid:724": [
            ("brand", ("sheetz",)),
            ("location", ("old us 1", "old us highway 1", "humie olive")),
            ("building_area", ("6139", "6 139")),
        ],
        "fid:725": [
            ("location", ("camp branch lane", "camp branch ln")),
            ("unit_count", ("50 lots", "50 residential lots", "50 dwelling units")),
            ("site_area", ("20 72 acres", "20 72 ac")),
        ],
    }
    return [label for label, alternatives in groups.get(key, [])
            if any(match_title(text, [phrase]) for phrase in alternatives)]

def extract_text(pdf, output, pages):
    subprocess.run(["pdftotext", "-f", "1", "-l", str(pages), "-layout", str(pdf), str(output)],
                   check=True, timeout=20, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with output.open("r", encoding="utf-8", errors="replace") as stream:
        return stream.read(200000)

def second_pass(pdf, output, text, phrases):
    methods = ["extended_text"]
    try:
        text = extract_text(pdf, output, 5)
    except (OSError, subprocess.SubprocessError):
        methods.append("extended_text_failed")
    if len(match_title(text, phrases)) < len(phrases):
        methods.append("ocr")
        for page in (1, 2):
            image = pdf.parent / "scan"
            try:
                subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-scale-to", "2400",
                                "-singlefile", "-png", str(pdf), str(image)], check=True, timeout=15,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                result = subprocess.run(["tesseract", str(image)+".png", "stdout", "--psm", "11"],
                                        check=True, timeout=20, capture_output=True, text=True)
                text += "\n" + result.stdout[:40000]
            except (OSError, subprocess.SubprocessError):
                methods.append("ocr_page_failed")
            finally:
                image.with_suffix(".png").unlink(missing_ok=True)
            if len(match_title(text, phrases)) == len(phrases):
                break
    return text, methods

def review(row, opener, max_bytes=MAX_BYTES, extended=False):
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
            text = extract_text(pdf, output, 2)
            methods = ["initial_text"]
            if extended and len(match_title(text, phrases)) < len(phrases):
                text, extra = second_pass(pdf, output, text, phrases)
                methods.extend(extra)
        matched = match_title(text, phrases)
        alternate = alternate_evidence(key, text)
        return {**result, "status": "title_match_candidate" if len(matched) == len(phrases) else "manual_title_review",
                "sha256": hashlib.sha256(data).hexdigest(), "matched_phrases": matched,
                "expected_phrases": phrases, "alternate_evidence_groups": alternate, "pages_checked": "1-5 attempted" if "extended_text" in methods else "1-2", "methods": methods, "text_present": bool(text.strip())}
    except HTTPError as exc:
        code = exc.code
        exc.close()
        return {**result, "status": "http_review", "http_status": code}
    except (URLError, OSError, ValueError, subprocess.SubprocessError):
        return {**result, "status": "manual_review"}

def run(max_bytes=MAX_BYTES, extended=False):
    inventory = json.loads(INVENTORY.read_text())
    if inventory.get("publication_allowed") is not False:
        raise ValueError("Missing review hold")
    rows = [r for r in inventory["records"] if r.get("document_availability_evidence", {}).get("candidate_url")]
    if len(rows) > 20:
        raise ValueError("Request budget exceeded")
    opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    results = []
    for row in rows:
        results.append(review(row, opener, max_bytes=max_bytes, extended=extended))
        time.sleep(1)
    return {"publication_allowed": False, "records": results}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large-document-review", action="store_true", help="Allow up to 64 MiB per official candidate document")
    parser.add_argument("--extended-review", action="store_true", help="Try five pages and bounded OCR only for unmatched titles")
    args = parser.parse_args()
    print(json.dumps(run(max_bytes=64 * 1024 * 1024 if args.large_document_review else MAX_BYTES, extended=args.extended_review), indent=2))
