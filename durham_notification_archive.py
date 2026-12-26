"""Bounded, review-only retrieval of official Durham notification archive."""
import argparse
import json
import re
import time
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from durham_notifications import parse_notice, reconcile

ARCHIVE = "https://www.durhamnc.gov/list.aspx?PRVMSG=340"
MAX_BYTES = 2 * 1024 * 1024

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def message_url(value):
    p = urlsplit(urljoin(ARCHIVE, value))
    if p.scheme == "https" and p.netloc == "www.durhamnc.gov" and not p.query and not p.fragment and re.fullmatch(r"/CivicSend/ViewMessage/message/\d+", p.path, re.I):
        return "https://www.durhamnc.gov"+p.path
    return None

class ArchiveLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.href = None
        self.text = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = message_url(dict(attrs).get("href") or "")
            self.text = []
    def handle_data(self, data):
        if self.href:
            self.text.append(data)
    def handle_endtag(self, tag):
        if tag != "a" or not self.href:
            return
        text = " ".join("".join(self.text).split())
        for pattern, fmt in [(r"\b[A-Za-z]+ \d{1,2}, \d{4}\b", "%B %d, %Y"), (r"\b\d{1,2}/\d{1,2}/\d{4}\b", "%m/%d/%Y"), (r"\b\d{4}-\d{2}-\d{2}\b", "%Y-%m-%d")]:
            m = re.search(pattern, text)
            if m:
                try:
                    issued = datetime.strptime(m.group(), fmt).date()
                except ValueError:
                    continue
                self.links.append((self.href, issued.isoformat()))
                break
        self.href = None

def discover(html):
    parser = ArchiveLinks()
    parser.feed(html)
    return sorted(set(parser.links), key=lambda x:(x[1], x[0]), reverse=True)

def fetch(url, opener):
    if url != ARCHIVE and message_url(url) != url:
        raise ValueError("Unexpected source URL")
    with opener.open(Request(url, headers={"User-Agent":"NextNearby public planning notice review"}), timeout=12) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Expected HTML")
        body = response.read(MAX_BYTES+1)
        if len(body) > MAX_BYTES:
            raise ValueError("HTML size limit exceeded")
        return body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

def collect(projects, get, limit=5, pause=time.sleep, today=None):
    today = today or date.today()
    result = {"publication_allowed":False,"archive_status":"not_checked","documents":[],"records":[],"warnings":[]}
    try:
        links = discover(get(ARCHIVE))
    except HTTPError as exc:
        result.update(archive_status="restricted" if exc.code in (401,403,429) else "source_error", http_status=exc.code)
        return result
    except (OSError, ValueError, LookupError) as exc:
        result.update(archive_status="source_error", error_type=type(exc).__name__)
        return result
    result["archive_status"] = "reachable" if links else "no_dated_links_extracted"
    result["dated_links"] = len(links)
    seen = set()
    for url, issued in links:
        if len(result["documents"]) >= min(max(limit,0),10):
            break
        if url in seen or date.fromisoformat(issued)>today:
            continue
        seen.add(url)
        item = {"source_url":url,"notice_date":issued}
        result["documents"].append(item)
        pause(2)
        try:
            report = reconcile(parse_notice(get(url), url, issued), projects)
            item.update(status="parsed" if report["records"] else "no_cases_extracted", records=len(report["records"]))
            result["records"].extend(report["records"])
            result["warnings"].extend({"source_url":url,"warning":w} for w in report["warnings"])
        except HTTPError as exc:
            item.update(status="restricted" if exc.code in (401,403,429) else "source_error", http_status=exc.code)
            if exc.code in (401,403,429):
                result["stopped_on_restriction"] = True
                break
        except (OSError, ValueError, LookupError) as exc:
            item.update(status="source_error", error_type=type(exc).__name__)
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if root in output.parents or output == root:
        p.error("Review output must be outside repository")
    projects = json.loads((root/"data/durham/projects.json").read_text())
    opener = build_opener(NoRedirect())
    report = collect(projects, lambda url:fetch(url, opener))
    output.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print("Archive status:",report["archive_status"],"documents:",len(report["documents"]),"review records:",len(report["records"]))

if __name__ == "__main__":
    main()
