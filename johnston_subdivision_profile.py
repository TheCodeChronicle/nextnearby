"""Read-only Johnston subdivision evidence profiling; never equate lots with projects."""
import json
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlencode
LAYER="https://cityworks.johnstonnc.com/server/rest/services/Planning/Preliminary_Survey_Lots/MapServer/0"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None
def fetch(params):
    with build_opener(NoRedirect()).open(Request(LAYER+"/query?"+urlencode(params),headers={"User-Agent":"NextNearby subdivision audit/1.0"}),timeout=25) as response:
        raw=response.read(2000001)
    if len(raw)>2000000:
        raise ValueError("Oversized response")
    data=json.loads(raw)
    if "error" in data:
        raise ValueError("Source query failed")
    return data
def profile(reader=fetch):
    base={"f":"json","where":"1=1","returnGeometry":"false"}
    count=reader(dict(base,returnCountOnly="true"))["count"]
    named=reader(dict(base,where="Subdivision IS NOT NULL AND Subdivision <> ''",returnCountOnly="true"))["count"]
    if type(count) is not int or type(named) is not int or not 0<=named<=count:
        raise ValueError("Invalid counts")
    stats=reader(dict(base,where="Subdivision IS NOT NULL AND Subdivision <> ''",groupByFieldsForStatistics="Subdivision",outStatistics=json.dumps([{"statisticType":"count","onStatisticField":"OBJECTID","outStatisticFieldName":"lot_count"}]),orderByFields="lot_count DESC",resultRecordCount=100))
    groups=stats.get("features")
    if not isinstance(groups,list) or len(groups)>100:
        raise ValueError("Unexpected group response")
    counts=[]
    for feature in groups:
        row=feature["attributes"]
        n=row["lot_count"]
        if type(n) is not int or n<1:
            raise ValueError("Invalid group count")
        counts.append(n)
    if sum(counts)>named:
        raise ValueError("Inconsistent totals")
    return {"lot_records":count,"named_lots":named,"sampled_subdivision_groups":len(counts),"sampled_group_lots":sum(counts),"group_sample_complete":sum(counts)==named,"planning_status_verified":False,"publication_allowed":False}
if __name__=="__main__":
    print(json.dumps(profile(),sort_keys=True))
