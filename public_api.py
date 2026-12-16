"""Read-only public development API adapter. No applicant or owner fields."""
import re
from urllib.parse import urlencode
from devmap import fetch_json, merge

MORRISVILLE = "https://services.arcgis.com/ud8kSLNkfBb9WX8U/ArcGIS/rest/services/Development_Projects/FeatureServer/0"
FIELDS = "OBJECTID,PROJ_NAME,PROJ_DES,STATUS,PROJ_NUM"
COMMERCIAL = re.compile(r"\b(?:commercial|retail|restaurant|office|warehouse|industrial|hotel|grocery|medical|dental|shopping center|mixed.use|daycare|child care|self.storage|tenant upfit|business park)\b", re.I)
EXCLUDED = re.compile(r"\b(?:gun shop|firearms|liquor store|vape shop|dispensary|casino|sports betting|tobacco shop)\b", re.I)
STATUS = {"approved":"approved", "in review":"proposed", "vetting accepted for review":"proposed", "under construction":"under construction", "recently completed":"completed"}

def fetch_projects(fetch_fn=fetch_json):
    meta = fetch_fn(MORRISVILLE + "?f=json")
    available = {f["name"] for f in meta.get("fields", [])}
    if not set(FIELDS.split(",")).issubset(available):
        raise RuntimeError("Morrisville API schema unavailable or changed")
    rows, seen = [], set()
    for offset in range(0, 20000, 500):
        params = {"where":"1=1", "outFields":FIELDS, "returnGeometry":"false",
                  "orderByFields":"OBJECTID ASC", "resultOffset":offset,
                  "resultRecordCount":500, "f":"json"}
        data = fetch_fn(MORRISVILLE + "/query?" + urlencode(params))
        if "error" in data or not isinstance(data.get("features"), list):
            raise RuntimeError("Morrisville API query failed")
        features = data["features"]
        for feature in features:
            a = feature.get("attributes") or {}
            oid = a.get("OBJECTID")
            if oid is None or oid in seen:
                raise RuntimeError("Invalid or repeated API record")
            seen.add(oid)
            name = str(a.get("PROJ_NAME") or "").strip()
            desc = str(a.get("PROJ_DES") or "").strip()
            status = STATUS.get(str(a.get("STATUS") or "").strip().lower())
            if not name or not status or not COMMERCIAL.search(name+" "+desc) or EXCLUDED.search(name+" "+desc):
                continue
            rows.append({"name":name, "status":status, "description":desc,
                         "group":"business", "type":"Non-Residential",
                         "kind":"Commercial development", "source_adapter":"morrisville_api",
                         "source_id":str(a.get("PROJ_NUM") or oid),
                         "link":MORRISVILLE, "link_label":"Official development map",
                         "dates":dict.fromkeys(("proposed","approved","construction_start","completed"))})
        if not data.get("exceededTransferLimit") and len(features)<500:
            return rows
        if not features:
            raise RuntimeError("Incomplete API pagination")
    raise RuntimeError("API pagination safety limit")

def merge_preserving(prev, current, today):
    # Preserve curated evidence and old records when a feed omits them.
    eligible = [p for p in current if not (p["name"].lower().strip() in prev and
                prev[p["name"].lower().strip()].get("source_adapter") != p.get("source_adapter", "morrisville_api"))]
    updated, events = merge(prev, eligible, today)
    return {**prev, **updated}, events


LEE = "https://services1.arcgis.com/XuFUQlKbcaxhKrdd/ArcGIS/rest/services/Development/FeatureServer/1"
LEE_FIELDS = "OBJECTID,Project_Nu,Name,Descriptio,Status,Type,Jurisdicti"
LEE_JURISDICTIONS = {
    "sanford": {"sanford", "city of sanford"},
    "broadway": {"broadway", "town of broadway"},
    "lee-county": {"lee county", "unincorporated lee county", "county of lee"},
}
LEE_STATUS = {
    **STATUS, "proposed":"proposed", "pending":"proposed",
    "under review":"proposed", "in progress":"under construction",
    "completed":"completed", "complete":"completed", "construction":"under construction",
}

def fetch_lee(slug, fetch_fn=fetch_json):
    meta = fetch_fn(LEE + "?f=json")
    if not set(LEE_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields", [])}):
        raise RuntimeError("Lee development schema unavailable")
    rows, seen = [], set()
    for offset in range(0, 20000, 250):
        params = {"where":"1=1", "outFields":LEE_FIELDS, "returnGeometry":"false",
                  "orderByFields":"OBJECTID ASC", "resultOffset":offset,
                  "resultRecordCount":250, "f":"json"}
        data = fetch_fn(LEE + "/query?" + urlencode(params))
        if "error" in data or not isinstance(data.get("features"), list):
            raise RuntimeError("Lee development query failed")
        features = data["features"]
        for feature in features:
            a = feature.get("attributes") or {}
            oid = a.get("OBJECTID")
            if oid is None or oid in seen:
                raise RuntimeError("Invalid or repeated Lee record")
            seen.add(oid)
            jurisdiction = str(a.get("Jurisdicti") or "").strip().lower()
            if jurisdiction not in LEE_JURISDICTIONS[slug]:
                continue
            name = str(a.get("Name") or "").strip()
            desc = str(a.get("Descriptio") or "").strip()
            typ = str(a.get("Type") or "").strip()
            status = LEE_STATUS.get(str(a.get("Status") or "").strip().lower(), "Status unknown")
            if not name or not COMMERCIAL.search(name+" "+desc+" "+typ) or EXCLUDED.search(name+" "+desc+" "+typ):
                continue
            rows.append({"name":name,"status":status,"description":desc,
                         "group":"business","type":"Non-Residential",
                         "kind":"Commercial development","source_adapter":"lee_api",
                         "source_id":str(a.get("Project_Nu") or oid),
                         "link":LEE,"link_label":"Official development map",
                         "dates":dict.fromkeys(("proposed","approved","construction_start","completed"))})
        if not data.get("exceededTransferLimit") and len(features)<250:
            return rows
        if not features:
            raise RuntimeError("Incomplete Lee pagination")
    raise RuntimeError("Lee pagination safety limit")
