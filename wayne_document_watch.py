"""Discover public meeting-document links and fingerprint source content, without publication."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urldefrag
from urllib.request import Request, build_opener
from urllib.error import URLError
from wayne_source_health import safe, SafeRedirect

LIMIT = 1024 * 1024
MEETING = re.compile(r"\b(agenda[s]?|minutes|meeting packet[s]?|public hearing[s]?)\b", re.I)

class DocumentLinks(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.href = None
        self.label = []
        self.links = {}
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
        label = " ".join(" ".join(self.label).split())[:240]
        url = urldefrag(urljoin(self.base, self.href))[0]
        try:
            allowed = safe(url)
        except ValueError:
            allowed = False
        if allowed and MEETING.search(label + " " + url.replace("-", " ").replace("_", " ")):
            if len(self.links) < 200:
                self.links[url] = {"url": url, "label": label, "manual_review": True}
        self.href = None
        self.label = []

def extract(html, base):
    parser = DocumentLinks(base)
    parser.feed(html)
    links = [parser.links[url] for url in sorted(parser.links)]
    fingerprint = hashlib.sha256(json.dumps(links, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return links, fingerprint

def scan(source, opener=None):
    row = {"id": source["id"], "url": source["url"], "claim_verified": False, "status": "unavailable"}
    if not safe(source["url"]) or source.get("purpose") == "boundary_reference":
        return dict(row, status="excluded")
    try:
        request = Request(source["url"], headers={"User-Agent": "NextNearby source review/1.0", "Accept": "text/html"})
        with (opener or build_opener(SafeRedirect())).open(request, timeout=12) as response:
            if not safe(response.geturl()) or "text/html" not in response.headers.get("Content-Type", "").lower():
                return dict(row, status="unexpected_response")
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                return dict(row, status="response_too_large")
            links, fingerprint = extract(raw.decode("utf-8", errors="replace"), response.geturl())
            return dict(row, status="scanned", links=links, link_fingerprint=fingerprint,
                        content_fingerprint=hashlib.sha256(raw).hexdigest())
    except (URLError, OSError, ValueError):
        return row

def compare(current, previous):
    old = {r["id"]:r for r in previous.get("sources", []) if r.get("status") == "scanned"}
    for row in current["sources"]:
        prior = old.get(row["id"])
        if row["status"] != "scanned":
            row["change"] = "unknown"
            continue
        row["change"] = "baseline" if not prior else ("changed" if row["link_fingerprint"] != prior["link_fingerprint"] else "unchanged")
        row["page_bytes_changed"] = None if not prior else row["content_fingerprint"] != prior["content_fingerprint"]
        known = {link["url"] for link in prior.get("links", [])} if prior else set()
        row["new_links"] = [link for link in row["links"] if link["url"] not in known] if prior else []
    return current

def build(inventory, previous=None, fetch=scan):
    if inventory.get("publication_allowed") is not False or len(inventory["sources"]) > 30:
        raise ValueError("Invalid research inventory")
    return compare({"checked_at":datetime.now(timezone.utc).isoformat(), "publication_allowed":False,
                    "sources":[fetch(s) for s in inventory["sources"]]}, previous or {})

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--previous", type=Path)
    a = p.parse_args()
    root = Path(__file__).resolve().parent
    if a.output.resolve() == root or root in a.output.resolve().parents:
        raise SystemExit("Output must be outside repository")
    inventory = json.loads((root / "research/wayne-source-inventory.json").read_text())
    previous = json.loads(a.previous.read_text()) if a.previous else {}
    result = build(inventory, previous)
    a.output.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    for row in result["sources"]:
        print(row["id"], row["status"], row["change"], len(row.get("links", [])))
