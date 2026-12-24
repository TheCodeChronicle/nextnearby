"""Read-only metadata, count and bounded sample probes for registered public APIs."""
import json
import argparse
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parent
HOSTS = {"gis.co.cumberland.nc.us", "services8.arcgis.com", "gis11.services.ncdot.gov", "maps.wakegov.com", "services.arcgis.com", "maps-apis.carync.gov", "gis.harnett.org", "services2.arcgis.com"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def request(url, params):
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname not in HOSTS or p.port not in (None,443) or p.username or p.password or p.query or p.fragment:
        raise ValueError("Unapproved API URL")
    with build_opener(NoRedirect()).open(Request(url+"?"+urlencode(params), headers={"User-Agent":"NextNearby public API probe/1.0"}),timeout=20) as r:
        raw=r.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError("Response too large")
    data=json.loads(raw)
    if "error" in data:
        raise ValueError("ArcGIS error: "+str(data["error"].get("code")))
    return data

def probe(s, fetch=request):
    layer=s["layer"]
    metadata=fetch(layer, {"f":"json"})
    names={f["name"] for f in metadata["fields"]}
    missing=set(s["fields"])-names
    if missing:
        raise ValueError("Missing fields: "+", ".join(sorted(missing)))
    count=fetch(layer+"/query", {"f":"json","where":"1=1","returnCountOnly":"true"})["count"]
    if isinstance(count,bool) or not isinstance(count,int) or count<0:
        raise ValueError("Invalid count")
    sample=fetch(layer+"/query", {"f":"json","where":"1=1","outFields":",".join(s["fields"] or [metadata.get("objectIdField") or next(f["name"] for f in metadata["fields"] if f.get("type") == "esriFieldTypeOID")]),"returnGeometry":"false","resultRecordCount":5})
    features=sample["features"]
    if not isinstance(features,list) or len(features)>5 or (count>0 and not features):
        raise ValueError("Unexpected sample response")
    domains = {f["name"]: f.get("domain", {}).get("codedValues", []) for f in metadata["fields"] if f["name"] in {"TYPE", "STATUS", "JURISDICTION"} and isinstance(f.get("domain"), dict)}
    return {"id":s["id"],"field_domains":domains,"date_fields":[f["name"] for f in metadata["fields"] if f.get("type") == "esriFieldTypeDate"],"record_count":count,"sample_count":len(features),"editing_info":metadata.get("editingInfo"),"status":"query_passed","publication_allowed":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    output=args.output.resolve()
    if output==ROOT or ROOT in output.parents:
        raise SystemExit("Output must be outside repository")
    results=[]
    for s in json.loads((ROOT/"expansion_api_sources.json").read_text())["sources"]:
        try:
            results.append(probe(s))
        except (OSError,ValueError,KeyError,TypeError) as exc:
            results.append({"id":s["id"],"status":"probe_failed","error":str(exc),"publication_allowed":False})
    output.write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results,indent=2))
    return int(any(r["status"]!="query_passed" for r in results))

if __name__=="__main__":
    raise SystemExit(main())
