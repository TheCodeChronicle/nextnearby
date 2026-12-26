"""Validate discovered official meeting PDFs and identify existing case references.
Review evidence only; never infer approval from a mention.
"""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from collect_moore_meetings import NoRedirect
from moore_meeting_documents import HOSTS

MAX_BYTES = 12 * 1024 * 1024
CASE = re.compile(r"\b(?:RZ|CZ|SUP|ZMA|REZ)[ -]?\d{2,4}(?:[- ]\d{1,4})?\b", re.I)

def normalize(case):
    return re.sub(r"[^A-Z0-9]", "", str(case).upper())

def valid_url(url,town):
    if not isinstance(url,str) or town not in HOSTS:
        return False
    try:
        p=urlsplit(url)
    except ValueError:
        return False
    if p.scheme!="https" or p.netloc!=HOSTS[town] or p.fragment:
        return False
    if re.fullmatch(r"/apps/boards/meetings/viewdoc/(?:agenda|packet|minutes)\.ashx",p.path,re.I):
        args=parse_qs(p.query,keep_blank_values=True)
        return set(args)=={"meetingid"} and len(args["meetingid"])==1 and bool(re.fullmatch(r"[1-9]\d{0,9}",args["meetingid"][0]))
    return not p.query and unquote(p.path).lower().endswith(".pdf")

def fetch(url,town):
    if not valid_url(url,town):
        raise ValueError("Unexpected document identity")
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"NextNearby public meeting PDF review"}),timeout=12) as response:
        return response.read(MAX_BYTES+1)

def extract(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES or not raw.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"meeting.pdf"
        path.write_bytes(raw)
        # Bound pages, execution time and extracted text.
        result=subprocess.run(["pdftotext","-f","1","-l","60","-layout",str(path),"-"],capture_output=True,timeout=15,check=True)
        if len(result.stdout)>2*1024*1024:
            raise ValueError("Extracted text exceeds limit")
        return result.stdout.decode("utf-8",errors="replace")

def review_cases(text,projects):
    index={}
    for key,row in projects.items():
        if not isinstance(row,dict):
            continue
        for value in (key,row.get("number"),row.get("case_number")):
            if isinstance(value,str) and CASE.fullmatch(value):
                index.setdefault(normalize(value),set()).add(key)
    cases={}
    for page,body in enumerate(text.split("\f"),1):
        for match in CASE.finditer(body):
            key=normalize(match.group())
            item=cases.setdefault(key,{"case_reference":match.group(),"pages":set()})
            item["pages"].add(page)
    return [dict(item,pages=sorted(item["pages"]),existing_project_keys=sorted(index.get(key,set())),
                 status="case_mention_only",publication_allowed=False)
            for key,item in sorted(cases.items())]

def fair_queue(rows):
    """Newest documents first within each municipality, round-robin across towns."""
    groups={}
    seen=set()
    for row in rows:
        town,url=row.get("town"),row.get("url")
        if not valid_url(url,town) or url in seen:
            continue
        seen.add(url)
        groups.setdefault(town,[]).append(row)
    queues=[deque(sorted(group,key=lambda row:(row.get("meeting_date") or "",row["url"]),reverse=True))
            for group in groups.values()]
    while queues:
        remaining=[]
        for queue in queues:
            yield queue.popleft()
            if queue:
                remaining.append(queue)
        queues=remaining

def collect(discovery,projects,get=fetch,convert=extract,pause=time.sleep):
    result={"publication_allowed":False,"documents":[],
            "source_status":discovery.get("sources",[]),
            "discovered_document_count":len(discovery.get("documents",[]))}
    stopped=set()
    seen=set()
    for row in fair_queue(discovery.get("documents",[])):
        if len(result["documents"])>=6:
            break
        town,url=row.get("town"),row.get("url")
        if not valid_url(url,town) or town in stopped or url in seen:
            continue
        seen.add(url)
        entry={"town":town,"url":url,"meeting_date":row.get("meeting_date"),"document_type":row.get("document_type"),"status":"unverified","publication_allowed":False}
        result["documents"].append(entry)
        pause(1)
        try:
            raw=get(url,town)
            if not isinstance(raw,bytes) or len(raw)>MAX_BYTES or not raw.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF")
            text=convert(raw)
            entry.update(sha256=hashlib.sha256(raw).hexdigest(),text_characters=len(text.strip()),
                         status="readable_pdf" if len(text.strip())>=100 else "manual_review",
                         page_limit=60,cases=review_cases(text,projects.get(town,{})) if len(text.strip())>=100 else [])
        except HTTPError as exc:
            entry.update(status="restricted" if exc.code in (401,403,429) else "source_error",http_status=exc.code)
            if exc.code in (401,403,429):
                stopped.add(town)
            exc.close()
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            entry.update(status="manual_review",error_type=type(exc).__name__)
    result["attempted_document_count"]=len(result["documents"])
    result["unprocessed_reference_count"]=max(0,result["discovered_document_count"]-len(result["documents"]))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    root=Path(__file__).resolve().parent
    output=args.output.resolve()
    if output==root or root in output.parents:
        p.error("Review output must be outside repository")
    projects={town:json.loads((root/"data"/town/"projects.json").read_text()) for town in HOSTS}
    report=collect(json.loads(args.input.read_text()),projects)
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
