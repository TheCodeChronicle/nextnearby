"""Read-only discovery of official Sanford/Lee/Broadway monthly permit reports."""
import calendar
from datetime import date
from html.parser import HTMLParser
import json
import re
from urllib.parse import urljoin, urlsplit, parse_qs
from urllib.request import Request, urlopen

ARCHIVE = "https://www.sanfordnc.net/Archive.aspx?AMID=40"
HOSTS = {"sanfordnc.net", "www.sanfordnc.net"}
MONTHS = {name.lower(): n for n, name in enumerate(calendar.month_name) if n}
LABEL = re.compile(r"^(20\d{2})\s+([A-Za-z]+)(?:\s+Permits)?(?:\s*-\s*REVISED)?\s*\(PDF\)$", re.I)


def report_id(href):
    try:
        p = urlsplit(urljoin(ARCHIVE, href))
        if p.scheme != "https" or p.netloc.lower() not in HOSTS or p.fragment:
            return None
        if p.path.lower() == "/archive.aspx":
            params = parse_qs(p.query, keep_blank_values=True)
            if set(params) == {"ADID"} and len(params["ADID"]) == 1:
                value = params["ADID"][0]
                return int(value) if re.fullmatch(r"[1-9]\d{0,8}", value) else None
        match = re.fullmatch(r"/ArchiveCenter/ViewFile/Item/([1-9]\d{0,8})", p.path, re.I)
        if match and not p.query:
            return int(match[1])
    except ValueError:
        return None
    return None


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.href = None
        self.label = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.label = []

    def handle_data(self, data):
        if self.href is not None:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            if self.href is not None:
                self.rows.append((self.href, " ".join("".join(self.label).split())))
            self.href = None
            self.label = []


def discover(markup, today=None, years=2):
    today = today or date.today()
    parser = Links()
    parser.feed(markup)
    reports = {}
    for href, label in parser.rows:
        match = LABEL.fullmatch(label)
        item = report_id(href)
        if not match or item is None:
            continue
        year, month = int(match[1]), MONTHS.get(match[2].lower())
        if not month or not today.year-years+1 <= year <= today.year:
            continue
        period = date(year, month, 1)
        if period > today.replace(day=1):
            continue
        key = (year, month)
        if key in reports and reports[key]["item"] != item:
            raise ValueError("Conflicting archive links for " + period.isoformat())
        reports[key] = {"month":period.strftime("%Y-%m"), "item":item,
                        "url":f"https://www.sanfordnc.net/ArchiveCenter/ViewFile/Item/{item}"}
    if not reports:
        raise ValueError("No recognized monthly permit reports")
    return [reports[k] for k in sorted(reports, reverse=True)]


def fetch_index():
    request = Request(ARCHIVE, headers={"User-Agent":"NextNearbyPublicRecords/1.0"})
    with urlopen(request, timeout=25) as response:
        final = urlsplit(response.geturl())
        if final.scheme != "https" or final.netloc.lower() not in HOSTS:
            raise ValueError("Unexpected archive redirect")
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("Archive exceeds size limit")
    return data.decode("utf-8", "replace")


if __name__ == "__main__":
    rows = discover(fetch_index())
    print(json.dumps({"report_count":len(rows), "reports":rows,
                      "publication_allowed":False}, indent=2))
