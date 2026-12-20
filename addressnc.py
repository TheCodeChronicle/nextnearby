"""Cross-check reviewed NC address points. Publish discrepancies without moving pins."""
from datetime import date
from pathlib import Path
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError
from time import sleep

ROOT = Path(__file__).parent
LAYER = "https://services.gis.nc.gov/secure/rest/services/AddressNC/NC1Map_Addresses/FeatureServer/0"


def fetch_once(ids):
    query = urlencode(dict(objectIds=",".join(ids), outFields="objectid,st_address,inc_muni",
                           returnGeometry="true", outSR=4326, f="json"))
    with urlopen(LAYER+"/query?"+query, timeout=35) as response:
        data = json.load(response)
    if data.get("error") or data.get("exceededTransferLimit") or not data.get("features"):
        raise ValueError("Unavailable or incomplete AddressNC response")
    return data["features"]


def fetch(ids, request=None, pause=sleep):
    """Retry bounded transient failures; never bypass access restrictions."""
    request = request or fetch_once
    ids = tuple(ids)
    for attempt in range(3):
        try:
            return request(ids)
        except HTTPError as exc:
            if exc.code not in (408, 500, 502, 503, 504) or attempt == 2:
                raise
        except (OSError, ValueError):
            if attempt == 2:
                raise
        pause(2 ** attempt)

def review(points, features):
    remote = {str(row["attributes"]["objectid"]): row for row in features}
    if len(remote) != len(features):
        raise ValueError("Duplicate points in response")
    issues = []
    for oid, expected in points.items():
        row = remote.get(oid, {})
        attr = row.get("attributes", {})
        geo = row.get("geometry") or {}
        if (attr.get("st_address") != expected["address"]
                or attr.get("inc_muni") != expected["municipality"]
                or any(not isinstance(geo.get(axis), (int,float)) or abs(geo[axis]-v)>0.00001
                       for axis,v in zip(("y","x"),expected["coordinates"]))):
            issues.append(expected["slug"]+"/"+expected["key"])
    return issues


def main():
    points = json.loads((ROOT/"addressnc.json").read_text())
    target = ROOT/"data"/"addressnc-health.json"
    report = json.loads(target.read_text()) if target.exists() else {}
    report.update(checked=date.today().isoformat(), count=len(points))
    try:
        issues = review(points, fetch(points.keys()))
        report.update(issues=issues, last_success=report["checked"], status="review" if issues else "available")
        if issues:
            print("::warning::Address matches need review",issues)
    except (ValueError, OSError, KeyError, TypeError) as e:
        report["status"] = "source_error"
        print("::warning::Retaining reviewed pins after AddressNC error",e)
    target.write_text(json.dumps(report, indent=2)+"\n")
    print(report)


if __name__ == "__main__":
    main()
