"""Bounded, review-only Moore County CivicClerk agenda and minutes discovery."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from urllib.parse import urlsplit
from collect_moore_meetings import NoRedirect
from civicclerk import api, fetch_events, listings, wanted, is_canceled, valid_id, local_when, category, portal, file_url

TENANT = "mooreconc"
CATEGORIES = ("planning board", "board of commissioners", "board of adjustment")
MAX_BYTES = 2 * 1024 * 1024

def fetch(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != TENANT+".api.civicclerk.com" or parts.path != "/v1/Events" or parts.fragment:
        raise ValueError("Unexpected source identity")
    with build_opener(NoRedirect()).open(Request(url, headers={"User-Agent":"NextNearby public meeting document review"}), timeout=12) as response:
        raw = response.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError("Response exceeds review limit")
        return json.loads(raw)

def collect(today, get=fetch):
    report = {"jurisdiction":"Moore County", "tenant":TENANT, "publication_allowed":False, "documents":[]}
    requests = 0
    def bounded(url):
        nonlocal requests
        requests += 1
        if requests > 5:
            raise ValueError("Request budget exceeded")
        return get(url)
    try:
        events = fetch_events(TENANT, today-timedelta(days=180), today+timedelta(days=45), fetch_fn=bounded, page=100)
        rows = [dict(row,document_type="agenda") for row in listings(events, TENANT, CATEGORIES)]
        for event in events:
            if event.get("isPublished") != "Published" or not wanted(event,CATEGORIES) or is_canceled(event):
                continue
            day,_=local_when(event)
            try:
                if date.fromisoformat(day)>today:
                    continue
            except ValueError:
                continue
            for f in event.get("publishedFiles") or []:
                if not isinstance(f,dict) or str(f.get("type","")).strip().lower() not in ("minutes","approved minutes","meeting minutes") or not valid_id(f.get("fileId")):
                    continue
                labels = " ".join(str(f.get(k) or "") for k in ("title","name","fileName","displayName","description"))
                if "draft" in labels.casefold() or "unapproved" in labels.casefold():
                    continue
                fid=f["fileId"]
                eid=event["id"]
                rows.append({"id":f"cc{eid}","board":category(event),"meeting_date":day,"title":event.get("eventName") or event.get("agendaName") or "","url":f"{portal(TENANT)}/event/{eid}/files","file_url":file_url(TENANT,fid),"file_id":fid,"document_type":"minutes"})
        rows=list({row["file_url"]:row for row in rows}.values())
        report["document_type_counts"]={kind:sum(row["document_type"]==kind for row in rows) for kind in ("agenda","minutes")}
        report["event_count"] = len(events)
        report["matched_document_count"] = len(rows)
        report["documents"] = [dict(row,jurisdiction="Moore County",review_required=True,publication_allowed=False) for row in sorted(rows,key=lambda r:r["meeting_date"],reverse=True)[:30]]
        report["status"] = "references_discovered" if rows else "no_matching_references"
    except HTTPError as exc:
        report.update(status="restricted" if exc.code in (401,403,429) else "source_error",http_status=exc.code)
        exc.close()
    except (OSError,ValueError,RuntimeError,TypeError,AttributeError) as exc:
        report.update(status="source_error",error_type=type(exc).__name__)
    report["requests"] = min(requests,5)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    out=args.output.resolve()
    if out==root or root in out.parents:
        parser.error("Review output must be outside repository")
    report=collect(date.today())
    out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
