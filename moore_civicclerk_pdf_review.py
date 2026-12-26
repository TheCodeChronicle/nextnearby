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
from research_queue import identifiers, PARCEL_FIELDS, CASE_FIELDS

def valid(row):
    if not isinstance(row,dict) or row.get("jurisdiction")!="Moore County":
        return False
    fid=row.get("file_id")
    event=re.fullmatch(r"cc([0-9]+)",str(row.get("id","")))
    if not valid_id(fid) or not event:
        return False
    kind=row.get("document_type","agenda")
    if kind not in ("agenda","minutes"):
        return False
    expected=f"{portal(TENANT)}/event/{event[1]}/files"
    if kind=="agenda":
        expected+=f"/agenda/{fid}"
    return row.get("file_url")==file_url(TENANT,fid) and row.get("url")==expected

def fetch(row):
    if not valid(row):
        raise ValueError("Unexpected document identity")
    with build_opener(NoRedirect()).open(Request(row["file_url"],headers={"User-Agent":"NextNearby public meeting PDF review"}),timeout=12) as response:
        return response.read(MAX_BYTES+1)

TOPICS = {
    "rezoning": r"\brezon(?:ing|e|ed)\b|\bzoning map amendment\b",
    "subdivision": r"\bsubdivision\b|\bpreliminary plat\b|\bfinal plat\b",
    "special_use": r"\bspecial use permit\b|\bconditional use permit\b",
    "site_plan": r"\bsite plan\b",
    "ordinance": r"\bordinance amendment\b|\btext amendment\b",
    "public_hearing": r"\bpublic hearing\b",
}

def topic_mentions(text):
    """Page-level screening only; a topic may refer to policy, not a project."""
    findings=[]
    for page,body in enumerate(text.split("\f"),1):
        for topic,pattern in TOPICS.items():
            if re.search(pattern,body,re.I):
                findings.append({"topic":topic,"page":page,"status":"topic_mention_only","publication_allowed":False})
    return findings

def evidence_locations(text):
    """Identify explicitly labeled parcel references and road-address candidates.
    No jurisdiction, ownership, project status or approval is inferred.
    """
    patterns = {
        "parcel_reference": r"\b(?:parcel\s*(?:id|number|no\.?|#)|PIN)\s*[:#]?\s*([0-9][0-9.\-]{4,24})\b",
        "road_address": r"\b(\d{1,6}\s+(?:[NSEW]\.?\s+)?(?:[A-Za-z0-9'-]+\s+){0,5}(?:Road|Rd\.?|Street|St\.?|Drive|Dr\.?|Avenue|Ave\.?|Lane|Ln\.?|Boulevard|Blvd\.?|Court|Ct\.?|Highway|Hwy\.?)\s*(?:\d{1,3})?)\b",
    }
    findings=[]
    seen=set()
    for page,body in enumerate(text.split("\f"),1):
        for line in body.splitlines():
            if not any(re.search(pattern,line,re.I) for pattern in TOPICS.values()):
                continue
            for kind,pattern in patterns.items():
                for match in re.finditer(pattern,line,re.I):
                    value=" ".join(match.group(1).split())
                    key=(kind,value.casefold(),page)
                    if key in seen:
                        continue
                    seen.add(key)
                    findings.append({"kind":kind,"value":value,"page":page,"status":"location_candidate_only","publication_allowed":False})
                    if len(findings)>=40:
                        return findings
    return findings

def county_index(root):
    """Use registry membership for possible matches, not proof of jurisdiction."""
    registry=json.loads((root/"regions.json").read_text(encoding="utf-8"))
    projects={}
    missing=[]
    for place,meta in sorted(registry["places"].items()):
        if not place.startswith("nc-") or "Moore" not in meta.get("counties",[]):
            continue
        town=place[3:]
        if not re.fullmatch(r"[a-z0-9-]+",town):
            continue
        path=root/"data"/town/"projects.json"
        try:
            rows=json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(rows,dict):
                raise ValueError("Expected project dictionary")
            projects[town]=rows
        except (OSError,ValueError):
            missing.append(town)
    return projects,missing

