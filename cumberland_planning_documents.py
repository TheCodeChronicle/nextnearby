"""Discover official Cumberland planning PDFs for human review, not publication."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
import re

HOST = "www.cumberlandcountync.gov"
PREFIX = "/docs/default-source/planning-documents/"
CASE = re.compile(r"\bZON[- ](\d{2})[- ](\d{4})\b", re.I)

def discover(page, base):
    origin = urlsplit(base)
    if origin.scheme != "https" or origin.netloc != HOST:
        raise ValueError("Expected official Cumberland source")
    found = {}
    class Links(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.href = None
            self.parts = []
        def handle_starttag(self, tag, attrs):
            if tag == "a":
                self.href = dict(attrs).get("href")
                self.parts = []
        def handle_data(self, data):
            if self.href:
                self.parts.append(data)
        def handle_endtag(self, tag):
            if tag != "a" or not self.href:
                return
            raw, self.href = self.href, None
            label = " ".join(" ".join(self.parts).split())
            try:
                u = urlsplit(urljoin(base, raw))
            except ValueError:
                return
            path = unquote(u.path)
            if (u.scheme != "https" or u.netloc != HOST or not path.startswith(PREFIX)
                    or not path.lower().endswith(".pdf") or ".." in path.split("/")):
                return
            refs = sorted({"ZON-" + a + "-" + b for a,b in CASE.findall(label + " " + path)})
            if not refs and not re.search(r"agenda|minutes|notice|hearing", label + " " + path, re.I):
                return
            url = u._replace(fragment="").geturl()
            item = found.setdefault(url, {"url": url, "label": label, "case_ids": [],
                                           "status": "document_candidate", "review_required": True})
            item["case_ids"] = sorted(set(item["case_ids"]) | set(refs))
    Links().feed(page)
    return [found[k] for k in sorted(found)]

NOTICE_PATH = "/departments/planning-group/planning-and-inspections/public-notices"

def discover_inline(page, base):
    """Identify explicit zoning case references in visible HTML notice headings.
    Do not infer jurisdiction, decision or project status from a heading.
    """
    u = urlsplit(base)
    if u.scheme != "https" or u.netloc != HOST or u.path.rstrip("/") != NOTICE_PATH:
        return []
    found = {}
    class Headings(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.tag = None
            self.parts = []
        def handle_starttag(self, tag, attrs):
            if self.tag is None and tag in ("h2", "h3", "h4", "h5", "h6", "button"):
                self.tag, self.parts = tag, []
        def handle_data(self, data):
            if self.tag:
                self.parts.append(data)
        def handle_endtag(self, tag):
            if tag != self.tag:
                return
            label = " ".join(" ".join(self.parts).split())
            self.tag = None
            if not re.search(r"rezoning|zoning|hearing", label, re.I):
                return
            for a, b in CASE.findall(label):
                key = "ZON-" + a + "-" + b
                found.setdefault(key, {"url": base, "label": label[:240], "case_ids": [key],
                    "candidate_key": "inline:" + key, "status": "inline_notice_candidate",
                    "review_required": True})
    Headings().feed(page)
    return [found[k] for k in sorted(found)]

