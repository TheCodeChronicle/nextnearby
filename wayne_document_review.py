"""Extract bounded PDF evidence for manual Wayne County review only."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, build_opener
from wayne_source_health import safe, SafeRedirect

MAX_BYTES = 8 * 1024 * 1024
MAX_DOCS = 12
MAX_PAGES = 20
RULES = {
    "rezoning": r"\brezon(?:e|ing|ed)\b",
    "residential": r"\b(subdivision|apartments?|townhomes?)\b",
    "commercial": r"\b(commercial|retail|restaurant|shopping center)\b",
    "industrial": r"\b(industrial|manufacturing|warehouse)\b",
    "infrastructure": r"\b(road widening|water main|sewer extension)\b",
    "land_use": r"\b(special use permit|annexation|site plan)\b",
}

def candidates(snapshot):
    if snapshot.get("publication_allowed") is not False:
        raise ValueError("Publication boundary violated")
    found = {}
    for source in snapshot["sources"]:
        if source.get("status") != "scanned":
            continue
        for link in source.get("links", []):
            url = link["url"]
            if safe(url):
                found.setdefault(url, set()).add(source["id"])
    return [{"url": url, "source_ids": sorted(ids)} for url, ids in sorted(found.items())]

def classify(pages):
    matches = []
    for number, page in enumerate(pages[:MAX_PAGES], 1):
        for line in page.splitlines():
            line = " ".join(line.split())
            tags = [tag for tag, pattern in RULES.items() if re.search(pattern, line, re.I)]
            if tags:
                matches.append({"page": number, "excerpt": line[:300], "categories": tags,
                                "claim_verified": False})
                if len(matches) >= 40:
                    return matches
    return matches

def review(row, opener=None):
    result = dict(row, claim_verified=False, manual_review=True, status="unavailable")
    try:
        if not safe(row["url"]):
            return dict(result, status="rejected")
        req = Request(row["url"], headers={"User-Agent": "NextNearby document review/1.0", "Accept": "application/pdf,text/html"})
        with (opener or build_opener(SafeRedirect())).open(req, timeout=10) as response:
            if not safe(response.geturl()):
                return dict(result, status="rejected")
            if "application/pdf" not in response.headers.get("Content-Type", "").lower():
                return dict(result, status="not_pdf")
            data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            return dict(result, status="too_large")
        if not data.startswith(b"%PDF-"):
            return dict(result, status="invalid_pdf")
        result["sha256"] = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "document.pdf"
            path.write_bytes(data)
            output = subprocess.run(["pdftotext", "-f", "1", "-l", str(MAX_PAGES), "-layout", str(path), "-"],
                                    capture_output=True, timeout=20, check=True)
        pages = output.stdout.decode("utf-8", errors="replace").split("\f")
        if not any(page.strip() for page in pages):
            return dict(result, status="no_text_manual_review")
        return dict(result, status="extracted", pages_limit=MAX_PAGES, evidence=classify(pages))
    except (OSError, ValueError, subprocess.SubprocessError):
        return result

def build(snapshot, fetch=review):
    rows = candidates(snapshot)
    return {"publication_allowed": False, "candidate_count": len(rows),
            "deferred_count": max(0, len(rows)-MAX_DOCS),
            "documents": [fetch(row) for row in rows[:MAX_DOCS]]}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.output.resolve() == root or root in args.output.resolve().parents:
        raise SystemExit("Output must be outside repository")
    report = build(json.loads(args.snapshot.read_text()))
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for row in report["documents"]:
        print(row["status"], len(row.get("evidence", [])))
