"""Review-only Aberdeen meeting archive extraction; never publishes records."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from datetime import datetime
import re

BASE = "https://www.townofaberdeen.net"
class Archive(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = None
        self.link = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tr":
            self.row = {"text": [], "links": []}
        elif tag == "a" and self.row is not None:
            self.link = [a.get("href", ""), [a.get("title", ""), a.get("aria-label", "")]]
        elif tag == "img" and self.link is not None:
            self.link[1].append(a.get("alt", ""))
    def handle_data(self, data):
        if self.row is not None:
            self.row["text"].append(data)
        if self.link is not None:
            self.link[1].append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self.link is not None:
            if self.row is not None:
                self.row["links"].append(self.link)
            self.link = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
            self.link = None

def extract(page, board):
    parser = Archive()
    parser.feed(page)
    records = {}
    for row in parser.rows:
        text = " ".join(" ".join(row["text"]).split())
        matches = re.findall(r"\b(?:\d{1,2}/\d{1,2}/20\d{2}|[A-Za-z]+ \d{1,2}, 20\d{2})\b", text)
        dates = set()
        for value in matches:
            for fmt in ("%m/%d/%Y", "%B %d, %Y", "%b %d, %Y"):
                try:
                    dates.add(datetime.strptime(value, fmt).date().isoformat())
                    break
                except ValueError:
                    pass
        if len(dates) != 1 or re.search(r"\bcancell?ed\b", text, re.I):
            continue
        day = dates.pop()
        for href, labels in row["links"]:
            url = urljoin(BASE + "/", href)
            parts = urlsplit(url)
            if parts.scheme != "https" or parts.netloc != urlsplit(BASE).netloc or parts.path.lower() != "/docview.aspx" or not parts.query:
                continue
            label = " ".join(labels).lower()
            kinds = [k for k in ("agenda", "minutes", "packet") if re.search(r"\b"+k+r"\b", label)]
            if len(kinds) != 1:
                continue
            key = (board, day, kinds[0], url)
            records[key] = dict(board=board, meeting_date=day, kind=kinds[0], url=url, manual_review=True, claim_verified=False)
    return {"publication_allowed": False, "records": sorted(records.values(), key=lambda r:(r["meeting_date"],r["kind"],r["url"]), reverse=True)}
