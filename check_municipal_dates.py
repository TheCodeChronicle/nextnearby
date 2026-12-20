"""Read-only checks against public authority records. Never print response bodies."""
import json
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen
import apexmap, claytonmap, carymap, public_api, raleighmap


def day(value):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, timezone.utc).date().isoformat()
    return datetime.fromisoformat(value).date().isoformat() if value else None


def fetch(url, params):
    with urlopen(url + "?" + urlencode(params), timeout=20) as response:
        return json.load(response)


def evidence(case, layer, key, fields):
    if case == "22-DP-7716":
        records = fetch(carymap.BASE + "/developments/records", {
            "where": 'applicationnumber="22-DP-7716"', "select": key + "," + fields})["results"]
    else:
        rows = fetch(layer + "/query", {"where": key + "='" + case + "'",
            "outFields": key + "," + fields, "returnGeometry": "false", "f": "json"})["features"]
        records = [row["attributes"] for row in rows]
    if not records:
        raise ValueError("no matches")
    for row in records:
        row = {k.lower(): v for k, v in row.items()}
        if str(row[key.lower()]).casefold() != case.casefold():
            raise ValueError("identity mismatch")
        print("NN_DATE", case, [(f, day(row[f.lower()])) for f in fields.split(",")])


if __name__ == "__main__":
    cases = [
        ("Ashburn", apexmap.LAYER, "Name", "Submittal_Date,Action_Date"),
        ("22-DP-7716", None, "applicationnumber", "applicationdate,actiondate"),
        ("CBPR-173805-2026", public_api.WAKE, "PERMIT_NUMBER", "APPLICATION_DATE,ISSUE_DATE,FINALED_DATE"),
        *((n, raleighmap.BASE + "/Development_Plans/FeatureServer/0", "plan_number", "submitted,approved")
          for n in ("ASR-0059-2021", "SUB-0007-2022", "ASR-0026-2022")),
        *((n, claytonmap.LAYER, "Permit_ID", "Submittal_Date,Approved_Date")
          for n in ("2024-114-SP_CD", "2022-195-CZM"))]
    failures = 0
    for args in cases:
        try:
            evidence(*args)
        except Exception as exc:
            print("NN_DATE unavailable", args[0], type(exc).__name__, getattr(exc, "code", ""))
            failures += 1
    if failures:
        raise SystemExit("Incomplete authority checks")
