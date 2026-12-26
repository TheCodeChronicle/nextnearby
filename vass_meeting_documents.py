"""Vass meeting index: discover document metadata, never infer project approval."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, parse_qs
from datetime import datetime
import re

BASE = "https://www.townofvassnc.gov/apps/boards/meetings/all.aspx"
HOST = "www.townofvassnc.gov"
PREFIX = "/apps/boards/meetings/viewdoc/"

def discover(page):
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
                u = urlsplit(urljoin(BASE, raw))
                query = parse_qs(u.query)
            except ValueError:
                return
            if u.scheme != "https" or u.netloc != HOST or not u.path.startswith(PREFIX):
                return
            match = re.fullmatch(r"(agenda|packet|minutes)\.ashx", u.path[len(PREFIX):], re.I)
            ids = query.get("meetingid", [])
            if not match or set(query) != {"meetingid"} or len(ids) != 1 or not re.fullmatch(r"[0-9]{1,12}", ids[0]):
                return
            stamp = re.search(r"\b([A-Za-z]+ \d{1,2}, \d{4})\b", label)
            if not stamp:
                return
            try:
                day = datetime.strptime(stamp[1], "%B %d, %Y").date().isoformat()
            except ValueError:
                return
            kind = match[1].lower()
            key = "vass-" + ids[0] + "-" + kind
            found[key] = {"id": key, "meeting_id": ids[0], "meeting_date": day,
                          "document_type": kind, "label": label[:300],
                          "url": "https://" + HOST + PREFIX + kind + ".ashx?meetingid=" + ids[0],
                          "review_required": True, "jurisdiction": "Vass"}
    Links().feed(page)
    return sorted(found.values(), key=lambda r: (r["meeting_date"], r["id"]), reverse=True)
