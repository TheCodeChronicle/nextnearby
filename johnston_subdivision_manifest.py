"""Build a validated, review-only manifest from Johnston subdivision archives."""
from johnston_approved_subdivisions import URLS,extract,fetch
import re
def prepare_johnston(reader=fetch,parser=extract):
    output=[]
    names=set()
    keys=set()
    for year in sorted(URLS):
        rows=parser(reader(year),year)
        if not rows or len(rows)>500:
            raise ValueError("Empty or oversized Johnston archive")
        for row in rows:
            source=f"johnston-approved-subdivisions-{year}"
            key=row.get("source_key","")
            name=row.get("development_name","")
            if row.get("source_id")!=source or not re.fullmatch(re.escape(source)+r":[a-f0-9]{64}",key) or key in keys:
                raise ValueError("Invalid project identity")
            if row.get("evidence_url")!=URLS[year] or row.get("approval_year")!=year or row.get("category")!="subdivision" or row.get("stage")!="planning_approved":
                raise ValueError("Invalid planning evidence")
            if row.get("publication_allowed") is not False or row.get("opening_verified") is not False or row.get("review_candidate") is not True:
                raise ValueError("Unsafe project")
            if not isinstance(name,str) or not 1<=len(name.strip())<=300 or type(row.get("lots")) is not int or not 1<=row["lots"]<=10000:
                raise ValueError("Invalid project details")
            normalized=" ".join(re.sub(r"[^\w]+"," ",name.casefold()).split())
            if normalized in names:
                raise ValueError("Cross-year project match requires review")
            names.add(normalized)
            keys.add(key)
            output.append(dict(row,jurisdiction="Johnston County",provisional_city=None,review_flags=["planning_record_only","current_status_unverified","municipal_boundary_unverified"]))
    return sorted(output,key=lambda row:row["source_key"])
if __name__=="__main__":
    import json
    rows=prepare_johnston()
    print(json.dumps({"validated_candidates":len(rows),"lots":sum(r["lots"] for r in rows),"publication_allowed":False}))
