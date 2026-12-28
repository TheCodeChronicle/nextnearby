"""Hearing dates from the City of Raleigh "Rezoning Cases" page (standard library only)."""
import re
import urllib.request
from datetime import datetime
from html.parser import HTMLParser

URL = "https://raleighnc.gov/planning/services/rezoning-process/rezoning-cases"
EVENT = re.compile(r"(Council Public Hearing|Planning Commission)\s+(\d{2}/\d{2}/\d{2})(?!\d)", re.I)
CASE = re.compile(r"^\s*(TCZ|Z)-(\d{1,3})-(\d{2})(?!\d)")
MAX_BYTES = 3_000_000


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.cell = [], None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag == "td" and self.rows:
            self.cell = []
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.rows[-1].append(" ".join("".join(self.cell).split()))
            self.cell = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def parse(html):
    """{"Z-25-2026": "2027-01-05"}. Raises if the case table is missing, so a redesign is not read as 'no hearings'."""
    p = _Rows()
    p.feed(html)
    out, cases = {}, 0
    for row in p.rows:
        case = CASE.match(row[0]) if row else None
        if not case:
            continue
        cases += 1
        event = EVENT.search(row[0])
        if event:
            try:
                when = datetime.strptime(event.group(2), "%m/%d/%y").date().isoformat()
            except ValueError:
                continue
            out[f"{case[1]}-{int(case[2])}-20{case[3]}"] = when
    if not cases:
        raise RuntimeError("Raleigh rezoning table not found")
    return out


def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": "NextNearby (https://nextnearby.onrender.com)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        if r.geturl().split("/")[2] not in ("raleighnc.gov", "www.raleighnc.gov"):
            raise RuntimeError("Unexpected redirect")
        return parse(r.read(MAX_BYTES).decode("utf-8", "replace"))
