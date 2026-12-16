"""Read-only source review. Never replaces a published dataset."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

MEBANE = ("https://services8.arcgis.com/pqfZyBvxpstAt1gO/ArcGIS/rest/services/"
          "Developments_%28Public_View%29/FeatureServer/1")


def fetch(params):
    with urlopen(MEBANE+"/query?"+urlencode(dict(params,f="json")),timeout=25) as response:
        raw=response.read(4_000_001)
    if len(raw)>4_000_000:
        raise ValueError("Oversized response")
    result=json.loads(raw)
    if "error" in result or result.get("exceededTransferLimit"):
        raise ValueError("Source error or partial response")
    return result


def stage_mebane(request=fetch):
    ids=request(dict(where="1=1",returnIdsOnly="true"))["objectIds"]
    if not ids or len(ids)>50000 or any(type(i)!=int for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Unexpected source inventory")
    records={}
    for i in range(0,len(ids),100):
        batch=ids[i:i+100]
        data=request(dict(objectIds=",".join(map(str,batch)),returnGeometry="false",
                          outFields="OBJECTID,Name,Category,CaseNumber,Statue"))
        for feature in data["features"]:
            a=feature["attributes"]
            oid=a["OBJECTID"]
            if type(oid)!=int or oid not in batch or oid in records:
                raise ValueError("Identity mismatch")
            if not isinstance(a["Name"],str) or not a["Name"].strip():
                raise ValueError("Unnamed project")
            records[oid]=dict(slug="mebane",name=a["Name"].strip(),category=a["Category"],
                              reference=a["CaseNumber"],stage=a["Statue"],source=MEBANE,
                              source_id=str(oid),review_required=True)
    if set(records)!=set(ids):
        raise ValueError("Incomplete source")
    return [records[k] for k in sorted(records)]


if __name__=="__main__":
    print(json.dumps(stage_mebane(),ensure_ascii=False,indent=2))
