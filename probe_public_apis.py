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

def main():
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
