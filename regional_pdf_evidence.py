"""Bounded PDF text evidence extraction for review only; never publishes projects."""
import re
from collections import Counter
import subprocess
from http.client import HTTPException
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from urllib.parse import urlsplit, quote
from collect_regional_review import SameOriginRedirect, safe_origin
from regional_review_priority import CASE, TERMS

MAX_BYTES=12_000_000
MAX_PAGES=20
MAX_DOCUMENTS=12

def document_url(url):
    if not safe_origin(url) or any(ord(ch)<32 or ord(ch)==127 for ch in url):
        raise ValueError("Invalid document origin or control character")
    u=urlsplit(url)
    return u._replace(path=quote(u.path,safe="/%:@!$&'()*+,;=-._~"),
                      query=quote(u.query,safe="%=&/?+:@!$'()*;,.-_~"),fragment="").geturl()

def pdf_text(url):
    url=document_url(url)
    with build_opener(SameOriginRedirect()).open(Request(url,headers={"User-Agent":"NextNearby municipal research"}),timeout=12) as response:
        if response.headers.get_content_type() not in ("application/pdf","application/octet-stream"):
            raise ValueError("Expected PDF response")
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES or not raw.startswith(b"%PDF-"):
        raise ValueError("Invalid or oversized PDF")
    with TemporaryDirectory() as folder:
        file=Path(folder)/"document.pdf"
        file.write_bytes(raw)
        output=Path(folder)/"document.txt"
        subprocess.run(["pdftotext","-f","1","-l",str(MAX_PAGES),"-layout",str(file),str(output)],check=True,timeout=15,capture_output=True)
        with output.open(encoding="utf-8",errors="replace") as stream:
            return stream.read(250_000)

def evidence(text):
    snippets=[]
    for line in text.splitlines():
        line=" ".join(line.split())
        cases=sorted({m.upper() for m in CASE.findall(line)})
        signals=sorted(k for k,v in TERMS.items() if re.search(v,line,re.I))
        if cases or signals:
            snippets.append({"text":line[:350],"case_references":cases,"signals":signals})
        if len(snippets)>=25:
            break
    return snippets

def enrich(report,loader=pdf_text,limit=MAX_DOCUMENTS,include_standard=False,batch=0,history=None):
    if report.get("publication_allowed") is not False:
        raise ValueError("Expected review-only report")
    if not 0<=limit<=MAX_DOCUMENTS:
        raise ValueError("Invalid extraction limit")
    if not isinstance(batch,int) or batch<0:
        raise ValueError("Invalid batch")
    eligible=[r for r in report["records"] if include_standard or r.get("review_priority") in ("high","medium")]
    prior = {}
    if history is not None:
        if history.get("publication_allowed") is not False:
            raise ValueError("Expected review-only history")
        for r in history.get("records",[]):
            if r.get("review_status")=="pending_manual_review" and r.get("jurisdiction") is None:
                prior[r["url"]]=r
        # New documents first, then prior failures; successful extracts are retained.
        eligible=[r for r in eligible if prior.get(r["url"],{}).get("pdf_evidence_status")!="text_extracted"]
        eligible.sort(key=lambda r: prior.get(r["url"],{}).get("pdf_evidence_status") not in (None,"not_attempted"))
        batch=0
    batch_count=(len(eligible)+limit-1)//limit if limit else 0
    batch_index=batch%batch_count if batch_count else 0
    selected={r["url"] for r in eligible[batch_index*limit:(batch_index+1)*limit]}
    rows=[]
    attempted=0
    restricted_hosts=set()
    for original in report["records"]:
        if original.get("review_status")!="pending_manual_review" or original.get("jurisdiction") is not None:
            raise ValueError("Unexpected review state")
        row=dict(original)
        row["pdf_evidence_status"]="not_attempted"
        host=urlsplit(row["url"]).hostname
        previous=prior.get(row["url"],{})
        if previous.get("pdf_evidence_status")=="text_extracted":
            for key in ("pdf_evidence","pdf_evidence_status","pdf_page_limit"):
                if key in previous:
                    row[key]=previous[key]
            row["pdf_evidence_reused"]=True
        elif host in restricted_hosts:
            row["pdf_evidence_status"]="skipped_access_restricted"
        elif attempted<limit and row["url"] in selected:
            attempted+=1
            try:
                text=loader(row["url"])
                row["pdf_evidence"]=evidence(text)
                row["pdf_evidence_status"]="text_extracted" if text.strip() else "no_extractable_text"
                row["pdf_page_limit"]=MAX_PAGES
                row["document_contents_reviewed"]=False
            except HTTPError as exc:
                row["pdf_evidence_status"]="extraction_error"
                row["pdf_evidence_error"]="HTTPError"
                row["pdf_http_status"]=exc.code
                if exc.code in (401,403,429):
                    restricted_hosts.add(host)
                exc.close()
            except (OSError,ValueError,HTTPException,subprocess.SubprocessError) as exc:
                row["pdf_evidence_status"]="extraction_error"
                row["pdf_evidence_error"]=type(exc).__name__
        if row["pdf_evidence_status"]=="not_attempted" and previous.get("pdf_evidence_status") in ("extraction_error","no_extractable_text","skipped_access_restricted"):
            for key in ("pdf_evidence_status","pdf_evidence_error","pdf_http_status"):
                if key in previous:
                    row[key]=previous[key]
        rows.append(row)
    return dict(report,records=rows,pdf_extraction_attempted=attempted,
                pdf_batch_index=batch_index,pdf_batch_count=batch_count,
                pdf_extraction_outcomes=dict(Counter(r['pdf_evidence_status'] for r in rows)),
                pdf_evidence_snippet_count=sum(len(r.get('pdf_evidence',[])) for r in rows))
