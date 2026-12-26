"""Match document metadata against existing projects without changing records."""
from collections import defaultdict, Counter
from urllib.parse import urlsplit
from municipal_source_priorities import ROOT, read
from regional_review_priority import CASE

def source_key(value):
    if not isinstance(value,str):
        return None
    try:
        u=urlsplit(value)
        if u.scheme not in ("https","http") or not u.hostname:
            return None
        return u._replace(fragment="").geturl()
    except ValueError:
        return None

def match(report, root=ROOT):
    if report.get("publication_allowed") is not False:
        raise ValueError("Expected review-only report")
    cases, links = defaultdict(set), defaultdict(set)
    for path in sorted((root/"data").glob("*/projects.json")):
        for key, project in read(path).items():
            identity=(path.parent.name,key)
            for case in CASE.findall(key+" "+str(project.get("name",""))+" "+str(project.get("description",""))):
                cases[case.upper()].add(identity)
            for field in ("link","additional_source"):
                url=source_key(project.get(field))
                if url:
                    links[url].add(identity)
    rows=[]
    for original in report["records"]:
        if original.get("review_status")!="pending_manual_review" or original.get("jurisdiction") is not None:
            raise ValueError("Unexpected review state")
        row=dict(original)
        refs=set()
        for case in row.get("metadata_case_candidates",[]):
            for town,key in cases.get(case.upper(),set()):
                refs.add((town,key,"case_reference"))
        for snippet in row.get("pdf_evidence",[]):
            for case in snippet.get("case_references",[]):
                for town,key in cases.get(case.upper(),set()):
                    refs.add((town,key,"pdf_case_reference"))
        for town,key in links.get(source_key(row.get("url")),set()):
            refs.add((town,key,"shared_source_url"))
        row["possible_existing_projects"]=[{"town_slug":town,"project_key":key,"reason":reason} for town,key,reason in sorted(refs)]
        row["matching_status"]="possible_existing_reference" if refs else "no_metadata_match"
        rows.append(row)
    return dict(report,records=rows,matching_summary=dict(Counter(r["matching_status"] for r in rows)))
