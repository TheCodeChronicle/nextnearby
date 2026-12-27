"""Read-only API schema probes; no record or applicant data is printed."""
import json
from devmap import fetch_json
from urllib.parse import urlencode

SOURCES = {
    "lee": "https://services1.arcgis.com/XuFUQlKbcaxhKrdd/ArcGIS/rest/services/Development/FeatureServer/1",
    "harnett": "https://gis.harnett.org/arcgis/rest/services/Planning/Permits/MapServer/0",
    "wake": "https://services1.arcgis.com/a7CWfuGP5ZnLYE7I/arcgis/rest/services/BuildingPermits/FeatureServer/0",
    "raleigh_pending": "https://services.arcgis.com/v400IkDOw1ad7Yad/arcgis/rest/services/Building_Permits_Pending/FeatureServer/0",
    "raleigh_issued": "https://services.arcgis.com/v400IkDOw1ad7Yad/arcgis/rest/services/Building_Permits_Issued_Past_180_Days/FeatureServer/0",
    "cary_plan": "https://maps-apis.carync.gov/server/rest/services/Development/DevelopmentApplications/FeatureServer/4",
    "cary": "https://maps-apis.carync.gov/server/rest/services/Development/DevelopmentApplications/FeatureServer",
}

def dashboard_layers():
    import re
    root = "https://www.arcgis.com/sharing/rest/content/items/"
    seeds = {"pittsboro":"51d4dbd98a49432ca27d2e6f7aa8a4d0","orange":"c7ffe5a2fa8243aab13692148f36db28"}
    for name, seed in seeds.items():
        queue, seen, urls = [seed], set(), set()
        while queue and len(seen)<20:
            item = queue.pop(0)
            if item in seen:
                continue
            seen.add(item)
            try:
                meta = fetch_json(root+item+"?f=json")
                data = fetch_json(root+item+"/data?f=json")
                print(json.dumps({"dashboard":name,"item":item,"title":meta.get("title"),"type":meta.get("type")}))
                def walk(v):
                    if isinstance(v,dict):
                        for k,x in v.items():
                            if isinstance(x,str):
                                if k.lower() in {"itemid","webmapid","portalitemid","mapid"} and re.fullmatch("[a-fA-F0-9]{32}",x):
                                    queue.append(x)
                                if x.startswith("https://") and re.search(r"/(?:FeatureServer|MapServer)(?:/\d+)?/?$",x):
                                    urls.add(x.rstrip("/"))
                            else:
                                walk(x)
                    elif isinstance(v,list):
                        for x in v:
                            walk(x)
                walk(meta)
                walk(data)
            except Exception as e:
                print(json.dumps({"dashboard":name,"item":item,"error":str(e)}))
        print(json.dumps({"dashboard":name,"candidate_layers":sorted(urls)}))
        for url in sorted(urls)[:15]:
            try:
                m = fetch_json(url+"?f=json")
                print(json.dumps({"dashboard":name,"layer":url,"title":m.get("name"),"fields":[f["name"] for f in m.get("fields",[])],"layers":m.get("layers",[])}))
            except Exception as e:
                print(json.dumps({"dashboard":name,"layer":url,"error":str(e)}))

def harnett_planning():
    root = "https://gis.harnett.org/arcgis/rest/services/Planning"
    try:
        catalog = fetch_json(root+"?f=json")
        services = [s for s in catalog.get("services",[]) if s.get("type") in ("MapServer","FeatureServer")]
        print(json.dumps({"harnett_planning_services":[s["name"] for s in services]}))
        for service in services:
            if not any(k in service["name"].lower() for k in ("project","case","development","planning")): continue
            url = "https://gis.harnett.org/arcgis/rest/services/"+service["name"]+"/"+service["type"]
            try:
                meta = fetch_json(url+"?f=json")
                for layer in meta.get("layers",[]):
                    if layer.get("subLayerIds"): continue
                    endpoint = url+"/"+str(layer["id"])
                    m = fetch_json(endpoint+"?f=json")
                    print(json.dumps({"harnett_planning_layer":endpoint,"name":m.get("name"),"fields":[{"name":f["name"],"type":f.get("type")} for f in m.get("fields",[])]}))
                    q = fetch_json(endpoint+"/query?"+urlencode({"where":"1=1","returnCountOnly":"true","f":"json"}))
                    print(json.dumps({"harnett_planning_count":endpoint,"count":q.get("count")}))
            except Exception as e:
                print(json.dumps({"harnett_planning_service":url,"error_type":type(e).__name__}))
    except Exception as e:
        print(json.dumps({"harnett_planning_error":type(e).__name__}))

