"""Extract bounded PDF evidence for manual Wayne County review only."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urldefrag, urlsplit
from urllib.request import Request, build_opener
from wayne_source_health import safe, SafeRedirect

MAX_BYTES = 8 * 1024 * 1024
MAX_DOCS = 12
MAX_PAGES = 20
MAX_HTML = 1024 * 1024
MAX_CHILDREN = 20
MAX_FETCHES = 24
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

class ChildLinks(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.links = {}
        self.href = None
        self.label = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.label = []

    def handle_data(self, data):
        if self.href:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag != "a" or not self.href:
            return
        url = urldefrag(urljoin(self.base, self.href))[0]
        label = " ".join(" ".join(self.label).split())
        try:
            path = urlsplit(url).path.lower()
            direct = path.endswith(".pdf") or "/documentcenter/view/" in path or "/agendacenter/viewfile/" in path
            relevant = re.search(r"\b(agenda|minutes|meeting packet|public hearing)\b", label, re.I)
            if safe(url) and url != self.base and (direct or relevant) and len(self.links) < MAX_CHILDREN:
                self.links[url] = direct
        except ValueError:
            pass
        self.href = None
        self.label = []

def discover_children(data, base):
    parser = ChildLinks(base)
    parser.feed(data.decode("utf-8", errors="replace"))
    return sorted(parser.links, key=lambda url: (not parser.links[url], url))

def review(row, opener=None):
    result = dict(row, claim_verified=False, manual_review=True, status="unavailable")
    try:
        if not safe(row["url"]):
            return dict(result, status="rejected")
        req = Request(row["url"], headers={"User-Agent": "NextNearby document review/1.0", "Accept": "application/pdf,text/html"})
        with (opener or build_opener(SafeRedirect())).open(req, timeout=10) as response:
            if not safe(response.geturl()):
                return dict(result, status="rejected")
            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" in content_type:
                raw = response.read(MAX_HTML + 1)
                if len(raw) > MAX_HTML:
                    return dict(result, status="html_too_large")
                return dict(result, status="html_discovered",
                            child_links=discover_children(raw, response.geturl()))
            if "application/pdf" not in content_type:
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

def reconcile(documents):
    """Group identical document bytes; retain every source URL for review."""
    groups = {}
    for row in documents:
        digest = row.get("sha256")
        if row.get("status") != "extracted" or not digest:
            continue
        group = groups.setdefault(digest, {"sha256": digest, "urls": set(),
            "source_ids": set(), "evidence": {}, "claim_verified": False})
        group["urls"].add(row["url"])
        group["source_ids"].update(row.get("source_ids", []))
        for hit in row.get("evidence", []):
            key = (hit["page"], " ".join(hit["excerpt"].casefold().split()), tuple(sorted(hit["categories"])))
            group["evidence"].setdefault(key, dict(hit, claim_verified=False))
    return [dict(g, urls=sorted(g["urls"]), source_ids=sorted(g["source_ids"]),
                 evidence=list(g["evidence"].values())) for g in groups.values()]

def build(snapshot, fetch=review, previous=None):
    rows = candidates(snapshot)
    queue = [(row, 0) for row in rows]
    seen = {row["url"] for row in rows}
    documents = []
    pdf_attempts = 0
    while queue and len(documents) < MAX_FETCHES and pdf_attempts < MAX_DOCS:
        row, depth = queue.pop(0)
        result = fetch(row)
        documents.append(result)
        if result.get("status") != "html_discovered":
            pdf_attempts += 1
        if depth < 2:
            for url in result.get("child_links", [])[:MAX_CHILDREN]:
                if url not in seen and safe(url):
                    seen.add(url)
                    queue.append(({"url": url, "source_ids": row["source_ids"],
                                   "discovered_from": row["url"]}, depth + 1))
    unique = reconcile(documents)
    previous = previous or {}
    if previous and previous.get("publication_allowed") is not False:
        raise ValueError("Invalid previous review")
    prior_rows = previous.get("review_groups")
    if prior_rows is None:
        prior_rows = reconcile(previous.get("documents", []))
    failed = {s["id"] for s in snapshot["sources"] if s.get("status") not in ("scanned", "excluded")}
    incomplete = bool(failed or queue or any(r.get("status") not in ("extracted", "html_discovered") for r in documents))
    current_hashes = {g["sha256"] for g in unique}
    retained = {}
    if incomplete or not unique:
        for g in prior_rows + previous.get("retained_review_groups", []):
            if g["sha256"] not in current_hashes:
                retained[g["sha256"]] = dict(g, evidence_freshness="stale", claim_verified=False,
                    evidence=[dict(h, claim_verified=False) for h in g["evidence"]])
    return {"publication_allowed": False, "candidate_count": len(rows),
            "deferred_count": len(queue), "documents": documents,
            "unique_pdf_count": len(unique),
            "unique_evidence_count": sum(len(g["evidence"]) for g in unique),
            "review_groups": unique,
            "collection_status": "partial" if incomplete else ("empty" if not unique else "current"),
            "failed_source_ids": sorted(failed),
            "retained_review_groups": list(retained.values()),
            "retained_pdf_count": len(retained)}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.output.resolve() == root or root in args.output.resolve().parents:
        raise SystemExit("Output must be outside repository")
    report = build(json.loads(args.snapshot.read_text()), previous=json.loads(args.previous.read_text()) if args.previous else None)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Collection status:", report["collection_status"])
    print("Retained stale PDFs:", report["retained_pdf_count"])
    print("Failed sources:", len(report["failed_source_ids"]))
    print("Unique PDF documents:", report["unique_pdf_count"])
    print("Unique evidence matches:", report["unique_evidence_count"])
    for row in report["documents"]:
        print(row["status"], len(row.get("evidence", [])))
