"""Read-only production checks. No private credentials, writes or automatic rollback."""
import json
import time
from datetime import datetime, timezone, date
from urllib.request import Request, urlopen
from pathlib import Path
from urllib.error import HTTPError
from zoneinfo import ZoneInfo
import argparse
from urllib.parse import urlsplit
from xml.etree import ElementTree

import os
BASE=os.environ.get("NN_PUBLIC_ORIGIN") or "https://www.explorenextnearby.com"
OWNER=os.environ.get("NN_OWNER_ORIGIN") or "https://owner.explorenextnearby.com"
APEX = "https://explorenextnearby.com"
WWW = "https://www.explorenextnearby.com"
if BASE == APEX:
    BASE = WWW
if BASE not in ("https://nextnearby.onrender.com",WWW) or OWNER not in ("https://nextnearby-traffic.onrender.com","https://owner.explorenextnearby.com"):
    raise ValueError("Invalid deployment origin")
CHECKS=[("radar","/radar/","html"),("centers","/centers/","html"),("homepage","/","html"),("search","/search/","html"),("map","/map/","html"),("business directory","/business-discovery/","html"),("source coverage","/source-health/status.json","source"),("search data","/search/projects.json","projects"),("sitemap","/sitemap.xml","xml"),("nearby","/nearby/","html"),("real estate","/real-estate/","html"),("business data","/business-verification/registry.json","registry"),("map data","/map/projects.json","map")]

if BASE == WWW:
    CHECKS.extend([("traffic script","/traffic.js","traffic"),
                   ("town report","/town-health.json","town"),
                   ("SEO report","/seo-health.json","seo")])

def validate(kind, raw, today):
    if kind == "traffic":
        if (OWNER + "/event").encode() not in raw or b"<html" in raw.lower():
            raise ValueError("Unexpected collector destination")
        return {}
    if kind in ("town","seo"):
        data = json.loads(raw)
        if not isinstance(data,dict):
            raise ValueError("Invalid report")
        if kind == "town":
            rows = data.get("checks")
            if not isinstance(rows,list) or not rows or not all(isinstance(r,dict) and isinstance(r.get("town"),str) and r["town"] for r in rows):
                raise ValueError("Missing town checks")
            return {"towns":len(rows)}
        if data.get("host") != BASE or type(data.get("total")) is not int or data["total"] <= 0:
            raise ValueError("Invalid SEO host or count")
        return {"reported_urls":data["total"]}

    if kind=="html":
        if b"<html" not in raw.lower(): raise ValueError("HTML missing")
    elif kind=="xml":
        # This site publishes a single canonical URL sitemap, not a sitemap index.
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
            raise ValueError("Unexpected XML declaration")
        try:
            root=ElementTree.fromstring(raw)
        except ElementTree.ParseError as exc:
            raise ValueError("Malformed sitemap XML") from exc
        ns="{http://www.sitemaps.org/schemas/sitemap/0.9}"
        if root.tag!=ns+"urlset": raise ValueError("Unexpected sitemap root")
        urls=[]
        for entry in root.findall(ns+"url"):
            locs=entry.findall(ns+"loc")
            if len(locs)!=1 or not locs[0].text: raise ValueError("Missing sitemap URL")
            loc=locs[0].text
            p=urlsplit(loc)
            if (p.scheme!="https" or p.netloc!=urlsplit(BASE).netloc or
                not p.path.startswith("/") or not p.path.endswith("/") or
                p.query or p.fragment or loc!=loc.strip() or
                any(ch.isspace() for ch in loc) or "/../" in p.path or "/./" in p.path or "//" in p.path):
                raise ValueError("Noncanonical sitemap URL")
            urls.append(loc)
        if not urls or len(urls)>50000 or len(set(urls))!=len(urls):
            raise ValueError("Empty, oversized or duplicate sitemap")
        if BASE+"/" not in urls: raise ValueError("Homepage missing from sitemap")
        return {"sitemap_urls":len(urls)}
    elif kind in ("projects","registry","map"):
        data=json.loads(raw)
        if kind != "projects":
            key = "businesses" if kind == "registry" else "records"
            if not isinstance(data,dict):
                raise ValueError("Invalid dataset envelope")
            data = data.get(key)
        if not isinstance(data,list) or not data or any(not isinstance(r,dict) or not isinstance(r.get("id"),str) or not r["id"] for r in data): raise ValueError("Empty or invalid dataset records")
        if len({r["id"] for r in data})!=len(data): raise ValueError("Duplicate dataset record IDs")
        if kind == "projects":
            order = ["proposed", "approved", "construction_start", "completed"]
            for row in data:
                if not row.get("date_conflict"):
                    continue
                pairs = row.get("date_conflict_pairs")
                if not isinstance(pairs, list) or not pairs:
                    raise ValueError("Missing disputed dates")
                for pair in pairs:
                    if (not isinstance(pair, dict) or pair.get("earlier_field") not in order
                            or pair.get("later_field") not in order
                            or order.index(pair["earlier_field"]) >= order.index(pair["later_field"])
                            or date.fromisoformat(str(pair.get("earlier_date"))) <= date.fromisoformat(str(pair.get("later_date")))):
                        raise ValueError("Invalid disputed dates")
        return {"records":len(data)}
    elif kind=="source":
        data=json.loads(raw)
        if not isinstance(data,dict) or not isinstance(data.get("sources"),list) or not data["sources"] or not isinstance(data.get("generated"),str) or any(not isinstance(r,dict) for r in data["sources"]): raise ValueError("Source report missing")
        age=(today-date.fromisoformat(data["generated"])).days
        if age<0 or age>3: raise ValueError("Source report date outside freshness threshold")
        return {"age_days":age,"source_errors":sum(r.get("status")=="source_error" for r in data["sources"]),"unconnected":sum(r.get("status")=="not_connected" for r in data["sources"])}
    return {}

