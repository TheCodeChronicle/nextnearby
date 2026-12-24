"""Inspect official Johnston planning service metadata only; no parcel or applicant data."""
import json
from urllib.request import Request,build_opener,HTTPRedirectHandler
BASE="https://cityworks.johnstonnc.com/server/rest/services/"
PATHS=("Planning/Preliminary_Survey_Lots/MapServer/0","Planning/Land_Use/MapServer/0","Planning/Land_Use/MapServer/6","Selma/Town_Of_Selma/MapServer","TownofBenson/Town_Of_Benson/MapServer","TownofSmithfield/Town_Of_Smithfield_Map/MapServer","TownOfWilsonsMills/Layers/MapServer")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None
def fetch(path):
    if path not in PATHS:
        raise ValueError("Unapproved metadata path")
    with build_opener(NoRedirect()).open(Request(BASE+path+"?f=json",headers={"User-Agent":"NextNearby metadata audit/1.0"}),timeout=20) as response:
        raw=response.read(2000001)
    if len(raw)>2000000:
        raise ValueError("Oversized metadata")
    result=json.loads(raw)
    if "error" in result:
        raise ValueError("Unavailable metadata")
    return result
def inspect(reader=fetch):
    result=[]
    for path in PATHS:
        try:
            meta=reader(path)
            result.append({"path":path,"status":"ok","name":meta.get("name",meta.get("mapName")),"layers":[{"id":x["id"],"name":x["name"]} for x in meta.get("layers",[])],"fields":[{"name":x["name"],"type":x["type"]} for x in meta.get("fields",[])],"publication_allowed":False})
        except Exception as exc:
            result.append({"path":path,"status":"failed","error_type":type(exc).__name__,"publication_allowed":False})
    return result
if __name__=="__main__":
    rows=inspect()
    print(json.dumps(rows,indent=2))
    if any(r["status"]!="ok" for r in rows):
        raise SystemExit(1)
