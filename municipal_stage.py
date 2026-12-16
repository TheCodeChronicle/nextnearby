"""Read-only source review. Never replaces a published dataset."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

MEBANE = ("https://services8.arcgis.com/pqfZyBvxpstAt1gO/ArcGIS/rest/services/"
          "Developments_%28Public_View%29/FeatureServer/1")


CITY = "https://services.arcgis.com/j3zNT485kmwrBtMJ/ArcGIS/rest/services/"
INFRA = CITY+"InfrastructureProjects_13_view/FeatureServer/0"
PERMITS = CITY+"NewConstructionPoints/FeatureServer/4"


def fetch(params, source=MEBANE):
    with urlopen(source+"/query?"+urlencode(dict(params,f="json")),timeout=25) as response:
        raw=response.read(4_000_001)
    if len(raw)>4_000_000:
        raise ValueError("Oversized response")
    result=json.loads(raw)
    if "error" in result or result.get("exceededTransferLimit"):
        raise ValueError("Source error or partial response")
    return result


def stage_mebane(request=fetch):
    return _stage(request, MEBANE, "Name,Category,CaseNumber,Statue")


def stage_fayetteville(permits=False, request=None, *, year=None):
    if year is not None and (not permits or type(year) is not int or not 2019 <= year <= 2026):
        raise ValueError("Expected a Fayetteville permit year from 2019 to 2026")
    year=year or 2026
    source = PERMITS if permits else INFRA
    fields = "Construction_Type,Sub_Type,Pemit_Number,Year" if permits else "projname,projtype,projid,projstatus"
    return _stage(request or (lambda params: fetch(params,source)), source, fields,
                  year if permits else None)


def _stage(request, source, fields, year=None):
    where=f"Year={year}" if year else "1=1"
    ids=request(dict(where=where,returnIdsOnly="true"))["objectIds"]
    if not ids or len(ids)>50000 or any(type(i)!=int for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Unexpected source inventory")
    records={}
    for i in range(0,len(ids),100):
        batch=ids[i:i+100]
        data=request(dict(objectIds=",".join(map(str,batch)),returnGeometry="false",
                          outFields="OBJECTID,"+fields))
        for feature in data["features"]:
            a=feature["attributes"]
            oid=a["OBJECTID"]
            if type(oid)!=int or oid not in batch or oid in records:
                raise ValueError("Identity mismatch")
            name,category,reference,status=(a[field] for field in fields.split(","))
            if source==PERMITS:
                if str(status)!=str(year) or not str(reference or "").strip():
                    raise ValueError("Invalid permit year or reference")
                name=f"{name or 'Construction'} · Permit {reference}"
                status=f"Permit record ({year})"
            if not isinstance(name,str) or not name.strip():
                raise ValueError("Unnamed project")
            records[oid]=dict(slug="mebane" if source==MEBANE else "fayetteville",
                              name=name.strip(),category=category,reference=reference,
                              stage=status,source=source,source_id=str(oid),review_required=True)
    if set(records)!=set(ids):
        raise ValueError("Incomplete source")
    return [records[k] for k in sorted(records)]


def review(rows):
    """Count ambiguous references separately without merging or publishing records."""
    from collections import Counter
    refs=Counter()
    identities=set()
    missing=0
    for row in rows:
        identity=(row["source"],row["source_id"])
        if identity in identities:
            raise ValueError("Duplicate source identity")
        identities.add(identity)
        ref=" ".join(str(row.get("reference") or "").casefold().split())
        if ref:
            refs[(row["source"],ref)]+=1
        else:
            missing+=1
    return dict(records=len(rows),missing_reference=missing,
                repeated_reference_groups=sum(n>1 for n in refs.values()),
                rows_with_repeated_reference=sum(n for n in refs.values() if n>1),
                review_required=True)


def permit_review(loader=stage_fayetteville):
    """Report all supported years together only after every year succeeds."""
    grouped={year:loader(True,year=year) for year in range(2019,2027)}
    if any(not rows for rows in grouped.values()):
        raise ValueError("Incomplete historical coverage")
    return {"years":{year:review(rows) for year,rows in grouped.items()},
            "combined":review([r for rows in grouped.values() for r in rows])}


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed",nargs="?",default="mebane",choices=["mebane","fayetteville","fayetteville-permits"])
    parser.add_argument("--year",type=int,help="Fayetteville permit year (default 2026)")
    parser.add_argument("--summary",action="store_true",help="Output aggregate review counts only")
    parser.add_argument("--all-years",action="store_true",help="Aggregate Fayetteville permit review for 2019–2026")
    args=parser.parse_args()
    if args.all_years:
        if args.feed!="fayetteville-permits" or args.year is not None:
            parser.error("--all-years requires fayetteville-permits without --year")
        print(json.dumps(permit_review(),indent=2))
        raise SystemExit(0)
    feed=args.feed
    if args.year is not None and feed!="fayetteville-permits":
        parser.error("--year applies only to fayetteville-permits")
    rows=stage_mebane() if feed=="mebane" else stage_fayetteville(feed=="fayetteville-permits",year=args.year)
    if args.summary:rows=review(rows)
    print(json.dumps(rows,ensure_ascii=False,indent=2))
