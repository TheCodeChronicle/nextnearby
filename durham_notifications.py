"""Offline Durham CivicSend notice extraction. Evidence only; never publish decisions."""
import argparse
import json
import re
from datetime import datetime, date
from pathlib import Path
from urllib.parse import urlsplit
from html.parser import HTMLParser

CASE = re.compile(r"\b(?:BDG|COA|TC|Z|D|M|B)\d{7}[A-Z]?\b")
HEARING = re.compile(r"(?P<board>Durham (?:City Council|Planning Commission))\s+will hold\b.*?public hearings?\s+on\s+(?P<day>[A-Za-z]+ \d{1,2},\s*\d{4})", re.I)
BLOCKS = {"p", "li", "h1", "h2", "h3", "h4", "div", "br", "tr"}

class NoticeText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.skip += 1
        elif tag in BLOCKS:
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCKS:
            self.parts.append("\n")
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

def parse_notice(html, source, issued):
    url = urlsplit(source)
    if (url.scheme != "https" or url.netloc != "www.durhamnc.gov"
            or not re.fullmatch(r"/CivicSend/ViewMessage/message/\d+", url.path)
            or url.query or url.fragment):
        raise ValueError("Expected official Durham CivicSend message URL")
    issued = date.fromisoformat(issued)
    parser = NoticeText()
    parser.feed(html)
    text = "".join(parser.parts)
    rows, warnings = [], []
    seen = set()
    board = day = None
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if not line:
            continue
        if re.match(r"^(Contact Information|Notice under|Find More Information)", line, re.I):
            board = day = None
        match = HEARING.search(line)
        if match:
            board = match["board"]
            try:
                day = datetime.strptime(match["day"], "%B %d, %Y").date()
            except ValueError:
                day = None
            if day is None or not 0 <= (day-issued).days <= 120:
                warnings.append("Hearing date outside expected notice window: "+match["day"])
                day = None
            continue
        if not board or not day:
            continue
        item = re.match(r"^\s*([^()]{1,160})\(([^()]{1,100})\)", line)
        if not item:
            continue
        for case in CASE.findall(item[2]):
            key = (case, board, day)
            if key in seen:
                continue
            seen.add(key)
            rows.append({"case_number":case,"name":item[1].strip(),
                         "jurisdiction":"Durham","hearing_date":day.isoformat(),
                         "notice_date":issued.isoformat(),"board":board,
                         "source_url":source,"status":"scheduled_hearing_only",
                         "publish":False})
    return {"publication_allowed":False,"records":rows,"warnings":warnings}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("html", type=Path)
    p.add_argument("--source", required=True)
    p.add_argument("--issued", required=True)
    args = p.parse_args()
    print(json.dumps(parse_notice(args.html.read_text(encoding="utf-8"), args.source, args.issued), indent=2))

if __name__ == "__main__":
    main()
