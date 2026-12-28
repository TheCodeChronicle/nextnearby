"""Source health: a source is healthy only if the page holds the expected content, not merely HTTP 200.
Writes JSON to stdout (the interface for AutoCare). Exit code 1 if any source needs attention."""
import json
import sys
import urllib.request
import urllib.error
from datetime import date

R = "https://raleighnc.gov/"
A = "https://services.arcgis.com/v400IkDOw1ad7Yad/arcgis/rest/services/"
PRIMARY_LAYERS = {
    "Development_Plans": {"OBJECTID", "plan_name", "status", "submitted_yr"},
    "Rezoning_Case_Boundaries_View": {"OBJECTID", "ZONE_CASE", "STATUS", "ZN_CASE_YEAR"},
    "Building_Permits_Pending": {"OBJECTID", "permitnum", "permitclassmapped", "applieddate"},
    "Building_Permits_Issued_Past_180_Days": {"OBJECTID", "permitnum", "permitclassmapped", "issueddate"},
}
SOURCES = [
    (R + "planning/services/current-development-activity", "Rezoning"),
    (R + "planning/services/rezoning-process/rezoning-cases", "Case Number"),
    (R + "planning/services/development-approvals", "Approval"),
    (R + "development-records", "Development"),
    (R + "planning/services/current-development-activity/annexation-cases", "Annexation"),
    (R + "planning-and-development/planning-commission", "Planning Commission"),
    (R + "government/services/city-council-meetings", "Council"),
    (R + "public-hearings-city-council", "Hearing"),
    (R + "planning/services/recorded-map-cases", "Recorded Map"),
    (R + "apps-maps-and-open-data/services/gis-and-open-data", "GIS"),
    (R + "downtown", "Downtown"),
    (R + "planning/services/redevelopment-plans", "Redevelopment"),
    (R + "projects/northern-brt-design-and-construction", "BRT"),
    (R + "projects/wake-brt-southern-design-and-construction", "BRT"),
    ("https://downtownraleigh.org/do-business/developments", "Development"),
    (A + "Building_Permits/FeatureServer/0?f=json", '"fields"'),
    (A + "Building_Permits_Past_31_Days/FeatureServer/0?f=json", '"fields"'),
]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "NextNearby (https://nextnearby.onrender.com)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.geturl(), r.read(3_000_000).decode("utf-8", "replace")


def check(url, needle, get_fn=get):
    row = {"url": url, "checked": date.today().isoformat()}
    for attempt in (1, 2):
        try:
            final, body = get_fn(url)
            ok = needle.lower() in body.lower()
            return {**row, "final_url": final, "status": "healthy" if ok else "content_missing"}
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                return {**row, "status": "restricted_or_rate_limited", "http_status": e.code,
                        "error": str(e)[:160]}
            error = str(e)[:160]
        except Exception as e:
            error = str(e)[:160]
    return {**row, "status": "failed", "error": error}


def check_layer(service, required, get_fn=get):
    url = A + service + "/FeatureServer/0?f=json"
    row = check(url, '"fields"', get_fn)
    row["role"] = "primary_collector"
    row["service"] = service
    if row["status"] != "healthy":
        return row
    try:
        _, body = get_fn(url)
        data = json.loads(body)
        fields = {f["name"] for f in data.get("fields", [])}
        missing = sorted(required - fields)
        if missing or data.get("error"):
            return {**row, "status": "schema_mismatch", "missing_fields": missing}
        _, body = get_fn(A + service + "/FeatureServer/0/query?where=1%3D1&returnCountOnly=true&f=json")
        data = json.loads(body)
        if type(data.get("count")) is not int or data["count"] < 0 or data.get("error"):
            return {**row, "status": "query_failed"}
        return {**row, "record_count": data["count"]}
    except Exception as exc:
        return {**row, "status": "query_failed", "error": str(exc)[:160]}


if __name__ == "__main__":
    rows = [check_layer(service, fields) for service, fields in PRIMARY_LAYERS.items()]
    rows += [{**check(*s), "role": "supplementary"} for s in SOURCES]
    json.dump(rows, sys.stdout, indent=1)
    supplementary = [r for r in rows if r["role"] == "supplementary" and r["status"] != "healthy"]
    for row in supplementary:
        print(f"::warning::Supplementary Raleigh source {row['status']}: {row['url']}", file=sys.stderr)
    # A missing supplementary source remains a coverage gap, not a collector outage.
    # Only review/PR runs may use the primary-only gate; scheduled audits stay strict.
    primary_only = "--primary-gate" in sys.argv
    sys.exit(any(r["status"] != "healthy" for r in rows
                 if not primary_only or r["role"] == "primary_collector"))
