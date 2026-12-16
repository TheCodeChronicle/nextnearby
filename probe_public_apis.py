"""Read-only API schema probes; no record or applicant data is printed."""
import json
from devmap import fetch_json

SOURCES = {
    "lee": "https://services1.arcgis.com/XuFUQlKbcaxhKrdd/ArcGIS/rest/services/Development/FeatureServer/1",
    "harnett": "https://gis.harnett.org/arcgis/rest/services/Planning/Permits/MapServer/0",
    "wake": "https://services1.arcgis.com/a7CWfuGP5ZnLYE7I/arcgis/rest/services/BuildingPermits/FeatureServer/0",
    "raleigh_pending": "https://services.arcgis.com/v400IkDOw1ad7Yad/arcgis/rest/services/Building_Permits_Pending/FeatureServer/0",
    "raleigh_issued": "https://services.arcgis.com/v400IkDOw1ad7Yad/arcgis/rest/services/Building_Permits_Issued_Past_180_Days/FeatureServer/0",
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
        except Exception as e:
            print(json.dumps({"source":name,"error":str(e)}))

if __name__ == "__main__":
    main()
