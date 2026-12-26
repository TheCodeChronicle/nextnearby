"""Consolidate regional review artifacts without publishing or modifying projects."""
import argparse
import json
from collections import Counter
from pathlib import Path
from municipal_source_priorities import ROOT
from regional_review_priority import prioritize
from regional_project_matching import match
from regional_pdf_evidence import enrich

def consolidate(reports):
    documents, sources = {}, {}
    for report in reports:
        if report.get("publication_allowed") is not False:
            raise ValueError("Expected review-only report")
        for source in report["sources"]:
            sources[source["url"]] = source
        for row in report["records"]:
            if row.get("review_status") != "pending_manual_review" or row.get("jurisdiction") is not None:
                raise ValueError("Unexpected candidate review state")
            key = row["url"]
            item = documents.setdefault(key, dict(row))
            for field in ("index_urls", "potential_service_areas"):
                item[field] = sorted(set(item.get(field, []) + row.get(field, [])))
    return {"schema_version":1,"publication_allowed":False,
            "source_count":len(sources),"record_count":len(documents),
            "source_outcomes":dict(Counter(s["status"] for s in sources.values())),
            "sources":[sources[k] for k in sorted(sources)],
            "records":[documents[k] for k in sorted(documents)]}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--pdf-evidence",action="store_true")
    args=parser.parse_args()
    out=args.output.resolve()
    if out==ROOT or ROOT in out.parents:
        raise SystemExit("Output must be outside repository")
    files=sorted(args.input.glob("regional-review-*/regional-review.json"))
    if not files:
        raise SystemExit("No batch reports found")
    result=consolidate([json.loads(p.read_text(encoding="utf-8")) for p in files])
    result=prioritize(result)
    if args.pdf_evidence:
        result=enrich(result)
    result=match(result)
    result["batch_count"]=len(files)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("sources","records")}))
if __name__=="__main__":
    main()
