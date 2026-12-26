"""Review official county agenda PDFs without altering municipal records."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from datetime import date
from civicclerk import file_url, valid_id, portal
from collect_moore_meetings import NoRedirect
from collect_moore_civicclerk import TENANT
from moore_pdf_review import extract, review_cases, MAX_BYTES

def valid(row):
    if not isinstance(row,dict) or row.get("jurisdiction")!="Moore County":
        return False
    fid=row.get("file_id")
    event=re.fullmatch(r"cc([0-9]+)",str(row.get("id","")))
    if not valid_id(fid) or not event:
        return False
    return row.get("file_url")==file_url(TENANT,fid) and row.get("url")==f"{portal(TENANT)}/event/{event[1]}/files/agenda/{fid}"

def fetch(row):
    if not valid(row):
        raise ValueError("Unexpected document identity")
    with build_opener(NoRedirect()).open(Request(row["file_url"],headers={"User-Agent":"NextNearby public meeting PDF review"}),timeout=12) as response:
        return response.read(MAX_BYTES+1)

def collect(discovery,get=fetch,convert=extract):
    report={"jurisdiction":"Moore County","publication_allowed":False,"documents":[]}
    rows=discovery.get("documents",[])
    report["discovered_document_count"]=len(rows)
    if discovery.get("tenant")!=TENANT or discovery.get("status")!="references_discovered":
        report["status"]="no_validated_discovery"
        return report
    seen=set()
    # Planning board first, followed by other boards; newest first within each.
    for row in sorted((r for r in rows if valid(r)),key=lambda r:(r.get("board")=="Planning Board",str(r.get("meeting_date",""))),reverse=True):
        if len(report["documents"])>=4:
            break
        if row["file_url"] in seen:
            continue
        seen.add(row["file_url"])
        entry={k:row.get(k) for k in ("id","board","meeting_date","url","file_id")}
        entry.update(publication_allowed=False,review_required=True)
        report["documents"].append(entry)
        try:
            date.fromisoformat(row["meeting_date"])
            raw=get(row)
            if not isinstance(raw,bytes) or len(raw)>MAX_BYTES or not raw.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF")
            text=convert(raw)
            entry.update(sha256=hashlib.sha256(raw).hexdigest(),text_characters=len(text.strip()),page_limit=60,status="readable_pdf" if len(text.strip())>=100 else "manual_review",cases=review_cases(text,{}) if len(text.strip())>=100 else [])
        except HTTPError as exc:
            entry.update(status="restricted" if exc.code in (401,403,429) else "source_error",http_status=exc.code)
            exc.close()
            if entry["status"]=="restricted":
                break
        except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:
            entry.update(status="manual_review",error_type=type(exc).__name__)
    report["attempted_document_count"]=len(report["documents"])
    report["unprocessed_reference_count"]=max(0,len(rows)-len(report["documents"]))
    report["status"]="review_only"
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    root=Path(__file__).resolve().parent
    output=args.output.resolve()
    if output==root or root in output.parents:
        p.error("Review output must be outside repository")
    report=collect(json.loads(args.input.read_text()))
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
