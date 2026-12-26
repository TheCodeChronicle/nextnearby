"""Read-only checks against public authority records. Never print response bodies."""
import argparse
import json
from pathlib import Path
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
    observations = []
    for row in records:
        row = {k.lower(): v for k, v in row.items()}
        if str(row[key.lower()]).casefold() != case.casefold():
            raise ValueError("identity mismatch")
        dates = [(f, day(row[f.lower()])) for f in fields.split(",")]
        print("NN_DATE", case, dates)
        known = [(field, value) for field, value in dates if value]
        conflicts = [{"earlier_field": a[0], "earlier_date": a[1], "later_field": b[0], "later_date": b[1]}
                     for a, b in zip(known, known[1:]) if a[1] > b[1]]
        observations.append({"dates": dict(dates), "conflicts": conflicts})
    return {"case": case, "source": layer or carymap.BASE + "/developments/records",
            "status": "requires_review" if len(observations) != 1 or any(o["conflicts"] for o in observations) else "source_order_consistent",
            "observations": observations, "correction_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        root = Path(__file__).resolve().parent
        destination = args.output.resolve()
        if destination == root or root in destination.parents:
            raise SystemExit("Choose an output outside the repository")
    cases = [
        ("Ashburn", apexmap.LAYER, "Name", "Submittal_Date,Action_Date"),
        ("22-DP-7716", None, "applicationnumber", "applicationdate,actiondate"),
        ("CBPR-173805-2026", public_api.WAKE, "PERMIT_NUMBER", "APPLICATION_DATE,ISSUE_DATE,FINALED_DATE"),
        *((n, raleighmap.BASE + "/Development_Plans/FeatureServer/0", "plan_number", "submitted,approved")
          for n in ("ASR-0059-2021", "SUB-0007-2022", "ASR-0026-2022")),
        *((n, claytonmap.LAYER, "Permit_ID", "Submittal_Date,Approved_Date")
          for n in ("2024-114-SP_CD", "2022-195-CZM"))]
    failures = 0
    results = []
    for case_args in cases:
        try:
            results.append(evidence(*case_args))
        except Exception as exc:
            print("NN_DATE unavailable", case_args[0], type(exc).__name__, getattr(exc, "code", ""))
            failures += 1
            results.append({"case": case_args[0], "status": "unavailable", "error_type": type(exc).__name__, "correction_verified": False})
    if args.output:
        report = {"publication_allowed": False, "checked_at": datetime.now(timezone.utc).isoformat(),
                  "cases": results, "failed_checks": failures}
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if failures:
        raise SystemExit("Incomplete authority checks")


if __name__ == "__main__":
    main()