def wake_fuquay_use_probe(fetch_fn=fetch_json, today=None):
    """Inspect only official use categories and aggregate counts; no permit identities."""
    from datetime import date, timedelta
    from collections import Counter
    today = today or date.today()
    since = (today - timedelta(days=365)).isoformat()
    where = ("DISTRICT = 'Fuquay Varina' AND PERMIT_TYPE = 'Commercial Building' "
             f"AND APPLICATION_DATE >= TIMESTAMP '{since} 00:00:00'")
    categories = Counter()
    for offset in range(0, 20000, 250):
        q = urlencode({"where":where,"outFields":"PROPOSED_USE,WORK_CLASS",
                       "returnGeometry":"false","orderByFields":"OBJECTID ASC",
                       "resultOffset":offset,"resultRecordCount":250,"f":"json"})
        data = fetch_fn(SOURCES["wake"]+"/query?"+q)
        if "error" in data or not isinstance(data.get("features"),list):
            raise RuntimeError("Fuquay permit category query unavailable")
        features = data["features"]
        for feature in features:
            a = feature.get("attributes") or {}
            # Classify rather than print arbitrary upstream text.
            from public_api import COMMERCIAL, EXCLUDED
            use = str(a.get("PROPOSED_USE") or "").strip()
            work = str(a.get("WORK_CLASS") or "").strip()
            import re
            label = ("missing_use" if not use else "excluded_use" if EXCLUDED.search(use)
                     else "recognized_use" if COMMERCIAL.search(use) else "unrecognized_use")
            work_group = "qualifying_work" if re.search(r"new|addition|alteration|renovation",work,re.I) else "other_work"
            categories[label+" / "+work_group] += 1
        if not data.get("exceededTransferLimit") and len(features)<250:
            return dict(categories)
        if not features:
            raise RuntimeError("Incomplete Fuquay permit category query")
    raise RuntimeError("Fuquay permit category query safety limit")


def main():
    try:
        print(json.dumps({"fuquay_permit_use_diagnostic":wake_fuquay_use_probe()}))
    except Exception as e:
        print(json.dumps({"fuquay_permit_use_error":type(e).__name__}))
    harnett_planning()
    dashboard_layers()
    for name, url in SOURCES.items():
        try:
            m = fetch_json(url + "?f=json")
            if "error" in m or not (m.get("fields") or m.get("layers")):
                raise RuntimeError("No layer metadata")
            fields = [{"name": f["name"], "alias": f.get("alias"), "type": f.get("type"), "domain": f.get("domain")} for f in m.get("fields", [])]
            print(json.dumps({"source":name,"fields":fields,"layers":m.get("layers",[]),"maxRecordCount":m.get("maxRecordCount")}))
            if name == "harnett":
                for where in ["1=1", "PermitType IS NOT NULL", "OBJECTID > 0"]:
                    for extra in [{"returnCountOnly":"true"},{"outFields":"OBJECTID,PermitType,PermitSubType,OCCUPANCY_TYPE","returnGeometry":"false","resultRecordCount":5}]:
                        try:
                            data = fetch_json(url+"/query?"+urlencode({"where":where,"f":"json",**extra}))
                            print(json.dumps({"source":name,"query_probe":where,"count":data.get("count"),"categories":[f.get("attributes",{}) for f in data.get("features",[])],"error":data.get("error")}))
                        except Exception as e:
                            print(json.dumps({"source":name,"query_probe":where,"error":str(e)}))
            for field in {"wake":["DISTRICT","PERMIT_TYPE","WORK_CLASS"],"harnett":["PermitType","PermitSubType","OCCUPANCY_TYPE"],"lee":["Jurisdicti","Status","Type"],"raleigh_pending":["permitclassmapped","workclassmapped"],"raleigh_issued":["permitclassmapped","workclassmapped"]}.get(name,[]):
                try:
                    q = urlencode({"where":"1=1","outFields":field,"returnGeometry":"false","returnDistinctValues":"true","resultRecordCount":100,"f":"json"})
                    data = fetch_json(url+"/query?"+q)
                    print(json.dumps({"source":name,"category_field":field,"values":[f.get("attributes",{}).get(field) for f in data.get("features",[])],"error":data.get("error")}))
                except Exception as e:
                    print(json.dumps({"source":name,"category_field":field,"error":str(e)}))
        except Exception as e:
            print(json.dumps({"source":name,"error":str(e)}))

if __name__ == "__main__":
    main()
