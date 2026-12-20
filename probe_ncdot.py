"""Read-only NCDOT staging probes. No public data or configuration is modified."""
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlencode, urlsplit
from devmap import fetch_json

ROOT = Path(__file__).resolve().parent
HOST = "gis11.services.ncdot.gov"
PREFIX = "/arcgis/rest/services/NCDOT_STIP/MapServer/"

def probe(source, fetch=fetch_json):
    url = source["layer"]
    p = urlsplit(url)
    if p.scheme != "https" or p.netloc != HOST or p.path not in (PREFIX+"0", PREFIX+"1") or p.query or p.fragment:
        raise ValueError("Unapproved NCDOT endpoint")
    if source.get("publication_allowed") is not False:
        raise ValueError("Staging sources must not enable publication")
    meta = fetch(url+"?f=json")
    fields = meta.get("fields")
    geometry = meta.get("geometryType")
    expected = {"point":"esriGeometryPoint", "multipoint":"esriGeometryMultipoint", "line":"esriGeometryPolyline"}[source["geometry"]]
    if meta.get("error") or not isinstance(fields,list) or not fields or geometry != expected:
        raise ValueError("Unexpected layer schema or geometry: "+str(geometry) if isinstance(geometry,str) and geometry.startswith("esriGeometry") and len(geometry)<40 else "Unexpected layer schema or geometry")
    names = [f["name"] for f in fields]
    oid = [f["name"] for f in fields if f.get("type")=="esriFieldTypeOID"]
    if len(oid)!=1 or len(names)!=len(set(names)):
        raise ValueError("Invalid object ID schema")
    count = fetch(url+"/query?"+urlencode({"where":"1=1","returnCountOnly":"true","f":"json"}))
    n = count.get("count")
    if count.get("error") or type(n) is not int or n<=0:
        raise ValueError("No valid positive record count")
    sample = fetch(url+"/query?"+urlencode({"where":"1=1","outFields":oid[0],"returnGeometry":"false","resultRecordCount":1,"f":"json"}))
    features = sample.get("features")
    if sample.get("error") or not isinstance(features,list) or len(features)!=1 or type(features[0].get("attributes",{}).get(oid[0])) is not int:
        raise ValueError("Sample query did not return expected object ID")
    return {"id":source["id"],"status":"query_validated","layer_name":meta.get("name"),"geometry":geometry,"count":n,"object_id_field":oid[0],"fields":[{"name":f["name"],"alias":f.get("alias"),"type":f.get("type")} for f in fields],"publication_allowed":False}

def run():
    cfg=json.loads((ROOT/"expansion_api_sources.json").read_text())
    sources=[s for s in cfg["sources"] if s["purpose"]=="transportation_program"]
    if not sources:
        raise SystemExit("No staged transportation sources")
    results=[]
    for source in sources:
        try:
            results.append(probe(source))
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as e:
            results.append({"id":source["id"],"status":"validation_failed","error_type":type(e).__name__,"diagnostic":str(e) if isinstance(e,ValueError) and str(e).startswith(("Unexpected layer schema","Invalid object ID","No valid positive","Sample query")) else "Request or schema validation failed","publication_allowed":False})
    print(json.dumps({"checked_at":datetime.now(timezone.utc).isoformat(),"results":results,"publication_allowed":False},indent=2))
    return int(any(r["status"]!="query_validated" for r in results))

if __name__=="__main__":
    raise SystemExit(run())
