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
from urllib.error import URLError, HTTPError
from time import sleep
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
    except HTTPError as exc:
        return dict(row, http_status=exc.code, failure_kind="http_error")
    except (URLError, OSError, ValueError) as exc:
        return dict(row, failure_kind=type(exc).__name__)

def retry_scan(source, fetch=scan, pause=sleep):
    result = fetch(source)
    if result["status"] == "unavailable" and result.get("http_status") in (None, 408, 429, 500, 502, 503, 504):
        pause(2)
        result = fetch(source)
        return dict(result, attempts=2)
    return dict(result, attempts=1)

def compare(current, previous):
    if previous and previous.get("publication_allowed") is not False:
        # Older test fixtures may lack the flag; reject explicitly enabled publication.
        if previous.get("publication_allowed") is True:
            raise ValueError("Invalid previous snapshot")
    old = {r["id"]:r for r in previous.get("sources", []) if r.get("status") == "scanned" or r.get("last_success")}
    for row in current["sources"]:
        prior = old.get(row["id"])
        if prior and prior.get("url") != row.get("url"):
            prior = None
        if prior and prior.get("status") != "scanned":
            prior = prior.get("last_success")
        if row["status"] != "scanned":
            row["change"] = "unknown"
            if prior and row["status"] != "excluded":
                row["last_success"] = {k: prior[k] for k in ("links", "link_fingerprint", "content_fingerprint") if k in prior}
                row["last_success"]["checked_at"] = prior.get("checked_at") or previous.get("checked_at")
                row["evidence_freshness"] = "stale"
            continue
        row["checked_at"] = current.get("checked_at")
        row["evidence_freshness"] = "current"
        row["change"] = "baseline" if not prior else ("changed" if row["link_fingerprint"] != prior["link_fingerprint"] else "unchanged")
        row["page_bytes_changed"] = None if not prior else row["content_fingerprint"] != prior["content_fingerprint"]
        known = {link["url"] for link in prior.get("links", [])} if prior else set()
        row["new_links"] = [link for link in row["links"] if link["url"] not in known] if prior else []
    return current

def build(inventory, previous=None, fetch=retry_scan):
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