def check(name,path,kind,fetch=None,sleep=time.sleep):
    if fetch is None:
        def fetch(url):
            with urlopen(Request(url,headers={"User-Agent":"NextNearby-Health/1.0"}),timeout=25) as response:
                if response.geturl().split("/")[2] != BASE.split("/")[2]: raise ValueError("Unexpected redirect")
                raw=response.read(16_000_001)
                if len(raw)>16_000_000: raise ValueError("Response too large")
                return raw
    for attempt in range(1,4):
        try:
            details=validate(kind,fetch(BASE+path),datetime.now(ZoneInfo("America/New_York")).date())
            return {"check":name,"status":"healthy" if attempt==1 else "recovered","attempts":attempt,**details}
        except HTTPError as e:
            reason="HTTP "+str(e.code)
            if e.code not in (408,429,500,502,503,504): break
        except ValueError:
            reason="Invalid or stale response"
            break
        except (OSError,TimeoutError):
            reason="Network or timeout"
        if attempt<3: sleep(5*attempt)
    return {"check":name,"status":"failed","attempts":attempt,"reason":reason}

def collector_check(request=urlopen, origin=None):
    origin = origin or BASE
    # Only the existing no-write CORS check. Never generate traffic to test health.
    url=OWNER+"/check"
    probe=Request(url,data=b"check",headers={"Origin":origin,"Content-Type":"text/plain"})
    try:
        with request(probe,timeout=45) as response:
            healthy=(response.geturl()==url and response.status==204
                     and response.headers.get("Access-Control-Allow-Origin")==origin)
    except (OSError,TimeoutError,ValueError):
        healthy=False
    return {"check":"collector origin check" if origin != WWW else "www collector origin check","attempts":1,"status":"healthy" if healthy else "failed",
            "reason":"" if healthy else "Origin or collector unavailable"}

def redirect_check():
    from urllib.request import build_opener, HTTPRedirectHandler

    class StopRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    healthy = False
    path = "/apex/?from=route-check"
    try:
        with build_opener(StopRedirect).open(APEX + path, timeout=10):
            pass
    except HTTPError as response:
        with response:
            healthy = response.code == 301 and response.headers.get("Location") == WWW + path
    except OSError:
        pass
    return {"check": "apex redirect", "attempts": 1,
            "status": "healthy" if healthy else "failed",
            "reason": "" if healthy else "Expected permanent www redirect with path and query"}


def summarize(rows):
    """Keep service availability, coverage and untested private systems separate."""
    failed = [r["check"] for r in rows if r["status"] == "failed"]
    recovered = [r["check"] for r in rows if r["status"] == "recovered"]
    coverage = next((r for r in rows if r["check"] == "source coverage"), {})
    known = coverage.get("status") in ("healthy", "recovered") and "source_errors" in coverage
    incomplete = known and bool(coverage["source_errors"] or coverage["unconnected"])
    return {
        "public_service_status": "failed" if failed else "recovered" if recovered else "healthy" if rows else "unknown",
        "coverage_status": ("incomplete" if incomplete else "no_reported_gaps") if known else "unknown",
        "failed_checks": failed,
        "recovered_checks": recovered,
        "source_errors": coverage["source_errors"] if known else None,
        "unconnected_sources": coverage["unconnected"] if known else None,
        "private_checks": {
            "authenticated_owner_session": "not_checked",
            "database_connectivity": "not_checked",
            "off_project_restore": "not_checked",
            "scheduled_workflow_heartbeat": "not_checked",
            "client_error_rate": "not_checked",
            "analytics_event_persistence": "not_checked",
        },
        "recommended_actions": (
            (["Inspect failed endpoint and deployment logs; preserve the last verified snapshot."] if failed else [])
            + (["Investigate transient failures before changing production."] if recovered else [])
            + (["Review disconnected or failing sources; do not infer missing developments."] if incomplete else [])
            + (["Verify source report availability before assessing coverage."] if not known else [])
            + ["Validate private services through authorized owner checks; public probes do not establish their health."]
        )
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True)
    args=p.parse_args()
    rows=[check(*item) for item in CHECKS]
    rows.append(collector_check())
    if BASE == WWW:
        rows.append(collector_check(origin=APEX))
        rows.append(redirect_check())
    for row in rows:
        if row.get("source_errors"):
            print(f"::warning title=Municipal source errors::{row['source_errors']} failed source checks. Review the owner queue.")
    report={"checked_at":datetime.now(timezone.utc).isoformat(),"checks":rows,"summary":summarize(rows),"automatic_writes":False}
    Path(args.output).write_text(json.dumps(report,indent=2))
    for row in rows: print(row["check"],row["status"],row.get("reason",""))
    return int(any(r["status"]=="failed" for r in rows))

if __name__=="__main__": raise SystemExit(main())
