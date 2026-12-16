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


def stage_fayetteville(permits=False, request=None):
    source = PERMITS if permits else INFRA
    fields = "Construction_Type,Sub_Type,Pemit_Number,Year" if permits else "projname,projtype,projid,projstatus"
    return _stage(request or (lambda params: fetch(params,source)), source, fields,
                  "Year=2026" if permits else "1=1")


def _stage(request, source, fields, where="1=1"):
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
                if str(status)!="2026" or not str(reference or "").strip():
                    raise ValueError("Invalid permit year or reference")
                name=f"{name or 'Construction'} · Permit {reference}"
                status="Permit record (2026)"
            if not isinstance(name,str) or not name.strip():
                raise ValueError("Unnamed project")
            records[oid]=dict(slug="mebane" if source==MEBANE else "fayetteville",
                              name=name.strip(),category=category,reference=reference,
                              stage=status,source=source,source_id=str(oid),review_required=True)
    if set(records)!=set(ids):
        raise ValueError("Incomplete source")
    return [records[k] for k in sorted(records)]


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed",nargs="?",default="mebane",choices=["mebane","fayetteville","fayetteville-permits"])
    feed=parser.parse_args().feed
    rows=stage_mebane() if feed=="mebane" else stage_fayetteville(feed=="fayetteville-permits")
    print(json.dumps(rows,ensure_ascii=False,indent=2))
