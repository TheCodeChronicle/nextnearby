"""Validate the exact public Clayton development layer, with no database writes."""
import json
from pathlib import Path
from probe_expansion_apis import request, probe

SOURCE="clayton-active-development"
LAYER="https://services2.arcgis.com/3BS2TRsNO0kjX2cV/arcgis/rest/services/Development_Projects_view/FeatureServer/0"

def inspect(source,fetch=request):
    if source["id"]!=SOURCE or source["layer"]!=LAYER or source["publication_allowed"] is not False:
        raise ValueError("Unapproved development layer")
    validation=probe(source,fetch)
    meta=fetch(LAYER,{"f":"json"})
    fields=[{"name":f["name"],"alias":f.get("alias"),"type":f.get("type"),"domain":f.get("domain")} for f in meta["fields"]]
    return {"validation":validation,"layer_name":meta.get("name"),"fields":fields,"publication_allowed":False}

if __name__=="__main__":
    sources=json.loads(Path("expansion_api_sources.json").read_text())["sources"]
    selected=[s for s in sources if s["id"]==SOURCE]
    if len(selected)!=1:
        raise ValueError("Missing or duplicate source")
    print(json.dumps(inspect(selected[0]),sort_keys=True))
