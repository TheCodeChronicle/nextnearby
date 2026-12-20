"""Publish source-reported transportation geometry separately from municipal pins."""
import json
import math
import os
from pathlib import Path
from urllib.parse import urlencode
from probe_ncdot import probe, ROOT
from devmap import fetch_json

def coordinate(value):
    if not isinstance(value,list) or len(value)<2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in value[:2]):
        raise ValueError("Invalid coordinate")
    lon,lat=value[:2]
    if not (-85.0<=lon<=-74.5 and 33.0<=lat<=37.5):
        raise ValueError("Coordinate outside broad NC envelope")
    return [round(lon,5),round(lat,5)]

def normalize(geometry,kind):
    if not geometry:
        return None
    if kind=="multipoint":
        points=geometry.get("points")
        if not isinstance(points,list) or not points:
            raise ValueError("Invalid multipoint")
        return {"type":"MultiPoint","coordinates":[coordinate(p) for p in points]}
    if kind!="line":
        raise ValueError("Unknown geometry kind")
    paths=geometry.get("paths")
    if not isinstance(paths,list) or not paths or any(not isinstance(p,list) or len(p)<2 for p in paths):
        raise ValueError("Invalid polyline")
    return {"type":"MultiLineString","coordinates":[[coordinate(p) for p in path] for path in paths]}

def fetch_layer(source,fetch=fetch_json):
    meta=probe(source,fetch)
    if source["geometry"] not in ("line","multipoint") or meta["object_id_field"]!="OBJECTID" or "TIP" not in {f["name"] for f in meta["fields"]}:
        raise ValueError("Unrecognized geometry schema")
    def query(**params):
        data=fetch(source["layer"]+"/query?"+urlencode({"f":"json",**params}))
        if not isinstance(data,dict) or data.get("error") or data.get("exceededTransferLimit"):
            raise ValueError("Incomplete geometry query")
        return data
    ids=query(where="1=1",returnIdsOnly="true").get("objectIds")
    if not isinstance(ids,list) or any(type(i) is not int for i in ids) or len(ids)!=meta["count"] or len(set(ids))!=len(ids) or len(ids)>20000:
        raise ValueError("Incomplete geometry IDs")
    ids.sort()
    records=[]
    for offset in range(0,len(ids),50):
        batch=ids[offset:offset+50]
        data=query(objectIds=",".join(map(str,batch)),outFields="OBJECTID,TIP",returnGeometry="true",outSR=4326,maxAllowableOffset=0.00005)
        sr=data.get("spatialReference",{})
        if sr.get("latestWkid",sr.get("wkid"))!=4326:
            raise ValueError("Unexpected geometry spatial reference")
        features=data.get("features")
        if not isinstance(features,list) or sorted(f["attributes"]["OBJECTID"] for f in features)!=batch:
            raise ValueError("Incomplete geometry batch")
        for feature in features:
            attrs=feature["attributes"]
            tip=str(attrs.get("TIP") or "").strip().upper()
            if not tip:
                raise ValueError("Missing geometry project ID")
            g=normalize(feature.get("geometry"),source["geometry"])
            records.append({"tip":tip,"geometry":g,"layer":source["geometry"]})
    return records

def geometry_snapshot(projects,reports,checked_at):
    expected={p["tip"] for p in projects}
    if len(expected)!=len(projects) or not expected:
        raise ValueError("Invalid public project inventory")
    records=[r for report in reports for r in report]
    if {r["tip"] for r in records}!=expected:
        raise ValueError("Geometry and public inventory IDs differ")
    features=[{"type":"Feature","properties":{"tip":r["tip"],"layer":r["layer"]},"geometry":r["geometry"]} for r in records if r["geometry"] is not None]
    if not features:
        raise ValueError("No usable source geometry")
    return {"type":"FeatureCollection","checked_at":checked_at,"project_count":len(expected),"mapped_project_count":len({f["properties"]["tip"] for f in features}),"missing_geometry_count":sum(r["geometry"] is None for r in records),"features":features}

def main():
    data=json.loads((ROOT/"docs/transportation-data.json").read_text())
    sources=[s for s in json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"] if s["purpose"]=="transportation_program"]
    if len(sources)!=2 or {s["geometry"] for s in sources}!={"line","multipoint"}:
        raise ValueError("Two distinct transportation geometry layers required")
    result=geometry_snapshot(data["projects"],[fetch_layer(s) for s in sources],data["checked_at"])
    target=ROOT/"docs/transportation-geometry.json"
    temp=target.with_suffix(".tmp")
    temp.write_text(json.dumps(result,separators=(",",":"),allow_nan=False),encoding="utf-8")
    os.replace(temp,target)
    print(json.dumps({k:v for k,v in result.items() if k!="features"}))

if __name__=="__main__":
    main()
