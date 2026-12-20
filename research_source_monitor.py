"""Bounded availability checks for explicitly approved public research hosts.
Never interpret HTTP success as factual verification.
"""
import argparse
import json
import ssl
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urldefrag
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler
from urllib.error import HTTPError, URLError
from research_queue import build
from research_sources import inventory

HOSTS = frozenset({
    "www.fuquay-varina.org", "fuquay-varina.org",
    "www.hollyspringsnc.gov", "hollyspringsnc.gov",
    "www.apexnc.org", "apexnc.org",
    "www.garnernc.gov", "garnernc.gov",
    "www.angier.org", "angier.org",
    "www.sanfordnc.net", "sanfordnc.net",
    "www.hillsboroughnc.gov", "hillsboroughnc.gov",
    "www.johnstonnc.gov", "johnstonnc.gov",
    "townofkenly.com", "broadwaync.com",
    "www.carrboronc.gov", "www.chapelhillnc.gov",
    "www.pittsboronc.gov", "www.morrisvillenc.gov",
    "mpvre.com", "www.coatsnc.org", "permits.harnett.org", "www.cityofdunn.org",
    "www.lillingtonnc.org", "lillingtonnc.org", "www.archerlodgenc.gov",
    "www.smithfield-nc.com", "www.growwithjoco.com", "www.fayettevillenc.gov",
    "www.ncdot.gov", "www.chathamcountync.gov", "www.tractorsupply.com",
    "corporate.publix.com", "www.planetfitness.com", "www.broadwaync.com",
    "www.cumberlandcountync.gov", "cumberlandcountync.gov", "co.cumberland.nc.us",
    "www.moorecountync.gov", "moorecountync.gov", "gis.moorecountync.gov",
    "www.vopnc.org", "vopnc.org", "www.harnett.org", "harnett.org",
    "meetings.boardbook.org", "harnettedc.org", "www.crosspointlogisticscenter.com", "jocoreport.com", "abc11.com",
})

def allowed(url):
    try:
        p = urlsplit(url)
        return (p.scheme == "https" and p.hostname in HOSTS
                and p.port in (None, 443) and not p.username and not p.password
                and not any(ord(c) < 32 for c in url))
    except (TypeError, ValueError):
        return False

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def classify(code):
    if 200 <= code < 300:
        return "reachable"
    if 300 <= code < 400:
        return "redirect_review"
    if code in (401, 403, 429):
        return "restricted_or_rate_limited"
    if code in (404, 410):
        return "not_found"
    if code >= 500:
        return "server_error"
    return "http_error"

def check(url, opener):
    if not allowed(url):
        return {"availability": "outside_approved_hosts"}
    req = Request(urldefrag(url).url, method="HEAD",
                  headers={"User-Agent": "TriangleResearchMonitor/1.0 (public source availability audit)"})
    try:
        with opener.open(req, timeout=8) as response:
            code = response.status
    except HTTPError as exc:
        code = exc.code
        exc.close()
    except (URLError, TimeoutError, OSError, ValueError):
        return {"availability": "network_error"}
    return {"availability": "method_unsupported" if code in (405, 501) else classify(code),
            "http_status": code}

def audit(report, limit=20, opener=None, pause=time.sleep, slot=0):
    if opener is None:
        opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    outcomes, cache = [], {}
    keys = sorted({urldefrag(item["url"]).url for item in report["sources"] if allowed(item["url"])})
    batches = (len(keys) + limit - 1) // limit
    batch = slot % max(1, batches)
    selected = set(keys[batch * limit:(batch + 1) * limit])
    for item in report["sources"]:
        url = item["url"]
        key = urldefrag(url).url
        if not allowed(url):
            result = {"availability": "outside_approved_hosts"}
        elif key in cache:
            result = cache[key]
        elif key not in selected:
            result = {"availability": "not_checked_budget"}
        else:
            result = check(url, opener)
            cache[key] = result
            pause(1)
        outcomes.append({**item, **result, "claim_verified": False})
    return {"checked_at": datetime.now(timezone.utc).isoformat(),
            "publication_allowed": False, "requests_attempted": len(cache),
            "batch": batch, "batch_count": batches, "eligible_unique_urls": len(keys),
            "counts": dict(Counter(r["availability"] for r in outcomes)), "sources": outcomes}

def inventory_with_reviews(root, queue):
    rows = list(queue["records"])
    for item in json.loads((root/"regional-reviews.json").read_text()):
        rows.append({"id":item["area"]+"/"+item["name"], "source":item["source"]})
    for path in sorted((root/"data").glob("*/projects.json")):
        for key, project in json.loads(path.read_text()).items():
            if isinstance(project,dict) and project.get("link"):
                rows.append({"id":path.parent.name+"/"+key, "source":project["link"]})
    # Include published municipal planning and agenda references, even where a
    # structured project feed is not connected. Only approved hosts are fetched.
    for path in sorted((root/"towns").glob("*.json")):
        town=json.loads(path.read_text())
        display=town.get("display",{})
        for field in ("agenda_center","map_page"):
            if display.get(field):
                rows.append({"id":"municipal/"+path.stem+"/"+field,"source":display[field]})
        for idx, item in enumerate(display.get("research_links",[])):
            if isinstance(item,list) and len(item)>=2:
                rows.append({"id":"municipal/"+path.stem+"/research/"+str(idx),"source":item[1]})
    return inventory({"records":rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, choices=range(1, 51), default=20)
    parser.add_argument("--slot", type=int, default=None)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if output == root or root in output.parents:
        raise SystemExit("Output must be outside repository")
    q = build(root)
    if q["errors"]:
        raise SystemExit("Research input errors")
    slot = args.slot if args.slot is not None else int(datetime.now(timezone.utc).timestamp()) // 86400
    report = audit(inventory_with_reviews(root, q), args.limit, slot=slot)
    output.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="sources"}, indent=2))

if __name__ == "__main__":
    main()