def address_token(value):
    """Conservative street-address comparison, never a jurisdiction assignment."""
    if not isinstance(value,str):
        return ""
    words=re.findall(r"[a-z0-9]+",value.casefold().split(",")[0])
    if not words or not words[0].isdigit():
        return ""
    suffix={"road":"rd","street":"st","drive":"dr","avenue":"ave","lane":"ln","boulevard":"blvd","court":"ct","highway":"hwy"}
    words=[suffix.get(w,w) for w in words]
    if len(words)==5 and words[1]=="nc" and words[2]=="hwy" and words[3].isdigit():
        return " ".join(words)
    if len(words)==4 and words[1]=="nc" and words[2].isdigit() and words[3]=="hwy":
        words=[words[0],"nc","hwy",words[2]]
    return " ".join(words)

def reconcile(document,projects):
    matches=[]
    for kind,field,values in (
        ("parcel",PARCEL_FIELDS,[v["value"] for v in document.get("location_candidates",[]) if v["kind"]=="parcel_reference"]),
        ("case",CASE_FIELDS,[v["case_reference"] for v in document.get("cases",[])]),
    ):
        for value in sorted(set(values)):
            tokens=identifiers({field[0]:value},field)
            hits=[]
            for town,rows in sorted(projects.items()):
                for key,row in sorted(rows.items()):
                    if not isinstance(row,dict):
                        continue
                    if tokens & identifiers(row,field):
                        hits.append({"town":town,"project_key":key})
            matches.append({"kind":kind,"reference":value,"possible_matches":hits,
                            "status":"possible_match" if hits else "no_indexed_match",
                            "jurisdiction_verified":False,"publication_allowed":False})
    for value in sorted({v["value"] for v in document.get("location_candidates",[]) if v["kind"]=="road_address"}):
        token=address_token(value)
        hits=[]
        if token:
            for town,rows in sorted(projects.items()):
                for key,row in sorted(rows.items()):
                    if isinstance(row,dict) and any(address_token(row.get(field))==token for field in ("address","street_address","location")):
                        hits.append({"town":town,"project_key":key})
        matches.append({"kind":"address","reference":value,"possible_matches":hits,"status":"possible_match" if hits else "no_indexed_match","jurisdiction_verified":False,"publication_allowed":False})
    return matches

def collect(discovery,get=fetch,convert=extract,offset=0,projects=None):
    report={"jurisdiction":"Moore County","publication_allowed":False,"documents":[]}
    rows=discovery.get("documents",[])
    report["discovered_document_count"]=len(rows)
    if discovery.get("tenant")!=TENANT or discovery.get("status")!="references_discovered":
        report["status"]="no_validated_discovery"
        return report
    seen=set()
    # Planning board first, followed by other boards; newest first within each.
    ordered=sorted((r for r in rows if valid(r)),key=lambda r:(r.get("document_type")=="minutes",r.get("board")=="Planning Board",str(r.get("meeting_date",""))),reverse=True)
    unique={row["file_url"]:row for row in reversed(ordered)}
    ordered=[row for row in ordered if unique.pop(row["file_url"],None) is not None]
    if ordered:
        offset=offset % len(ordered)
        ordered=ordered[offset:]+ordered[:offset]
    report["review_offset"]=offset
    for row in ordered:
        if len(report["documents"])>=4:
            break
        if row["file_url"] in seen:
            continue
        seen.add(row["file_url"])
        entry={k:row.get(k) for k in ("id","board","meeting_date","url","file_id")}
        entry.update(publication_allowed=False,review_required=True,document_type=row.get("document_type","agenda"))
        report["documents"].append(entry)
        try:
            date.fromisoformat(row["meeting_date"])
            raw=get(row)
            if not isinstance(raw,bytes) or len(raw)>MAX_BYTES or not raw.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF")
            text=convert(raw)
            entry.update(sha256=hashlib.sha256(raw).hexdigest(),text_characters=len(text.strip()),page_limit=60,status="readable_pdf" if len(text.strip())>=100 else "manual_review",cases=review_cases(text,{}) if len(text.strip())>=100 else [],topics=topic_mentions(text) if len(text.strip())>=100 else [],location_candidates=evidence_locations(text) if len(text.strip())>=100 else [])
            entry["reconciliation"]=reconcile(entry,projects or {})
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
    p.add_argument("--offset",type=int,default=0,help="Start at this position in the sorted review queue")
    args=p.parse_args()
    if args.offset<0:
        p.error("Offset must be nonnegative")
    root=Path(__file__).resolve().parent
    output=args.output.resolve()
    if output==root or root in output.parents:
        p.error("Review output must be outside repository")
    projects,missing=county_index(root)
    report=collect(json.loads(args.input.read_text()),offset=args.offset,projects=projects)
    report["indexed_communities"]=sorted(projects)
    report["missing_project_indexes"]=missing
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
