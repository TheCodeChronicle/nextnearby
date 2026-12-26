"""Collect review-only document links across configured municipal source gaps."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, unquote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

from municipal_source_priorities import candidates, ROOT
from moore_source_inventory import SOURCES
from vass_meeting_documents import discover as vass_discover, BASE as VASS_BASE

def safe_origin(url):
    u = urlsplit(url)
    return u.scheme == "https" and u.hostname and u.netloc == u.hostname

def discover(page, base):
    origin = urlsplit(base)
    if not safe_origin(base):
        raise ValueError("Invalid index origin")
    records = {}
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
            href, self.href = self.href, None
            label = " ".join(" ".join(self.parts).split())
            try:
                u = urlsplit(urljoin(base, href))
                if not safe_origin(u.geturl()) or u.hostname != origin.hostname:
                    return
            except ValueError:
                return
            path = unquote(u.path)
            if ".." in path.split("/") or not (path.lower().endswith(".pdf") or re.match(r"^/(AgendaCenter/ViewFile|DocumentCenter/View|home/showpublisheddocument)/", path, re.I)):
                return
            if not re.search(r"agenda|minutes|packet|planning|rezon|hearing|subdivision", label + " " + path, re.I):
                return
            url = u._replace(fragment="").geturl()
            records[url] = {"url": url, "label": label[:300], "review_required": True}
    Links().feed(page)
    return list(records.values())

def inventory(root=ROOT):
    """Only configured municipal origins; never treat research links as approved endpoints."""
    result = {}
    for s in SOURCES:
        if s["adapter"]:
            result[s["url"]] = {"url": s["url"], "areas": [s["area"]]}
    # Exact county-hosted historical archive, explicitly scoped to Goldston.
    if (root / "towns" / "goldston.json").is_file():
        url = "https://www.chathamcountync.gov/government/departments-programs-i-z/planning/town-of-goldston/agendas-and-minutes"
        result[url] = {"url": url, "areas": ["Goldston"]}
    for row in candidates(root):
        # Catalog-only places remain in the onboarding queue, not the approved fetch inventory.
        config_path = root / "towns" / (row["slug"]+".json")
        if row.get("reason") == "not_onboarded" or not config_path.is_file():
            continue
        town = json.loads(config_path.read_text(encoding="utf-8"))
        display = town.get("display", {})
        url = display.get("agenda_center") if row["source"] == "agendas" else display.get("map_page")
        try:
            if not url or not safe_origin(url) or urlsplit(url).hostname != urlsplit(town.get("base","")).hostname:
                continue
        except ValueError:
            continue
        item = result.setdefault(url, {"url": url, "areas": []})
        item["areas"] = sorted(set(item["areas"] + [row["town"]]))
    return [result[k] for k in sorted(result)]

class SameOriginRedirect(HTTPRedirectHandler):
    max_redirections = 3
    max_repeats = 2
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if safe_origin(newurl) and urlsplit(newurl).hostname == urlsplit(req.full_url).hostname:
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        return None

def fetch(url):
    if not safe_origin(url):
        raise ValueError("Invalid origin")
    with build_opener(SameOriginRedirect()).open(Request(url, headers={"User-Agent":"NextNearby municipal research"}), timeout=10) as response:
        content_type = response.headers.get_content_type()
        if content_type == "application/pdf":
            if response.read(5) != b"%PDF-":
                raise ValueError("Invalid PDF signature")
            return {"pdf_url": response.geturl()}
        if content_type != "text/html":
            raise ValueError("Expected HTML or PDF")
        raw = response.read(12_000_001)
        if len(raw)>12_000_000:
            raise ValueError("Index exceeds size limit")
        return raw.decode("utf-8", errors="replace")

def collect(sources, loader=fetch):
    documents, outcomes = {}, []
    for source in sources:
        url = source["url"]
        try:
            page = loader(url)
            if isinstance(page, dict) and page.get("pdf_url"):
                rows = [{"url": page["pdf_url"], "label": "Direct municipal PDF (contents not reviewed)", "review_required": True}]
            else:
                rows = discover(page, url)
                if url == VASS_BASE:
                    rows += vass_discover(page)
            for row in rows:
                key = row["url"]
                item = documents.setdefault(key, dict(row, index_urls=[], potential_service_areas=[]))
                item["index_urls"] = sorted(set(item["index_urls"]+[url]))
                item["potential_service_areas"] = sorted(set(item["potential_service_areas"]+source["areas"]))
                item["jurisdiction"] = None
                item["review_status"] = "pending_manual_review"
                item["id"] = hashlib.sha256(key.encode()).hexdigest()[:24]
            outcomes.append({"url":url,"status":"candidates_found" if rows else "no_matching_links","count":len(rows)})
        except HTTPError as exc:
            status = "access_restricted" if exc.code in (401, 403, 429) else "source_error"
            outcomes.append({"url":url,"status":status,"http_status":exc.code,"error":str(exc)[:300]})
        except (OSError, ValueError) as exc:
            outcomes.append({"url":url,"status":"source_error","error":str(exc)[:300]})
    return {"publication_allowed":False,"record_count":len(documents),"sources":outcomes,"records":list(documents.values())}

def select_areas(sources, areas):
    wanted = {area.strip().casefold() for area in areas}
    return [s for s in sources if not wanted or wanted.intersection(a.casefold() for a in s["areas"])]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--batch",type=int,default=0)
    p.add_argument("--batch-size",type=int,default=15)
    p.add_argument("--area", action="append", default=[], help="Limit to configured service area (repeatable)")
    a = p.parse_args()
    out = a.output.resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit("Output must be outside repository")
    sources = select_areas(inventory(), a.area)
    if a.area and not sources:
        raise SystemExit("No configured sources match requested areas")
    if not 1 <= a.batch_size <= 20 or a.batch < 0:
        raise SystemExit("Invalid batch")
    start = a.batch*a.batch_size
    report = collect(sources[start:start+a.batch_size])
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({"source_count":len(sources),"batch":a.batch,"record_count":report["record_count"],"sources":report["sources"]}))
if __name__ == "__main__":
    main()
