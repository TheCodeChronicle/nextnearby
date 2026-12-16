"""Validate NextNearby's regional catalog without network or publication."""
import json
import re
from pathlib import Path

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result

def validate(data):
    errors = []
    if data.get("schema_version") != 2:
        errors.append("Expected schema version 2")
    regions = data["regions"]
    places = data["places"]
    ids = [r["id"] for r in regions]
    if len(ids) != len(set(ids)):
        errors.append("Duplicate region IDs")
    if data["default_region"] not in ids:
        errors.append("Unknown default region")
    elif not any(r["id"] == data["default_region"] and r["status"] == "active" for r in regions):
        errors.append("Default region must be active")
    for region in regions:
        rid = region["id"]
        members = region["place_ids"]
        if len(members) != len(set(members)):
            errors.append(f"{rid}: duplicate membership")
        if region["status"] not in {"active", "planned"}:
            errors.append(f"{rid}: invalid status")
        counties = set()
        for pid in members:
            if pid not in places:
                errors.append(f"{rid}: unknown place {pid}")
                continue
            place = places[pid]
            counties.update(place["counties"])
            if rid not in place["regions"]:
                errors.append(f"{rid}: missing reverse membership {pid}")
            if not pid.startswith(region["state"].lower() + "-"):
                errors.append(f"{rid}: state mismatch {pid}")
            if not set(place["counties"]).intersection(region["coverage_counties"]):
                errors.append(f"{rid}: no county intersection for {pid}")
        expected = counties - set(region["coverage_counties"])
        if expected != set(region["additional_boundary_counties"]):
            errors.append(f"{rid}: boundary county mismatch")
    for pid, place in places.items():
        if not re.fullmatch(r"[a-z]{2}-[a-z0-9]+(?:-[a-z0-9]+)*", pid):
            errors.append(f"{pid}: invalid canonical ID")
        if place["type"] not in {"municipality", "unincorporated_community"}:
            errors.append(f"{pid}: invalid place type")
        if place["primary_county"] not in place["counties"]:
            errors.append(f"{pid}: primary county missing")
        if len(place["counties"]) != len(set(place["counties"])):
            errors.append(f"{pid}: duplicate county")
        expected = {r["id"] for r in regions if pid in r["place_ids"]}
        if not expected or expected != set(place["regions"]) or len(place["regions"]) != len(set(place["regions"])):
            errors.append(f"{pid}: invalid reverse membership")
    return errors

def main():
    path = Path(__file__).resolve().with_name("regions.json")
    data = json.loads(path.read_text(), object_pairs_hook=unique_object)
    errors = validate(data)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Validated {len(data['places'])} places across {len(data['regions'])} regions.")
    print("Structural consistency only; geographic facts require authoritative evidence.")

if __name__ == "__main__":
    main()
