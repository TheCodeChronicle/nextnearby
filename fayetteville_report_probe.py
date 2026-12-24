"""Discover Fayetteville official building report links; preview headers only.
No publication or permit interpretation until the live schema is validated.
"""
import argparse
import csv
import io
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from datetime import datetime, timezone

ARCHIVE = "https://www.fayettevillenc.gov/City-Departments/Development-Services/Permitting-Inspections"
HOST = "www.fayettevillenc.gov"
MAX_BYTES = 2_000_000

def approved(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.hostname == HOST and not p.username and not p.password and p.port in (None, 443)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch(url):
    if not approved(url):
        raise ValueError("Unapproved source URL")
    with build_opener(NoRedirect()).open(Request(url, headers={"User-Agent":"NextNearby public report reader/1.0"}), timeout=20) as r:
        raw = r.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Report exceeds size limit")
        return raw

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()
    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs).get("href") or ""
        url = urljoin(ARCHIVE, href)
        if approved(url) and re.search(r"/(?:weekly|monthly)-building-(?:permit-)?report-.*\.csv$", urlsplit(url).path, re.I):
            self.urls.add(url)

def discover(markup):
    parser = Links()
    parser.feed(markup)
    return sorted(parser.urls)

def inspect(raw):
    text = raw.decode("utf-8-sig")
    if text.lstrip().startswith("<"):
        raise ValueError("HTML returned instead of CSV")
    rows = list(csv.reader(io.StringIO(text), strict=True))
    if not rows or not rows[0] or len(rows[0]) < 2:
        raise ValueError("Missing usable CSV header")
    return {"headers": rows[0], "data_rows": sum(bool(any(c.strip() for c in row)) for row in rows[1:]),
            "inconsistent_width_rows": sum(len(row) != len(rows[0]) for row in rows[1:] if any(c.strip() for c in row))}

def select_reports(urls, today=None):
    """Choose the newest dated report of each frequency, never a future report."""
    today = today or datetime.now(timezone.utc).date()
    choices = {}
    months = {name.lower(): i for i, name in enumerate(
        ("January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"), 1)}
    for url in urls:
        if not approved(url):
            continue
        name = urlsplit(url).path.rsplit("/", 1)[-1].lower()
        weekly = re.fullmatch(r"weekly-building-(?:permit-)?report-(\d{1,2}-\d{1,2}-\d{4})-thru-(\d{1,2}-\d{1,2}-\d{4})\.csv", name)
        monthly = re.fullmatch(r"monthly-building-(?:permit-)?report-([a-z]+)-(\d{4})\.csv", name)
        try:
            if weekly:
                first, last = (datetime.strptime(v, "%m-%d-%Y").date() for v in weekly.groups())
                if first > last or (last-first).days > 7:
                    continue
                kind, stamp = "weekly", last
            elif monthly and monthly[1] in months:
                kind = "monthly"
                stamp = datetime(int(monthly[2]), months[monthly[1]], 1).date()
            else:
                continue
        except ValueError:
            continue
        if stamp <= today and (kind not in choices or (stamp, url) > choices[kind]):
            choices[kind] = (stamp, url)
    return [choices[kind][1] for kind in ("weekly", "monthly") if kind in choices]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if output == root or root in output.parents:
        raise SystemExit("Output must be outside repository")
    result = {"checked_at":datetime.now(timezone.utc).isoformat(), "publication_allowed":False,
              "source":ARCHIVE, "reports":[], "samples":[], "errors":[]}
    try:
        result["reports"] = discover(fetch(ARCHIVE).decode("utf-8-sig"))
        if not result["reports"]:
            result["errors"].append("No report links detected")
    except (OSError, ValueError) as exc:
        result["errors"].append(str(exc))
    selected = select_reports(result["reports"])
    if len(selected) != 2:
        result["errors"].append("Current weekly and monthly report links not both identified")
    for url in selected:
        try:
            summary = inspect(fetch(url))
            if summary["data_rows"] == 0 or summary["inconsistent_width_rows"]:
                raise ValueError("Empty or inconsistent CSV report")
            result["samples"].append({"url":url, **summary})
        except (OSError, ValueError, csv.Error) as exc:
            result["samples"].append({"url":url,"error":str(exc)})
    output.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print("Discovered reports:",len(result["reports"]))
    print("Sample schemas retrieved:",sum("headers" in s for s in result["samples"]))
    for error in result["errors"]:
        print("Archive diagnostic:", error)
    for sample in result["samples"]:
        print("Sample diagnostic:", json.dumps(sample, ensure_ascii=True))
    print("No permit rows published.")
    if result["errors"] or any("error" in s for s in result["samples"]):
        raise SystemExit("Source inspection incomplete; review artifact")

if __name__ == "__main__":
    main()
